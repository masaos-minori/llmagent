"""tools/_mcp_capture_shapes.py - Capture-shape rewrite rules for the MCP test converter.

The shapes `normalize_audit_capture_tests.py` rewrites in a module under `tests/mcp_servers/`: the
capture fixture, the closure fixture, the autouse fixture, the reader helper, the inline logger-mock
block, the `detail` key=value pairs, the records reads, and the stub and kwargs captures. They take
the pattern constants and the name analysis from `tools._mcp_capture_rules` and the shared field
renames and dict-view rules from `tools._audit_capture_rules`, so the base module stays under the
module-size gate. `rewrite_mcp` is the pass order for one file.

Dependency direction: imports `tools._mcp_capture_rules` and `tools._audit_capture_views`, nothing
else from `tools`.
"""

from __future__ import annotations

import re

from tools._audit_capture_rules import (
    _NAME,
    _RECEIVER,
    DETAIL_KEYS,
    FIELD_RENAMES,
    VIEW_FIELDS,
)
from tools._audit_capture_views import _dict_view_vars
from tools._mcp_capture_rules import (
    _AUDIT_FILE_VAR,
    _BOUNDARY_CALL,
    _CALLS_READ,
    _CAPTURE_ANNOT,
    _CAPTURE_FIXTURE,
    _CLOSURE_FIXTURE,
    _DETAIL_PAIR,
    _DETAIL_VARS,
    _EVENT_FILTER,
    _EVENT_READ,
    _INFO_CALLS,
    _INLINE_BLOCK,
    _JSON_ONLY_FILTER,
    _KWARGS_CAPTURE,
    _READER_HELPER,
    _RECORD_LOADS,
    _RECORD_SERVER_KEY,
    _RECORDS_ACCESS,
    _RECORDS_MEMBER,
    _RECORDS_PAIR,
    _RETIRED_HELPER,
    _STUB_CLASS,
    _STUB_FIXTURE,
    _TEST_SIGNATURE,
    FIXTURE_DOC,
    MOCK_CALL,
    RECORDS_DOC,
    SERVER_KEYS,
    _binding,
    _ensure_fixture_param,
    _ensure_mcp_imports,
    _import_block,
    _kept_lines,
    _key_literal_calls,
    _server_key_rename,
    server_key_for,
)


def _fixture_header(name: str, params: str, result: str) -> str:
    return f"def {name}({params}) -> {result}:\n"


def _capture_fixture(text: str, key: str, param: str = "") -> str:
    """Rewrite a fixture that hands back a logger mock so it hands back the shared fixture."""

    def sub(match: re.Match[str]) -> str:
        body = match.group("body")
        # A helper that only builds a MagicMock response stub is not a capture: the mock has to be
        # the one put on the server module's logger.
        if not re.search(rf"monkeypatch\.setattr\({_RECEIVER}, \"logger\"", body):
            return match.group(0)
        mock_match = re.search(rf"(?P<mock>{_NAME}) = {MOCK_CALL}\(\)", body)
        mock = mock_match.group("mock") if mock_match else _RECEIVER
        generator = "yield " in body
        params = match.group("params")
        if param:
            params = f"{params}, {param}: str" if params else f"{param}: str"
        out = [_fixture_header(match.group("name"), params, "AuditClientFixture")]
        out.append(f"    {FIXTURE_DOC}\n")
        out.extend(_binding(key, "    ", restore=generator, param=param))
        out.extend(_kept_lines(body, mock))
        if generator:
            out.append("    try:\n")
            out.append("        yield fixture\n")
            out.append("    finally:\n")
            out.append("        dispatch.configure_audit_client(previous)\n")
        else:
            out.append("    return fixture\n")
        return "".join(out)

    return _CAPTURE_FIXTURE.sub(sub, text)


