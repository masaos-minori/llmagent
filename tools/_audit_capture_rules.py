"""tools/_audit_capture_rules.py - Pattern and name-analysis rules for the audit-capture converter.

The rules `normalize_audit_capture_tests.py` applies to Agent test modules that captured an audit
record as a JSON string from a logger mock: the pattern constants and the pure functions that read
a module's names (which variables hold recorded events or dict views, which receiver a slot path
resolves to, which field a view access becomes). The tool owns the pass order, the import block,
and the file writing; this module owns the rules, so both stay under the module-size gate.

Dependency direction: a leaf module; it imports nothing from `tools`.
"""

from __future__ import annotations

import dataclasses
import re

from audit_store.events import DETAILS_ALLOW_LIST, AuditEvent

DEFAULT_PATHS = ["tests/agent"]

DETAIL_KEYS = frozenset().union(*DETAILS_ALLOW_LIST.values())

# A record field renamed to the contract name.
FIELD_RENAMES = {
    "event": "event_type",
    "ts": "occurred_at",
    "error_type": "error_code",
    "task_linkage": "task_id",
    "mcp_request_id": "request_id",
    "idempotency_key": "idempotency_key_hash",
    "tool": "tool_name",
    "target": "target_id",
    # The retired record wrote the tool name as `op`; the contract calls it `tool_name`.
    "op": "tool_name",
    # The retired record wrote the client stamp as `server_key`; the contract field is `service`.
    "server_key": "service",
    # The condition fields of the retired record are the contract's own detail keys.
    "before": "pre_condition",
    "after": "post_condition",
}

_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
# A slot receiver can be an attribute path (`cmd._ctx`), so the name part has to accept the dots;
# it stays non-capturing because the rules that use _SLOT number their own groups.
_RECEIVER = r"(?:[A-Za-z_][A-Za-z0-9_]*)(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
_SLOT = rf"{_RECEIVER}\.services_required\.audit_client"

MOCK_BLOCK = re.compile(
    rf"\b{_NAME} = MagicMock\(\)\n[ \t]*{_SLOT} = (?!None)({_NAME})\n"
)
CAPTURE_BLOCK = re.compile(
    rf"captured(?:_events)?: list\[str\] = \[\]\n"
    rf"[ \t]*{_SLOT} = MagicMock\(\)\n"
    rf"[ \t]*{_SLOT}\.info = lambda s: (captured(?:_events)?)\.append\(s\)(?:  # noqa: E731)?\n"
)
CALL_ASSERT = re.compile(
    rf"\b({_SLOT}|{_NAME})\.info\.(assert_called_once|assert_not_called|called)(?:\(\))?"
)
CALL_ARGS = re.compile(
    rf"\b({_SLOT}|{_NAME})\.info\.call_args(?:_list)?(?:\[(\d+)\])?\[0\]\[0\]"
)
LOADS = re.compile(r"(?:json|orjson)\.loads\(([^)]+)\)")
# One recorded event read through the fixture list is a dict view target; a membership test on it
# has to read dict keys, so the assignment carries the view conversion.
EVENT_ASSIGN = re.compile(rf"\b({_NAME}) = ({_NAME}(?:\.{_NAME})*\.events\[\d+\])\n")
LIST_COMPREHENSION = re.compile(
    rf"\[json\.loads\((?:c|call)\.args\[0\]\) for (?:c|call) in ({_NAME})\.info\.call_args_list\]"
)
DICT_ACCESS = re.compile(
    rf"\b({_NAME}(?:\([^\)]*\))?(?:\.events)?(?:\[\d+\])?)\[(['\"])([A-Za-z_][A-Za-z0-9_]*)\2\]"
)
COMPREHENSION_FILTER = re.compile(
    rf"(asdict\(([^)]+)\) for {_NAME} in {_NAME}) if \"([a-z_]+)\" in ({_NAME})"
)
# A record read through its serialized form names the same mapping the contract stores, so the name
# inside `json.dumps(...)` is the view the assertion is about; the pair form is `key=value`, which is
# what a serialized record carries. A bare name stays the record itself, which is the older shape.
# The serialized-record alternative has to be tried first: a bare `json` in `json.dumps(record)` is a
# name, and the guard that keeps a dict access or a call out of the bare-name form would otherwise
# pass on the `.` and take `json` as the target.
MEMBERSHIP = re.compile(
    rf"\"([^\"]+)\" (not )?in (json\.dumps?\({_NAME}\)|{_NAME}(?!\[)(?!\())"
)
INFO_SIDE_EFFECT = re.compile(rf"\b({_NAME})\.info\.side_effect = (.+)")
STR_ANNOT = re.compile(rf"\b({_NAME}): str = (.*\.events(?:\[\d+\])?)")
JSON_LITERAL_MEMBERSHIP = re.compile(
    rf"'\"([A-Za-z_][A-Za-z0-9_]*)\":\"([^\"]*)\"' (not )?in ({_NAME})(?!\[)"
)
# A `details_json` value is a string, so a test that read one as a mapping must parse it. The
# variable that carries the view is part of the expression, so it stays in the rewrite.
DETAIL_GET = re.compile(
    rf"({_NAME})(\[\"details_json\"\]\[\"[A-Za-z_][A-Za-z0-9_]*\"\])\.get\((\"[A-Za-z_][A-Za-z0-9_]*\")\)"
)
# The writer stores the hash, never the raw logical call id, so a raw id in an assertion is the
# value being hashed.
_IDEM = r'(?:[A-Za-z_][A-Za-z0-9_]*\[)?"idempotency_key_hash"(?:\])'
_IDEM_LITERAL = r"(?:\"[^\"]+\"|[A-Za-z_][A-Za-z0-9_]+)"
IDEM_HASH = re.compile(rf"({_IDEM}) == ({_IDEM_LITERAL})")
IDEM_HASH_REV = re.compile(rf"({_IDEM_LITERAL}) == ({_IDEM})")
SLOT_MOCK = re.compile(rf"\b({_NAME})\.services_required\.audit_client = MagicMock\(\)")
REFUSAL = re.compile(r"AuditUnavailableError")
# The gateway holds no audit sink of its own (Plan row 13), so a call that still passes one is
# corrected here; the assertion reads the events through the context slot the helper bound.
GATEWAY_KWARG = re.compile(r", audit_client=[^),]+")

