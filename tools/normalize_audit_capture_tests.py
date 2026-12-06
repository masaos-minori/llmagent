#!/usr/bin/env python3
"""tools/normalize_audit_capture_tests.py - Convert audit-capture tests to the shared fixture.

Convert test modules that captured an audit record as a JSON string from a logger mock
into assertions against the shared audit-client fixture (Plan `auditsql003` row 1). An Agent module
reads the record through the context slot; an MCP module under `tests/mcp_servers/` is converted with
the MCP shapes, because its entry file writes through the process client bound at the call boundary.

The mechanical half of the conversion is done here:

- a helper that left the audit slot empty, or that attached a logger mock to it, binds the
  shared fixture instead through `tests.conftest.attach_audit`, so the recorded events are read
  through `ctx.audit.events`;
- the `info()` call assertions become assertions on the recorded events;
- `json.loads`/`orjson.loads` of a captured payload becomes a dict view of the event;
- the renamed contract fields are rewritten, and a `details_json` allow-list key is read
  through `details_json`;
- a URL-shaped value in a hash-stored record field is asserted as the hash the contract stores
  (REQ-009), and an assertion of the retired key set becomes an assertion of the contract fields.

Value types that change (a boolean becomes the JSON-literal string, an absent value becomes the
empty string) and a test that asserts the no-client state are not converted here: they are
per-file decisions and are done by hand.

The rules are in `tools/_audit_capture_rules.py` (shared) and `tools/_mcp_capture_rules.py` (the MCP
shapes); this module owns the pass order, the import block, and the file writing.

Dry-run by default; `--apply` writes through `_atomic_write.py`.

Usage:
    python tools/normalize_audit_capture_tests.py [--check] [--apply] [paths...]

Exit codes: 0 no changes, 1 changes found, 2 usage or environment error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audit_store.events import ERROR_CODES, EVENT_TYPES, OUTCOMES

from tools._atomic_write import atomic_write_text
from tools._audit_capture_rules import (
    _NAME,
    _SLOT,
    CALL_ARGS,
    CALL_ASSERT,
    CAPTURE_BLOCK,
    COMPREHENSION_FILTER,
    DECISION_SPELLINGS,
    DEFAULT_PATHS,
    DETAIL_GET,
    DETAIL_KEYS,
    DICT_ACCESS,
    EVENT_ASSIGN,
    FIELD_RENAMES,
    GATEWAY_KWARG,
    IDEM_HASH,
    IDEM_HASH_REV,
    INFO_SIDE_EFFECT,
    JSON_LITERAL_MEMBERSHIP,
    LIST_COMPREHENSION,
    LOADS,
    MEMBERSHIP,
    MOCK_BLOCK,
    REFUSAL,
    SLOT_MOCK,
    STR_ANNOT,
    VIEW_FIELDS,
    _audit_helper,
    _context_ref,
    _context_root,
    _fallback_binding,
    _fixture_mock,
    _fixture_param,
    _fixture_ref,
    _helper_bind,
    _is_event_var,
    _is_helper_line,
    _no_client_refusal,
)
from tools._audit_capture_views import (
    _asdict_bound,
    _dict_view_vars,
    _event_iter_vars,
    _event_params,
    _fix_list_reads,
    _fixture_vars,
    _helper_context,
    _list_view_vars,
    _view_field,
    detail_map,
    hashed_comparison,
    shape_set,
)
from tools._mcp_capture_rules import CAPTURE_SHAPES
from tools._mcp_capture_shapes import rewrite_mcp
from tools._tool_common import REPO_ROOT


def rewrite(text: str, relative: str = "") -> str:
    if relative.startswith("tests/mcp_servers/"):
        # The MCP capture shapes are converted first; the rules below then rename fields and
        # read dict views, the same way an Agent test reads the recorded event.
        text = rewrite_mcp(text, relative)

    # A helper that takes the slot as a keyword is rewritten first: the rules below read names the
    # fixture binding introduces.
    text = _fixture_param(text)
    text = _fallback_binding(text)
    text = _fixture_mock(text)
    text = _helper_bind(text)
    text = _helper_context(text)
    text = _audit_helper(text)
    text = _event_params(text)
    text = _no_client_refusal(text)

    # A slot path is the context, so a call that already passes the slot is corrected here.
    text = re.sub(
        rf"attach_audit\(({_SLOT})\)",
        lambda m: "attach_audit(" + _context_ref(m.group(1)) + ")",
        text,
    )

    text = _audit_helper(text)

    def capture_sub(match: re.Match[str]) -> str:
        head = match.group(0).split("\n")
        receiver_match = re.match(rf"[ \t]*({_SLOT}) = MagicMock\(\)", head[1])
        receiver = receiver_match.group(1) if receiver_match else _SLOT
        indent = head[0][: len(head[0]) - len(head[0].lstrip())]
        return f"{indent}{match.group(1)} = attach_audit({_context_ref(receiver)}).events\n"

    text = CAPTURE_BLOCK.sub(capture_sub, text)

    def mock_sub(match: re.Match[str]) -> str:
        head = match.group(0).split("\n")
        name = head[0].strip().split(" = ")[0]
        receiver_match = re.match(rf"[ \t]*({_SLOT}) = {_NAME}", head[1])
        receiver = receiver_match.group(1) if receiver_match else _SLOT
        indent = head[0][: len(head[0]) - len(head[0].lstrip())]
        root = _context_ref(receiver)
        if name == root:
            # The mock is the context itself: it stays the context and carries the fixture.
            return f"{indent}{name} = MagicMock()\n{indent}{root}.audit = attach_audit({root})\n"
        return f"{indent}{name} = attach_audit({root})\n"

    text = MOCK_BLOCK.sub(mock_sub, text)

    # A helper that put a logger mock on the slot keeps the fixture binding: a bare mock there
    # records nothing an assertion can read.
    text = SLOT_MOCK.sub(
        lambda m: f"{m.group(1)}.audit = attach_audit({m.group(1)})",
        text,
    )

    text = GATEWAY_KWARG.sub("", text)

    # A helper that left the slot empty binds the fixture. In a test body the empty slot is the
    # unavailable state itself, so the binding keeps the test's meaning: the stand-in is put in the
    # state the slot was naming, and the fail-closed rule makes the call refuse.
    lines = text.splitlines(keepends=True)
    out = []
    in_test = False
    for index, line in enumerate(lines):
        name = re.match(r"^\s*(?:async )?def ([A-Za-z0-9_]+)\(", line)
        if name:
            in_test = name.group(1).startswith("test_")
        if in_test and REFUSAL.search("".join(lines[index : index + 40])):
            out.append(line)
            continue
        match = re.search(rf"({_SLOT}) = None", line)
        if not match:
            out.append(line)
            continue
        # `attach_audit` takes the context object the slot path names, so the whole receiver
        # expression is the reference: `cmd._ctx` is the context, `services_required` is its slot.
        root = match.group(1).rsplit(".services_required", 1)[0]
        indent = line[: len(line) - len(line.lstrip())]
        out.append(f"{indent}{root}.audit = attach_audit({root})\n")
        if in_test:
            out.append(f"{indent}{root}.audit.writer.set_unavailable()\n")
    text = "".join(out)

    # A helper that builds dict views from the logger call list reads the recorded events.
    text = LIST_COMPREHENSION.sub(
        lambda m: f"[dataclasses.asdict(e) for e in {m.group(1)}.events]", text
    )

    # `info()` call assertions read the recorded events.
    text = CALL_ASSERT.sub(
        lambda m: (
            f"assert len({_fixture_ref(m.group(1))}.events) == 1"
            if m.group(2) == "assert_called_once"
            else (
                f"assert not {_fixture_ref(m.group(1))}.events"
                if m.group(2) == "assert_not_called"
                else f"{_fixture_ref(m.group(1))}.events"
            )
        ),
        text,
    )
    # Fixture bindings are read once: a whole-text scan per match is quadratic on a large module.
    fixture_names = _fixture_vars(text)
    text = CALL_ARGS.sub(
        lambda m: (
            f"{_fixture_ref(m.group(1))}.events[{m.group(2) or 0}]"
            if _context_root(m.group(1)) in fixture_names
            else m.group(0)
        ),
        text,
    )

    # A captured JSON line is a recorded event; read it as a dict view.
    text = EVENT_ASSIGN.sub(
        lambda m: (
            f"{m.group(1)} = dataclasses.asdict({m.group(2)})\n"
            if m.group(2).split(".")[0] in fixture_names
            else m.group(0)
        ),
        text,
    )
    views = _dict_view_vars(text)
    event_vars = _event_iter_vars(text)
    asdict_names = _asdict_bound(text)

    def loads_sub(match: re.Match[str]) -> str:
        arg = match.group(1).strip()
        base = arg.split("[", 1)[0].split(".", 1)[0].split("(", 1)[0]
        # A name already bound to a dict view by this tool needs no parse; a comprehension
        # variable is one event of the list it iterates, so it is parsed as an event.
        if base in asdict_names and '["details_json"]' not in arg:
            return arg
        if _is_event_var(arg, views, event_vars):
            return f"dataclasses.asdict({arg})"
        return match.group(0)

    text = LOADS.sub(loads_sub, text)

    text = COMPREHENSION_FILTER.sub(
        lambda m: (
            f'{m.group(1)} if {m.group(4)}.event_type == "{m.group(3)}"'
            if _is_event_var(m.group(4), views, event_vars)
            else m.group(0)
        ),
        text,
    )

    dict_views = _dict_view_vars(text)

    def dict_sub(match: re.Match[str]) -> str:
        var, quote, key = match.group(1), match.group(2), match.group(3)
        base = var.split("[", 1)[0].split(".", 1)[0]
        if not _is_event_var(base, dict_views, event_vars):
            return match.group(0)
        key = FIELD_RENAMES.get(key, key)
        if key == "detail":
            # The retired `detail` key=value string is the contract's details mapping.
            return _view_field(var, "details_json", dict_views)
        if key in DETAIL_KEYS:
            prefix = _view_field(var, "details_json", dict_views)
            return f"{prefix}[{quote}{key}{quote}]"
        return _view_field(var, key, dict_views)

    text = re.sub(DICT_ACCESS, dict_sub, text)
    # The web_search entry file stores its target as `f"sha256:{hash}"`, so a hashed assertion in one
    # of its test files has to carry the prefix the source writes.
    text = hashed_comparison(
        text, dict_views, prefix=relative.startswith("tests/mcp_servers/web_search/")
    )
    text = shape_set(text, dict_views)

    def membership_sub(match: re.Match[str]) -> str:
        literal, negated, var = match.group(1), match.group(2), match.group(3)
        # A membership test on a serialized record is the same fact as a read on the mapping, so the
        # name inside the serialization call is the view the assertion is about.
        inner = re.search(r"json\.dumps?\(([^)]+)\)", var)
        if inner:
            var = inner.group(1)
        base = var.split("[", 1)[0].split(".", 1)[0]
        if not _is_event_var(base, dict_views, event_vars):
            return match.group(0)
        op = "!=" if negated else "=="
        present = "not in" if negated else "in"
        # A serialized-record pair is one mapping entry: `key='value'` is the key and its value, and
        # a value written with a trailing separator was read as the start of a field in the retired
        # `detail` string, so the prefix form is the fact.
        pair = re.match(r"^([a-z_]+)=(.*)$", literal)
        if pair and base in dict_views:
            key, value = pair.group(1), pair.group(2).strip("'")
            key = FIELD_RENAMES.get(key, key)
            prefix = _view_field(var, "details_json", dict_views)
            if not value or value == " ":
                return f'"{key}" {present} {prefix}'
            if value.endswith("|"):
                return f'{prefix}["{key}"].startswith("{value[:-1]}")'
            return f'{prefix}["{key}"] {op} "{value}"'
        # A pair inside a serialized record is one mapping entry: `key='value'` names the key and its
        # value, and a value written with a trailing separator was read as the start of a field in the
        # retired `detail` string, so the prefix form is the fact.
        pair = re.match(r"^([a-z_]+)=(.*)$", literal)
        if pair and base in dict_views:
            key, value = pair.group(1), pair.group(2).strip("'")
            key = FIELD_RENAMES.get(key, key)
            prefix = _view_field(var, "details_json", dict_views)
            if not value or value == " ":
                return f'"{key}" {present} {prefix}'
            if value.endswith("|"):
                return f'{prefix}["{key}"].startswith("{value[:-1]}")'
            return f'{prefix}["{key}"] {op} "{value}"'
        if literal in EVENT_TYPES:
            return f'{_view_field(var, "event_type", dict_views)} {op} "{literal}"'
        if literal in DECISION_SPELLINGS or literal.startswith("denied"):
            prefix = _view_field(var, "details_json", dict_views)
            return f'{prefix}["decision"] {op} "{literal}"'
        if literal in DETAIL_KEYS:
            prefix = _view_field(var, "details_json", dict_views)
            return f'"{literal}" {present} {prefix}'
        if literal in FIELD_RENAMES and base in dict_views:
            return f'"{FIELD_RENAMES[literal]}" {present} {var}'
        if literal in OUTCOMES:
            return f'{_view_field(var, "outcome", dict_views)} {op} "{literal}"'
        if literal in ERROR_CODES:
            return f'{_view_field(var, "error_code", dict_views)} {op} "{literal}"'
        # A payload substring assertion keeps its meaning on the serialized record; a name that is
        # already a dict view is serialized as it is.
        if base in dict_views:
            return f'"{literal}" {present} json.dumps({base})'
        return f'"{literal}" {present} json.dumps(dataclasses.asdict({base}))'

    text = MEMBERSHIP.sub(membership_sub, text)

    fixture_names = _fixture_vars(text)

    def side_effect_sub(match: re.Match[str]) -> str:
        name, expr = match.group(1), match.group(2)
        if name not in fixture_names:
            return match.group(0)
        return f"{name}.writer.set_append_error({expr})"

    text = INFO_SIDE_EFFECT.sub(side_effect_sub, text)

    # A `x: str = ...` capture line is a recorded-event list; the annotation goes with it.
    lines = text.splitlines(keepends=True)
    in_helper = False
    for index, line in enumerate(lines):
        in_helper = _is_helper_line(line)
        if in_helper:
            continue
        lines[index] = STR_ANNOT.sub(lambda m: f"{m.group(1)} = {m.group(2)}", line)
    text = "".join(lines)

    view_fields = VIEW_FIELDS
    view_names = _dict_view_vars(text)
    text = re.sub(
        rf"\b({_NAME})\.([A-Za-z_][A-Za-z0-9_]*)",
        lambda m: (
            f'{m.group(1)}["{m.group(2)}"]'
            if m.group(1) in view_names and m.group(2) in view_fields
            else m.group(0)
        ),
        text,
    )

    def json_literal_sub(match: re.Match[str]) -> str:
        key, value, negated, var = (
            match.group(1),
            match.group(2),
            match.group(3),
            match.group(4),
        )
        base = var.split("[", 1)[0].split(".", 1)[0]
        if not _is_event_var(base, dict_views):
            return match.group(0)
        key = FIELD_RENAMES.get(key, key)
        prefix = (
            _view_field(var, "details_json", dict_views)
            if key in DETAIL_KEYS
            else _view_field(var, key, dict_views)
        )
        suffix = f'["{key}"]' if key in DETAIL_KEYS else ""
        return f'{prefix}{suffix} {"!=" if negated else "=="} "{value}"'

    text = JSON_LITERAL_MEMBERSHIP.sub(json_literal_sub, text)
    # The details mapping is read last, so no other rule adds to its output.
    text = detail_map(text, dict_views)

    # A `details_json` value that a test read as a mapping is the canonical JSON string, so the
    # assertion parses it. A raw logical call id in a hash assertion is the value being hashed.
    text = DETAIL_GET.sub(lambda m: f"json.loads({m.group(1)})[{m.group(2)}]", text)

    def idem_sub(match: re.Match[str]) -> str:
        hashed, raw = match.group(1), match.group(2)
        if "idempotency_key_hash" not in hashed:
            hashed, raw = raw, hashed
        # A value that is already a hash is the stored form; the rule must not hash it twice.
        if re.fullmatch(r'"[0-9a-f]{64}"', raw) or "sha256(" in raw:
            return match.group(0)
        return f"{hashed} == hashlib.sha256({raw}.encode('utf-8')).hexdigest()"

    text = IDEM_HASH.sub(idem_sub, text)
    text = IDEM_HASH_REV.sub(idem_sub, text)

    # A `details_json` value is a string: a boolean keeps the JSON-literal spelling and an
    # absent value the empty string, so the comparison is against the string form.
    text = re.sub(
        r"((?:\[\"details_json\"\]|\B\.details_json)\[\"[A-Za-z_][A-Za-z0-9_]*\"\]) is (not None|True|False|None)",
        lambda m: (
            f'{m.group(1)} != ""'
            if m.group(2) == "not None"
            else f"{m.group(1)} == {_string_form(m.group(2))}"
        ),
        text,
    )
    return _fix_list_reads(text, _list_view_vars(text))


def _string_form(literal: str) -> str:
    """The contract string a Python literal becomes as a `details_json` value."""
    if literal == "True":
        return '"true"'
    if literal == "False":
        return '"false"'
    return '""'


def _import_block_imports(text: str) -> tuple[int, int]:
    """The half-open line range of the module's top import block, blank lines included."""
    lines = text.splitlines(keepends=True)
    start = next(
        (
            i
            for i, line in enumerate(lines)
            if re.match(r"^(import |from )", line)
            and not line.startswith("from __future__")
        ),
        None,
    )
    if start is None:
        return 0, 0
    end = start
    while end < len(lines) and (
        re.match(r"^(import |from )", lines[end])
        or lines[end].startswith("(")
        or not lines[end].strip()
    ):
        end += 1
    return start, end