def _reader_helper(text: str) -> str:
    """Rewrite a helper that parsed JSON payloads into one that reads the recorded events."""

    def sub(match: re.Match[str]) -> str:
        if not (
            _INFO_CALLS.search(match.group(0)) or _CALLS_READ.search(match.group(0))
        ):
            return match.group(0)
        out = [
            f"def {match.group('name')}({match.group('param')}: AuditClientFixture) "
            f"-> list[dict[str, str]]:\n",
            '    """The contract events the boundary client appended, as dict views (REQ-005)."""\n',
            f"    return [dataclasses.asdict(event) for event in {match.group('param')}.events]\n",
        ]
        return "".join(out)

    return _READER_HELPER.sub(sub, text)


def _closure_fixture(text: str, key: str, param: str = "") -> str:
    """Rewrite a fixture that returned a closure reading the mock into one over the fixture events."""

    def sub(match: re.Match[str]) -> str:
        body = match.group("body")
        if not (_INFO_CALLS.search(body) or _CALLS_READ.search(body)):
            return match.group(0)
        closure = re.search(
            rf"    def ({_NAME})\(\) -> list\[dict\[str, (?:Any|object)\]\]:", body
        )
        name = closure.group(1) if closure else "records"
        mock_match = re.search(rf"(?P<mock>{_NAME}) = {MOCK_CALL}\(\)", body)
        mock = mock_match.group("mock") if mock_match else _RECEIVER
        ret = (
            match.group("ret")
            .replace("dict[str, Any]", "dict[str, str]")
            .replace("dict[str, object]", "dict[str, str]")
        )
        # The lines before the retired reader closure are the fixture's own setup, and the lines
        # after it are what the fixture still hands back; only the closure body is replaced.
        lines = body.splitlines(keepends=True)
        start = next(
            index
            for index, line in enumerate(lines)
            if line.strip().startswith(f"def {name}()")
        )
        end = start + 1
        while end < len(lines) and (
            not lines[end].strip() or lines[end].startswith("        ")
        ):
            end += 1
        before, after = lines[:start], lines[end:]
        out = [_fixture_header(match.group("name"), match.group("params"), ret)]
        out.append(f"    {FIXTURE_DOC}\n")
        out.extend(_binding(key, "    ", restore=False, param=param))
        out.extend(_kept_lines("".join(before), mock))
        out.append(f"    def {name}() -> list[dict[str, str]]:\n")
        out.append(
            "        return [dataclasses.asdict(event) for event in fixture.events]\n"
        )
        if after:
            out.extend(after)
        else:
            out.append(f"    return {name}\n")
        return "".join(out)

    return _CLOSURE_FIXTURE.sub(sub, text)


def _autouse_fixture(name: str, key: str, *, reader: bool, param: str = "") -> str:
    """The per-file fixture that binds the boundary client for the tests that read records.

    A pytest fixture cannot take the test's parameter, so a file whose key comes from a parameter is
    left to the hand decisions: only a helper can receive it.
    """
    if param:
        return ""
    body = (
        "\n\n@pytest.fixture(autouse=True)\n"
        f"def {name}() -> Iterator[AuditClientFixture]:\n"
        f"    {FIXTURE_DOC}\n"
        f"    fixture = build_audit_fixture(service={key!r})\n"
        "    previous = dispatch.audit_client()\n"
        "    dispatch.configure_audit_client(fixture.client)\n"
        "    try:\n"
        "        yield fixture\n"
        "    finally:\n"
        "        dispatch.configure_audit_client(previous)\n"
    )
    return body + (_records_helper() if reader else "")


def _capture_name(text: str) -> str:
    """The name the file gives the capture, which every read of it keeps after conversion."""
    for pattern in (_INFO_CALLS, _INLINE_BLOCK, _CAPTURE_FIXTURE):
        match = pattern.search(text)
        if match:
            groups = match.groupdict()
            value = groups.get("mock") or groups.get("name")
            if value:
                return value
    return "audit"