# Decision spellings the policy layer writes; a `denied_*` decision keeps its own spelling.
DECISION_SPELLINGS = frozenset({"auto", "approved", "dry_run", "plan_blocked"})


def _fixture_ref(receiver: str) -> str:
    """The fixture name for a receiver: the slot resolves to `ctx.audit`."""
    if receiver.endswith(".services_required.audit_client"):
        return receiver[: -len(".services_required.audit_client")] + ".audit"
    return receiver


def _context_ref(receiver: str) -> str:
    """The context object a slot path names: `attach_audit` takes the context, not the slot."""
    return receiver[: -len(".services_required.audit_client")]


def _context_root(receiver: str) -> str:
    """The name a slot path resolves to; a bare fixture variable resolves to itself."""
    return receiver.rsplit(".services_required", 1)[0]


def _is_event_var(
    name: str,
    dict_views: set[str] | frozenset[str] = frozenset(),
    event_vars: set[str] | frozenset[str] = frozenset(),
) -> bool:
    """Whether a name is a recorded event or a dict view of one, from its binding, not its name.

    A name that only *looks* like an event (`text`, `payload`, `record`) is not one when the file
    binds it to something else, so the binding is the authority; a fixture event list is the other
    case that needs no binding to read.
    """
    base = name.split("[", 1)[0].split(".", 1)[0]
    if base in dict_views or base in event_vars or base.split("(", 1)[0] in dict_views:
        return True
    # `audit.events[0]` names one recorded event, so an access through the fixture list is one too.
    return bool(re.match(rf"{_NAME}(?:\.{_NAME})*\.events(?:\[\d+\])?$", name))


def _is_helper_line(line: str) -> bool:
    """A definition outside a test body: what it binds is a per-file decision, not a rename."""
    name = re.match(r"^\s*(?:async )?def ([A-Za-z0-9_]+)\(", line)
    return name is not None and not name.group(1).startswith("test_")


# A record field whose stored value is a hash: `validate_event` refuses any URL in a string value
# (REQ-009), so a test that asserted the URL itself now asserts the hash the contract stored.
HASHED_FIELDS = frozenset({"target_id", "requested_target", "canonical_target"})
# The record variable may be a reader call, so the optional call is part of the variable.
_HASH_COMPARE = re.compile(
    rf"(?P<var>{_RECEIVER}(?:\(\))?(?:\[\d+\])?)\[(?:\"|')(?P<field>[a-z_]+)(?:\"|')\] == (?P<value>[^\n]+)"
)
# A name the file binds to a URL literal, so a comparison through the name is URL-shaped too.
_URL_BINDING = re.compile(rf"\b(?P<name>{_NAME}) = f?\"(?:https?://)[^\"]*\"")