def _drop_unused_imports(text: str) -> str:
    """Remove a top-level module import the converted assertions no longer use."""
    start, end = _import_block_imports(text)
    if start == end:
        return text
    lines = text.splitlines(keepends=True)
    body = "".join(lines[end:])
    kept = []
    for line in lines[start:end]:
        match = re.match(r"^import ([a-z_]+)\n$", line)
        if not match:
            kept.append(line)
            continue
        name = match.group(1)
        # A module passed to `monkeypatch.setattr(name, ...)` is still used, only without a dot.
        if re.search(rf"\b{name}\.", body) or re.search(
            rf"\bsetattr\(\s*{name}\b", body
        ):
            kept.append(line)
    return "".join(lines[:start] + kept + lines[end:])


def _insert_imports(text: str) -> str:
    """Put the imports the converted assertions need at the top of the module import block."""
    start, end = _import_block_imports(text)
    if start == end:
        return text
    lines = text.splitlines(keepends=True)
    block = "".join(lines[start:end])
    needed = []
    if "dataclasses.asdict(" in text and not re.search(
        r"^import dataclasses$|^from dataclasses import", block, re.M
    ):
        needed.append("import dataclasses\n")
    if "json.dumps(" in text and not re.search(r"^import json$", block, re.M):
        needed.append("import json\n")
    if "hashlib.sha256(" in text and not re.search(r"^import hashlib$", block, re.M):
        needed.append("import hashlib\n")
    if re.search(r"\bSimpleNamespace\(", text) and not re.search(
        r"^from types import .*SimpleNamespace", block, re.M
    ):
        needed.append("from types import SimpleNamespace\n")
    if re.search(r"\bAuditUnavailableError\b", text) and not re.search(
        r"from audit_store\.client import .*AuditUnavailableError", block, re.M
    ):
        needed.append("from audit_store.client import AuditUnavailableError\n")
    # A hashed record value is asserted through the audit helper that produced the hash.
    if re.search(r"\bhash_query_value\(", text) and not re.search(
        r"from mcp_servers\.audit import .*hash_query_value", block, re.M
    ):
        needed.append("from mcp_servers.audit import hash_query_value\n")
    # A retired key-set assertion becomes an assertion of the contract field names.
    if "dataclasses.fields(AuditEvent)" in text and not re.search(
        r"from audit_store\.events import .*AuditEvent", block, re.M
    ):
        needed.append("from audit_store.events import AuditEvent\n")
    # A hand decision compares a hashed detail value through the helper that produced it.
    if re.search(r"\bcarry_value\(", text) and not re.search(
        r"from audit_store\.events import .*carry_value", block, re.M
    ):
        needed.append("from audit_store.events import carry_value\n")
    # A fixture body that binds the boundary names the module it configures.
    if re.search(r"\bdispatch\.", text) and not re.search(
        r"^from mcp_servers import dispatch$", block, re.M
    ):
        needed.append("from mcp_servers import dispatch\n")
    if re.search(r"\bIterator\b", text) and not re.search(
        r"from collections\.abc import .*Iterator", block, re.M
    ):
        needed.append("from collections.abc import Iterator\n")
    original_block = "".join(lines[start:end])
    conftest = [
        name
        for name in ("attach_audit", "AuditClientFixture", "build_audit_fixture")
        if re.search(rf"\b{name}\b", text)
        and not re.search(rf"from tests\.conftest import .*{name}", block, re.M)
    ]
    if conftest:
        existing = re.search(r"^from tests\.conftest import (.*)$", block, re.M)
        if existing:
            names = sorted({*existing.group(1).split(", "), *conftest})
            old_line = existing.group(0) + "\n"
            block = block.replace(
                old_line, "from tests.conftest import " + ", ".join(names) + "\n"
            )
        else:
            needed.append("from tests.conftest import " + ", ".join(conftest) + "\n")
    if not needed and block == original_block:
        return _drop_unused_imports(text)
    return _drop_unused_imports(
        "".join(lines[:start]) + "".join(needed) + block + "".join(lines[end:])
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="report only, do not write"
    )
    parser.add_argument("--apply", action="store_true", help="write the changes")
    parser.add_argument(
        "--imports-only",
        action="store_true",
        help="reconcile the imports with the names the file uses, without converting the body",
    )
    parser.add_argument("paths", nargs="*", default=DEFAULT_PATHS)
    args = parser.parse_args(argv)

    if args.check and args.apply:
        print("--check and --apply are mutually exclusive", file=sys.stderr)
        return 2

    changed: list[Path] = []
    for root in args.paths:
        path = Path(root)
        files = [path] if path.is_file() else sorted(path.rglob("test_*.py"))
        for file in files:
            text = file.read_text(encoding="utf-8")
            relative = str(file.resolve().relative_to(REPO_ROOT))
            # A file that already binds the fixture through `attach_audit` has no `audit_client`
            # left, so the conversion gate accepts either spelling, plus the MCP capture shapes.
            # A hand decision can read the record through the shared fixture without keeping any
            # retired shape, so a call to the fixture is a gate signal too.
            if (
                "audit_client" not in text
                and "attach_audit(" not in text
                and "build_audit_fixture(" not in text
                and not CAPTURE_SHAPES.search(text)
            ):
                continue
            if args.imports_only:
                # A decision can add a name the rules never saw, so the import pass has to be able
                # to run again after the decisions without re-converting the body.
                updated = _insert_imports(text)
            else:
                updated = rewrite(text, relative)
                if updated == text:
                    continue
                updated = _insert_imports(updated)
            if updated == text:
                continue
            changed.append(file)
            if args.apply:
                atomic_write_text(file, updated)

    for file in changed:
        print(file)
    return 1 if changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