def _inline_capture(text: str, key: str, name: str) -> str:
    """Replace an inline logger mock in a test body with the shared fixture's recorded events."""

    def reads(match: re.Match[str]) -> str:
        var = match.group("var")
        base = f"dataclasses.asdict({var}) for {var} in {name}.events"
        filter_ = match.group("filter")
        if not filter_ or _JSON_ONLY_FILTER.search(filter_):
            return base
        event = _EVENT_FILTER.search(filter_)
        if event:
            return f'{base} if {var}.event_type == "{event.group("type")}"'
        return base

    text = _INLINE_BLOCK.sub("", text)
    text = _INFO_CALLS.sub(reads, text)
    text = _CAPTURE_ANNOT.sub(
        lambda m: (
            f"{m.group('var')}: AuditClientFixture"
            if m.group("var") == name
            else m.group(0)
        ),
        text,
    )
    # A test that reads the capture must receive the fixture as a parameter.
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    for index, line in enumerate(lines):
        match = _TEST_SIGNATURE.match(line)
        if match and any(_EVENT_READ.search(x) for x in lines[index + 1 : index + 30]):
            params = match.group("params")
            if name not in params:
                params = (
                    f"{params}, {name}: AuditClientFixture"
                    if params
                    else f"{name}: AuditClientFixture"
                )
                line = line.replace(match.group("params"), params)
        out.append(line)
    joined = "".join(out)
    return joined if _EVENT_READ.search(joined) else joined


def _detail_pairs(text: str, views: set[str]) -> str:
    """Turn a `key=value` pair asserted inside a `detail` string into a `details_json` entry.

    A pair whose name is a contract field is the field itself, not an entry: the retired line put the
    event type, the tool name, and the target ahead of the pair run, so an assertion on one of those
    reads the field. A variable the retired `detail` string held as its own name is the mapping after
    conversion, so a pair asserted inside it reads the mapping directly.
    """

    def sub(match: re.Match[str]) -> str:
        key = FIELD_RENAMES.get(match.group("key"), match.group("key"))
        var = match.group("var")
        base = var.split("[", 1)[0].split(".", 1)[0]
        if base not in views and base not in _DETAIL_VARS:
            return match.group(0)
        prefix = var if base in _DETAIL_VARS else f'{var}["details_json"]'
        value = match.group("value").strip("'")
        if key in VIEW_FIELDS:
            return f'{var}["{key}"] {"not in" if match.group("op") else "=="} "{value}"'
        if key not in DETAIL_KEYS:
            return match.group(0)
        if match.group("op"):
            return f'"{key}" not in {prefix}'
        # A pair with only the separator space behind it is an empty value, which is what the
        # retired string spelled as `key=` followed by the next pair.
        value = "" if value == " " else value
        return f'{prefix}["{key}"] == "{value}"'

    return _DETAIL_PAIR.sub(sub, text)


def _records_reads(text: str) -> str:
    """Read a record through the reader helper this module emits, in contract names.

    A record read is `records(fx)[0]["key"]`, a `key=value` pair inside it, or a membership test on
    it. The shared rules name a dict view by a bare variable, so the call form is rewritten here with
    the same field mapping: a contract field is the field itself, a details key is one mapping entry.
    A call without an index is the list, not one record, so a membership test on it stays as it is.
    """

    def access(match: re.Match[str]) -> str:
        key = FIELD_RENAMES.get(match.group("key"), match.group("key"))
        if key in VIEW_FIELDS:
            return f'{match.group("var")}["{key}"]'
        if key in DETAIL_KEYS:
            return f'{match.group("var")}["details_json"]["{key}"]'
        return match.group(0)

    def member(match: re.Match[str]) -> str:
        base = match.group("var")
        if "[" not in base:
            return match.group(0)
        key = FIELD_RENAMES.get(match.group("key"), match.group("key"))
        if key not in DETAIL_KEYS:
            return match.group(0)
        prefix = "not " if match.group("op") else ""
        return f'"{key}" {prefix}in {base}["details_json"]'

    def pair(match: re.Match[str]) -> str:
        key = FIELD_RENAMES.get(match.group("key"), match.group("key"))
        base = match.group("var")
        value = match.group("value").strip("'")
        value = "" if value == " " else value
        if key in VIEW_FIELDS:
            op = "not in" if match.group("op") else "=="
            return f'{base}["{key}"] {op} "{value}"'
        if key not in DETAIL_KEYS:
            return match.group(0)
        prefix = f'{base}["details_json"]'
        if match.group("op"):
            return f'"{key}" not in {prefix}'
        return f'{prefix}["{key}"] == "{value}"'

    # The pair form first: a bare-name rule would read `records(fx)[0]` as the name `records` and
    # lose the call.
    text = _RECORDS_PAIR.sub(pair, text)
    text = _RECORDS_MEMBER.sub(member, text)
    return _RECORDS_ACCESS.sub(access, text)