# A retired record shape asserted as a set of key names: the contract field names replace it.
# The set is written one key per line, so the key run crosses newlines.
_SHAPE_SET = re.compile(
    rf"set\((?P<var>{_RECEIVER}(?:\[\d+\])?)\) == \{{(?P<keys>[^}}]*)\}}"
)
# One key name inside such a set.
_RETIRED_NAME = re.compile(r"(?:\"|')(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:\"|')")


# The retired record's `detail` key=value string is the contract's details mapping, so a test that
# read that string as a mapping reads the mapping, and a `key=value` membership test becomes the key
# comparison the mapping supports.
_DETAIL_MAP = re.compile(r'\b([A-Za-z_][A-Za-z0-9_]*) = [^\n]*\["details_json"\]')
_DETAIL_PAIR = re.compile(
    r'"([a-z_]+)=([^"]*)" (not )?in ([A-Za-z_][A-Za-z0-9_]*'
    r"(?:\([^\)\n]*\))?(?:\[\d+\])?(?:\[\"(?:detail|details_json)\"\])?"
    r"|json\.dump[s]?(?:\([A-Za-z_][A-Za-z0-9_]*(?:\([^\)\n]*\))?(?:\[\d+\])?\))?)",
    re.M,
)


VIEW_FIELDS = frozenset(f.name for f in dataclasses.fields(AuditEvent))


def _audit_helper(text: str) -> str:
    """Rewrite a helper that builds a mock, puts it on the slot, and returns it.

    The shared fixture is the only thing a helper can return that an assertion can read, so the
    helper keeps its name and returns `attach_audit`, which binds the slot as well.
    """
    pattern = re.compile(
        rf"^def (?P<name>{_NAME})\((?P<params>[^)]*)\) -> MagicMock:\n"
        rf"    (?P<var>{_NAME}) = MagicMock\(\)\n"
        rf"    (?P<receiver>{_NAME}(?:\.[A-Za-z_]+)*)\.services_required\.audit_client = "
        rf"(?P=var)\n"
        rf"    return (?P=var)\n",
        re.M,
    )

    def sub(match: re.Match[str]) -> str:
        context = (
            match.group("params").split(",")[0].split(":")[0].split("=")[0].strip()
        )
        if not context:
            return match.group(0)
        return (
            f"def {match.group('name')}({match.group('params')}) -> AuditClientFixture:\n"
            f"    return attach_audit({context})\n"
        )

    return pattern.sub(sub, text)


# The contract context fields `build_event()` reads from the mock context. A test that asserts one
# of them already names the value the fixture must carry, so the assertion is the source; the
# defaults below are the fallback for a test that never reads the field.
CONTEXT_FIELDS = {
    "session_id": ("session", "session_id", "test-session-id"),
    "turn_id": ("turn", "current_turn_id", "test-turn-id"),
    "workflow_id": ("workflow", "workflow_id", "test-workflow-id"),
    "task_id": ("workflow", "current_task_id", "test-task-id"),
}


def _fixture_mock(text: str) -> str:
    """A test body that built its own audit mock reads the fixture instead.

    A helper that takes the slot as a keyword argument is not rewritten here: what the helper puts
    on the slot is a per-file decision, and a rule that guesses it is what produced the corrupted
    lines this tool is meant to avoid. A mock that the next line puts on the slot is left to
    `MOCK_BLOCK`: the slot must carry the client, so the binding there is `attach_audit`, not the
    fixture tuple.
    """
    return re.sub(
        rf"^([ \t]*)({_NAME}) = MagicMock\(\)\n",
        lambda m: (
            m.group(0)
            if re.search(r"^[ \t]*" + _SLOT + rf" = {m.group(2)}\n", text, re.M)
            else (
                f"{m.group(1)}{m.group(2)} = build_audit_fixture()\n"
                if re.search(
                    rf"len\({m.group(2)}\.events\)|audit_client = {m.group(2)}\b|audit_client={m.group(2)}\b",
                    text,
                )
                else m.group(0)
            )
        ),
        text,
        flags=re.M,
    )


def _fixture_param(text: str) -> str:
    """A helper parameter that defaults to the no-client state takes the fixture, not a mock.

    Only a signature is rewritten: a call site that passes the keyword is an argument, and an
    annotation there is a syntax error.
    """
    lines = text.splitlines(keepends=True)
    out = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not re.match(r"^[ \t]*(?:async )?def [A-Za-z0-9_]+\(", line):
            out.append(line)
            index += 1
            continue
        end = index
        while end < len(lines) and not lines[end].rstrip().endswith(":"):
            end += 1
        out.append(
            re.sub(
                rf"({SLOT_PARAM})=None",
                f"{SLOT_PARAM}: AuditClientFixture | None = None",
                "".join(lines[index : end + 1]),
            )
        )
        index = end + 1
    return "".join(out)


def _fallback_binding(text: str) -> str:
    """The helper that keeps its fixture name, and the slot that holds the client."""
    text = re.sub(
        rf"([ \t]*)({_NAME}) = ({_NAME}) if \3 is not None else MagicMock\(\)\n",
        lambda m: (
            f"{m.group(1)}{m.group(2)} = {m.group(3)} or build_audit_fixture()\n"
            if m.group(3) == SLOT_PARAM
            else m.group(0)
        ),
        text,
        flags=re.M,
    )
    return re.sub(
        rf"SimpleNamespace\(\({SLOT_PARAM}\)=({_NAME})\)",
        lambda m: (
            f"SimpleNamespace({SLOT_PARAM}={m.group(1)}.client)"
            if re.search(
                rf"{m.group(1)} = {SLOT_PARAM} or build_audit_fixture\(\)", text
            )
            else m.group(0)
        ),
        text,
    )


def _no_client_refusal(text: str) -> str:
    """A test that names the no-client state asserts the refusal, not a silent skip (row 19).

    Only a test that puts the slot in the unavailable state is touched, and only the call that was
    asserted to be harmless is wrapped: the fail-closed rule makes that call raise. A test body ends
    at the next definition at the same indent, so one test that names the no-client state cannot
    decide the tests after it in the same class.
    """
    lines = text.splitlines(keepends=True)
    out = []
    index = 0
    while index < len(lines):
        line = lines[index]
        test = re.match(r"^([ \t]*)(?:async )?def (test_[A-Za-z0-9_]+)\(", line)
        if not test:
            out.append(line)
            index += 1
            continue
        indent = test.group(1)
        body = [line]
        index += 1
        while index < len(lines):
            following = lines[index]
            if following.strip() == "":
                body.append(following)
                index += 1
                continue
            if not following.startswith(indent + " "):
                break
            body.append(following)
            index += 1
        joined = "".join(body)
        has_unavailable = re.search(
            rf"{_SLOT}(?:\s*=\s*None|\.writer\.set_unavailable\(\))", joined
        )
        if not has_unavailable or "pytest.raises" in joined:
            out.extend(body)
            continue
        wrapped = []
        for statement in body:
            call = re.match(r"^([ \t]+)(\w+\.[A-Za-z_]+\(.*)$", statement)
            if call and "raise" not in statement and "assert" not in statement:
                wrapped.append(
                    f"{call.group(1)}with pytest.raises(AuditUnavailableError):\n"
                    f"{call.group(1)}    {call.group(2)}\n"
                )
            else:
                wrapped.append(statement)
        out.extend(wrapped)
    return "".join(out)


SLOT_PARAM = "audit_client"


def _helper_bind(text: str) -> str:
    """Bind the fixture on the context a helper builds, so the test reads `ctx.audit`.

    The fixture variable and the context are both local to the helper, so the rule works per helper
    block rather than over the whole module. Only the namespace that carries `services_required` is
    the context: a helper that builds the services namespace separately is a per-file decision.
    """
    result = []
    for block in re.split(r"(?m)^(?=(?:async )?def )", text):
        fixture = re.search(
            rf"({_NAME}) = {SLOT_PARAM} or build_audit_fixture\(\)\n", block
        )
        context = re.search(
            rf"^[ \t]+({_NAME}) = SimpleNamespace\([^\n]*services_required=[^\n]*\)\n",
            block,
            re.M,
        )
        if not fixture or not context:
            result.append(block)
            continue
        indent = block[: context.start()].splitlines()[-1][
            : len(block[: context.start()].splitlines()[-1])
            - len(block[: context.start()].splitlines()[-1].lstrip())
        ]
        result.append(block[: context.end()])
        result.append(f"{indent}attach_audit({context.group(1)}, {fixture.group(1)})\n")
        result.append(block[context.end() :])
    return "".join(result)