def _records_helper() -> str:
    """The module-level reader a file that read the retired dedicated file now uses."""
    return (
        "\n\ndef records(fixture: AuditClientFixture) -> list[dict[str, str]]:\n"
        f"    {RECORDS_DOC}\n"
        "    return [dataclasses.asdict(event) for event in fixture.events]\n"
    )


def _fixture_name(text: str) -> str:
    """The name this file gives the shared fixture; a file that named its capture keeps it."""
    match = re.search(rf"^def ({_NAME})\([^)]*\) -> AuditClientFixture:", text, re.M)
    return match.group(1) if match else "audit"


def _stub_capture(text: str, key: str, param: str = "") -> tuple[str, bool]:
    """Replace a recording stub class and the fixture that installed it on the retired call.

    The stub recorded the kwargs the retired call received, which are the retired record names, not
    a contract event: this shape hands the test the recorded events and the shared rules rename the
    names the assertion reads. The fixture keeps its name, so the test signatures that asked for it
    keep the name too, only annotated as the shared fixture.
    """
    stubs = {
        match.group("name")
        for match in _STUB_CLASS.finditer(text)
        if re.search(r"self\.calls\.append\(", match.group("body"))
    }
    if not stubs:
        return text, False
    owners: set[str] = set()

    def fixture_sub(match: re.Match[str]) -> str:
        if match.group("cls") not in stubs:
            return match.group(0)
        name, params = match.group("name"), match.group("params")
        owners.add(name)
        if "monkeypatch" not in params:
            params = (
                "monkeypatch: pytest.MonkeyPatch"
                if not params
                else f"{params}, monkeypatch: pytest.MonkeyPatch"
            )
        out = [
            f"@pytest.fixture\ndef {name}({params}) -> Iterator[AuditClientFixture]:\n"
        ]
        out.append(f"    {FIXTURE_DOC}\n")
        out.extend(_binding(key, "    ", restore=True, param=param))
        out.append("    try:\n")
        out.append("        yield fixture\n")
        out.append("    finally:\n")
        out.append("        dispatch.configure_audit_client(previous)\n")
        out.append("\n")
        return "".join(out)

    text = _STUB_FIXTURE.sub(fixture_sub, text)
    # Only the stub class body goes: the fixtures that follow it in the file are not part of it,
    # so the removal has to stop at the next column-zero line, not at the next class.
    text = _STUB_CLASS.sub(
        lambda match: "" if match.group("name") in stubs else match.group(0),
        text,
    )
    for name in owners:
        text = re.sub(rf"\b{name}\.calls", f"records({name})", text)
        # A test that still asks the fixture for the stub keeps its parameter and gets the fixture.
        text = re.sub(
            rf"\b{name}: (?P<cls>{'|'.join(sorted(stubs))})",
            f"{name}: AuditClientFixture",
            text,
        )
    return text, True


def _kwargs_capture(text: str, key: str, param: str = "") -> tuple[str, bool]:
    """Replace a test body's recording closure over the retired call with the shared fixture.

    A closure is what the test could read before conversion; after it the only readable thing is the
    fixture's events, so the name the test gave the list becomes a reader over them and the uses that
    read it as a list become calls on the reader. A helper that builds the capture and hands it back
    keeps that shape, so the reads at its call sites are rewritten too.
    """
    readers: list[str] = []

    def sub(match: re.Match[str]) -> str:
        readers.append(match.group("var"))
        indent = match.group("indent")
        return (
            f"{indent}fixture = build_audit_fixture(service={param or repr(key)})\n"
            f'{indent}monkeypatch.setattr(dispatch, "_audit_client", fixture.client)\n'
            # The lines between the parts of the shape are the test's own code, such as another
            # patched fake; only the retired closure and its patch call go away.
            f"{match.group('before')}{match.group('middle')}"
            f"{indent}def {match.group('var')}() -> list[dict[str, str]]:\n"
            f"{indent}    return [dataclasses.asdict(event) for event in fixture.events]\n"
        )

    # The shape is matched wherever it sits, not only inside a test, because a helper can hold it.
    text = _KWARGS_CAPTURE.sub(sub, text)
    for var in readers:
        # Only a read of the capture becomes a call on the reader: the reader's own definition, the
        # helper that returns it, and the assignment that receives it keep the bare name.
        text = re.sub(rf"\b{var}\[", f"{var}()[", text)
        for wrapper in ("len", "str"):
            text = re.sub(rf"\b{wrapper}\({var}\)(?!\()", f"{wrapper}({var}())", text)
        text = re.sub(rf"\bin {var}\b(?![\[(])", f"in {var}()", text)
        text = re.sub(rf"\b{var}\b(?![\[(])(?=\s*(?:==|!=))", f"{var}()", text)
        # A helper that returns the reader is a callable, not the list it used to be.
        for helper in re.finditer(
            rf"^(?P<indent>[ \t]*)def (?P<name>{_NAME})\((?P<params>[^\n]*)\) -> list\[dict\[str, "
            rf"(?:Any|object)\]\]:\n(?P<body>(?:    .*\n|\n)*)",
            text,
            re.M,
        ):
            if f"return {var}" not in helper.group("body"):
                continue
            text = text.replace(
                helper.group(0).split("\n")[0],
                f"{helper.group('indent')}def {helper.group('name')}"
                f"({helper.group('params')}) -> Callable[[], list[dict[str, str]]]:",
            )
    return text, bool(readers)


def _audit_file_capture(text: str, key: str, fx: str) -> tuple[str, bool]:
    """Read the retired dedicated audit file through the fixture's recorded events."""
    names = {
        match.group("var")
        for match in _AUDIT_FILE_VAR.finditer(text)
        if re.search(rf"\b{match.group('var')}\.(?:read_text|exists)\(", text)
    }
    if not names:
        return text, False
    for var in sorted(names):
        # A variable that is also used outside the retired reads, such as the config value handed to
        # a server, is not the retired file: only its reads are retired, so the assignment stays.
        read_only = re.fullmatch(
            rf"[ \t]+{var} = [^\n]*audit[a-z_]*\.log[^\n]*\n"
            rf"(?:[^\n]*\b{var}\.(?:read_text|exists)\([^\n]*\n)*",
            "".join(
                line
                for line in text.splitlines(keepends=True)
                if re.search(rf"\b{var}\b", line)
            ),
        )
        if read_only:
            text = re.sub(
                rf"^[ \t]+{var} = [^\n]*audit[a-z_]*\.log[^\n]*\n", "", text, flags=re.M
            )
        # A test that read the file line by line asserted one record per line; one that read the
        # whole file asserted against the single record the retired writer wrote.
        text = re.sub(
            rf"\b{var}\.read_text\((?:encoding=\"utf-8\")?\)\.splitlines\(\)",
            f"records({fx})",
            text,
        )
        text = re.sub(
            rf"\b{var}\.read_text\((?:encoding=\"utf-8\")?\)",
            f"records({fx})[0]",
            text,
        )
        text = re.sub(rf"\b{var}\.exists\(\)", f"bool(records({fx}))", text)
        text = re.sub(rf"not bool\(records\({fx}\)\)", f"not records({fx})", text)
    return text, True


def rewrite_mcp(text: str, relative: str) -> str:
    """Apply the MCP shapes; the shared rules then rename fields and read dict views."""
    match = _RECORD_SERVER_KEY.search(text)
    # A file that loops over several servers cannot take one key from `server_key_for()`: the key it
    # asserts is its loop parameter, so the fixture has to be built with that parameter instead. The
    # literal in the assertion is the fallback value for a call site that has no such parameter.
    param = match.group("value") if match else ""
    key = (
        SERVER_KEYS.get(relative)
        or (match.group("key") if match else "")
        or server_key_for(relative)
    )
    name = _capture_name(text)
    # A parameter-keyed file passes the key to its helper, so the helper's own name is the one the
    # call sites have to gain the argument on; `_capture_name` reports the mock name, which is the
    # retired capture, not the helper.
    if param and (shape := _CAPTURE_FIXTURE.search(text)):
        name = shape.group("name")
    had_inline = bool(_INLINE_BLOCK.search(text))
    text = _capture_fixture(text, key, param)
    if param and name:
        # The helper now takes the key, so every call site passes it. The definition is already
        # rewritten above, so only the calls are touched here.
        text = re.sub(
            rf"(?<!def )(?<![\w.]){name}\((?P<args>[^)\n]*)\)",
            lambda match: f"{name}({match.group('args')}, {param})",
            text,
        )
        if not re.search(rf"^@pytest\.fixture[^\n]*\ndef {name}\(", text, re.M):
            # A plain helper is not something pytest injects, so the parameter has to be a value at
            # the call site: the key the same test asserts on its record.
            text = _key_literal_calls(text, param, key, name)
    # A helper that became a fixture reads the events through its own parameter, so a read still
    # spelled with the retired capture name inside it is the parameter, not the module-level mock.
    if param and re.search(rf"^def {re.escape(name)}\([^)]*\b{param}\b", text, re.M):
        text = re.sub(rf"\b{re.escape(name)}\.events\b", f"{param}.events", text)
    text = _closure_fixture(text, key, param)
    text = _reader_helper(text)
    text = _inline_capture(text, key, name)
    # The retired dedicated-call shapes read through the same fixture the shapes above bind, so the
    # name the file gives that fixture is the name the converted reads use.
    text, stub = _stub_capture(text, key, param)
    text, closure = _kwargs_capture(text, key, param)
    # The name the file gives the shared fixture decides the reader call, so it is read after the
    # shapes that keep a named capture fixture.
    fx = _fixture_name(text)
    text, file_reads = _audit_file_capture(text, key, fx)
    reader = stub or closure or file_reads
    text = _RETIRED_HELPER.sub("_build_audit_target_and_details", text)
    # A test that calls the boundary needs the client bound even when it asserts nothing about a
    # record: a side-effecting call is refused before the handler runs when no client is configured,
    # so a file that only checks the response still has to carry the fixture.
    boundary = bool(_BOUNDARY_CALL.search(text))
    if reader or had_inline or boundary:
        end = _import_block(text)[1]
        lines = text.splitlines(keepends=True)
        if not re.search(rf"^def {fx}\(", text, re.M):
            inserted = _autouse_fixture(fx, key, reader=reader, param=param)
        elif reader:
            inserted = _records_helper()
        else:
            inserted = ""
        text = "".join(lines[:end]) + inserted + "".join(lines[end:])
    # A read through the retired capture name is a read of the fixture this file now has; the name
    # stays only when the file defines it as a helper or a fixture. It has to be resolved before the
    # dict views are collected, so the reader helper can name the fixture.
    renamed = False
    if name != fx and not re.search(
        rf"^\s*{name} =|def {name}\(|: {name}\b", text, re.M
    ):
        before = text
        text = re.sub(rf"\b{re.escape(name)}\.events\b", f"{fx}.events", text)
        renamed = text != before
    views = _dict_view_vars(text)
    # The reader calls are a dict view too, and they have to be read before the bare-name rules,
    # which would otherwise take `records` as the variable and drop the call.
    if reader:
        text = _records_reads(text)
    text = _server_key_rename(text, views)
    text = _detail_pairs(text, views)
    # A record parsed out of one retired line is the dict view itself after conversion.
    text = _RECORD_LOADS.sub(lambda match: match.group("view"), text)
    # An autouse fixture binds the boundary but hands the test nothing, so a test that reads the
    # events has to name the fixture in its own signature.
    if reader or had_inline or renamed or boundary:
        text = _ensure_fixture_param(text, fx)
    return _ensure_mcp_imports(text)
