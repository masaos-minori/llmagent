"""tools/_mcp_capture_rules.py - Shape rules for the MCP test files that captured audit records.

The rules `normalize_audit_capture_tests.py` applies to the MCP test modules: the capture fixtures
and helpers that replaced a server module's logger with a mock and read the record back as a JSON
payload, the inline mock blocks the endpoint tests build, and the `detail` key=value pair
assertions. Field renames and the dict-view reads are shared with `tools/_audit_capture_rules.py`;
this module owns only the MCP shapes, because the Agent files read records through a context slot
while an MCP entry file writes through the process client bound at the call boundary.

A captured mock is replaced by the shared client fixture, bound to the boundary with the server key
as its `service` (Plan row 24), so the assertion reads the recorded events instead of a payload.

Dependency direction: a leaf module; it imports the shared rules, nothing else from `tools`.
"""

from __future__ import annotations

import re

# Both spellings of the mock type and mock call a capture helper uses; a `Mock` capture
# converts the same way a `MagicMock` one does, so the gate shape names both.
MOCK_ANNOT = r"(?:MagicMock|Mock)"
MOCK_CALL = r"(?:MagicMock|Mock)"

from tools._audit_capture_rules import (
    _NAME,
    _RECEIVER,
)

# The server key each test file's boundary client is built with (Plan row 24). A file under a
# server directory takes that directory's key; the two top-level files name their server here.
SERVER_KEYS: dict[str, str] = {
    "tests/mcp_servers/test_mdq_audit.py": "mdq",
    "tests/mcp_servers/test_write_dangerous_audit.py": "file",
    # The `file` directory holds three servers, so the directory name is not one key. A file named
    # for one service takes that service's key; a file that covers the package keeps `file`.
    "tests/mcp_servers/file/test_delete_service.py": "file_delete",
    "tests/mcp_servers/file/test_file_delete_mcp_service.py": "file_delete",
    "tests/mcp_servers/file/test_write_service.py": "file_write",
    "tests/mcp_servers/file/test_file_write_mcp_service.py": "file_write",
    "tests/mcp_servers/file/test_file_server_audit_records.py": "file_read",
}

_NAME_PARTS = rf"{_NAME}(?:\.{_NAME})*"

# A fixture body that builds a mock, puts it on the server module's logger, and hands it back.
_CAPTURE_FIXTURE = re.compile(
    rf"^def (?P<name>{_NAME})\((?P<params>[^)]*)\) -> {MOCK_ANNOT}:\n(?P<body>(?:    .*\n)*)",
    re.M,
)
# A helper that reads the record back out of the mock's info calls. Its docstring is followed by a
# blank line, so the body pattern accepts a blank line as well as an indented one.
_READER_HELPER = re.compile(
    rf"^def (?P<name>{_NAME})\((?P<param>{_NAME}): {MOCK_ANNOT}\) -> list\[dict\[str, "
    rf"(?:Any|object)\]\]:\n(?P<body>(?:    .*\n|\n)*)",
    re.M,
)
# A fixture that hands back a closure over the mock's info calls, or the client and the closure.
# A fixture whose body returns a closure over the mock. The body may hold blank lines, so the
# body pattern accepts a blank line as well as an indented one; a column-zero line ends it.
_CLOSURE_FIXTURE = re.compile(
    rf"^def (?P<name>{_NAME})\((?P<params>[^)]*)\) -> (?P<ret>Callable\[\[\], list\[dict\[str, "
    rf"(?:Any|object)\]\]\]|tuple\[TestClient, Callable\[\[\], list\[dict\[str, "
    rf"(?:Any|object)\]\]\]\])"
    rf":\n(?P<body>(?:    .*\n|\n)*)",
    re.M,
)
# A `key=value` pair asserted inside a `detail` string; the pair is one `details_json` entry.
_DETAIL_PAIR = re.compile(
    rf'"(?P<key>[a-z_]+)=(?P<value>[^"]*?)" (?P<op>not )?in (?P<var>{_NAME})(?!\[)'
)
# A whole `detail` string compared against the captured pair form.
_DETAIL_EQUAL = re.compile(rf'(?P<var>{_NAME})\["detail"\] == (?P<value>.+)$', re.M)
# The info-call reads a captured mock is replaced by. The comprehension brackets stay where the
# source put them, so the replacement carries no bracket of its own. A filter that only picked the
# JSON lines out of the mixed kvlog output is dropped; a filter on the record type becomes the
# event type.
_INFO_CALLS = re.compile(
    rf"(?:json|orjson)\.loads\((?P<var>{_NAME})\.args\[0\]\)\s+for (?P=var) in (?P<mock>{_NAME})"
    rf"\.info\.call_args_list(?:\s+if (?P<filter>(?:\[[^\]]*\]|[^\n\]])+)(?=[\]\n]|$))?"
)
# A reader that walks the mock's recorded calls instead of a comprehension over them.
_CALLS_READ = re.compile(rf"{_NAME}\.(?:info|warning)\.call_args_list")
# A filter that only selected the JSON payload lines the retired capture parsed.
_JSON_ONLY_FILTER = re.compile(r"startswith\(\"\{\"\)")
# A filter on the record type becomes the contract event type.
_EVENT_FILTER = re.compile(r"get\(\"event\"\) == \"(?P<type>[a-z_]+)\"")
# The mock-typed parameter a capture helper or test receives; it becomes the fixture.
_CAPTURE_ANNOT = re.compile(rf"(?P<var>{_NAME}): {MOCK_ANNOT}")
# An inline mock block inside a test body: the mock is created and put on the module logger.
_INLINE_BLOCK = re.compile(
    rf"(?P<indent>[ \t]+)(?P<mock>{_NAME}) = {MOCK_CALL}\(\)\n"
    rf"(?P=indent)monkeypatch\.setattr\({_NAME}, \"logger\", (?P=mock)\)\n"
)
# A test signature that needs the fixture parameter because its body reads the capture.
_TEST_SIGNATURE = re.compile(
    r"(?P<indent>[ \t]*)def (?P<name>test_[^\(]*)\((?P<params>[^)]*)\)"
)
# The shared-fixture reads an MCP test uses after conversion.
_EVENT_READ = re.compile(rf"\b{_NAME}\.events\b")
# A record read through the reader this module emits, `records(fx)[0]`. The shared rules name a dict
# view by a bare variable, so the call form needs its own patterns.
_RECORDS_BASE = rf"(?:{_NAME}\(\w*\)(?:\[\d+\])?)"
# `server_key` read as a dict key: renamed only when the indexed dict is a record dict view.
# The expected value is either the key spelled as a literal or the variable that holds it, which is
# the shape a helper that takes the key as a parameter asserts.
_RECORD_SERVER_KEY = re.compile(
    rf"(?P<var>{_RECEIVER}|{_RECORDS_BASE})\[\"server_key\"\] (?P<op>==|!=) "
    rf"(?:\"(?P<key>[a-z_]+)\"|(?P<value>[A-Za-z_][A-Za-z0-9_]*))"
)
# The gate shape: a module still captured through a logger mock, whether the mock is built by a
# fixture, an inline block, or read back as a JSON payload, plus the three retired dedicated-call
# shapes a test read as its own records.
CAPTURE_SHAPES = re.compile(
    rf"{MOCK_CALL}\(\)|\.info\.call_args_list|self\.calls\.append\(kwargs\)|"
    rf"\.append\(kwargs\)|audit[a-z_]*\.log"
)

FIXTURE_DOC = (
    '"""The shared audit-client fixture bound to this server\'s call boundary, built with the\n'
    "    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the\n"
    "    recorded event list, so an assertion reads the contract event through the fixture.\n"
    '    """'
)
RECORDS_DOC = '"""The recorded events as contract dict views."""'

# The three shapes a test used to read the retired dedicated audit call: a recording stub class put
# on the call by a fixture, a recording closure a test body built, and the dedicated file itself.
# A closure or a stub is not a contract event, so each shape is replaced by the shared fixture and
# its recorded events; the names the retired record used are then renamed by the shared rules.
_STUB_CLASS = re.compile(
    rf"^class (?P<name>{_NAME}):\n(?P<body>(?:    .*\n|\n)*)", re.M
)
_STUB_FIXTURE = re.compile(
    rf"^@pytest\.fixture\ndef (?P<name>{_NAME})\((?P<params>[^)]*)\) -> (?P<cls>{_NAME}):\n"
    rf"(?P<body>(?:    .*\n|\n)*)",
    re.M,
)
# A recording closure and the local list it filled; the blank lines between the three parts are the
# test body's own spacing, so the body pattern accepts them.
_KWARGS_CAPTURE = re.compile(
    rf"(?P<indent>[ \t]+)(?P<var>{_NAME}): list\[dict\[str, (?:Any|object)\]\] = \[\]\n"
    rf"(?P<before>(?:\n|(?P=indent)[^\n]*\n)*?)"
    # The recording closure may carry a return annotation between the parameters and the colon.
    rf"(?P=indent)def (?P<fn>{_NAME})\([^\n]*\)(?: -> [^\n]*)?:\n"
    rf"(?P=indent)    (?P=var)\.append\(kwargs\)\n"
    rf"(?P<middle>(?:\n|(?P=indent)[^\n]*\n)*?)"
    # The retired call is patched either through the module object or through the dotted name string;
    # both name the same call, so either one identifies the shape.
    rf"(?P=indent)monkeypatch\.setattr\((?:[^,\n]+, )?\"[^\"]*_audit_log\", (?P=fn)\)\n"
)
# The retired dedicated audit file a test read back. Only a variable that the test reads or checks
# is a record source: an assignment that passes the path to a service is the config field that
# stays, not an audit record.
_AUDIT_FILE_VAR = re.compile(
    rf"^(?P<indent>[ \t]+)(?P<var>{_NAME}) = [^\n]*audit[a-z_]*\.log[^\n]*\n", re.M
)
_AUDIT_FILE_READ = re.compile(
    rf"(?P<var>{_NAME})\.read_text\((?:encoding=\"utf-8\")?\)(?P<lines>\.splitlines\(\))?"
)
_AUDIT_FILE_EXISTS = re.compile(rf"(?P<var>{_NAME})\.exists\(\)")
# A record parsed from one line of the retired file: the dict view already is the record.
_RECORD_LOADS = re.compile(
    rf"(?:json|orjson)\.loads\((?P<view>records\({_NAME}\)(?:\[\d+\])?)\)"
)
# The retired `detail` string a test kept as its own variable; after conversion the value is the
# details mapping, so a pair asserted inside the retired string reads as one mapping entry.
_DETAIL_VARS = frozenset({"detail", "details"})
# The helper the source renamed; a test that still calls the retired name follows the rename.
_RETIRED_HELPER = re.compile(r"_build_audit_target_and_detail\b")
# A test that calls the call boundary. A side-effecting call is refused before the handler runs when
# no client is bound, so such a file needs the fixture even when it asserts nothing about a record.
_BOUNDARY_CALL = re.compile(r"\bdispatch_tool\(")
# Reads through the record reader this module emits: `records(fx)[0]["op"]` and
# `"op" in records(fx)[0]`. The shared rules match a bare name, so these expressions need their own
# pass; the field rename and the details mapping are the shared ones.
_RECORDS_ACCESS = re.compile(rf'(?P<var>{_RECORDS_BASE})\["(?P<key>[a-z_]+)"\]')
_RECORDS_MEMBER = re.compile(
    rf'"(?P<key>[a-z_]+)" (?P<op>not )?in (?P<var>{_RECORDS_BASE})'
)
# A `key=value` pair asserted inside a record read through the reader; the shared pair rule only sees
# a bare name, so a call form needs its own.
_RECORDS_PAIR = re.compile(
    rf'"(?P<key>[a-z_]+)=(?P<value>[^"]*?)" (?P<op>not )?in (?P<var>{_RECORDS_BASE})'
)


def server_key_for(relative: str) -> str:
    """The key this file's boundary client is built with."""
    if relative in SERVER_KEYS:
        return SERVER_KEYS[relative]
    parts = relative.split("/")
    return parts[2] if len(parts) > 2 else ""


def _binding(key: str, indent: str, *, restore: bool, param: str = "") -> list[str]:
    """The lines that bind the shared fixture to the boundary.

    A fixture body restores the slot in its own `finally`, so the previous value is saved first.
    A plain helper cannot restore after the caller returns, so it binds through `monkeypatch`,
    which is the restore the caller gets for free; the guard in `_capture_fixture` is what makes
    the `monkeypatch` parameter present.

    `key` is the key as a value, `param` is the name of the parameter that holds it, which is what
    the binding has to use when the file loops over several servers.
    """
    expr = param or repr(key)
    lines = [f"{indent}fixture = build_audit_fixture(service={expr})\n"]
    if restore:
        lines.append(f"{indent}previous = dispatch.audit_client()\n")
        lines.append(f"{indent}dispatch.configure_audit_client(fixture.client)\n")
    else:
        lines.append(
            f'{indent}monkeypatch.setattr(dispatch, "_audit_client", fixture.client)\n'
        )
    return lines


def _enclosing_params(lines: list[str], index: int) -> str:
    """The parameters of the def the call site is inside, which is where a key can come from.

    A hand-written signature is often wrapped over several lines, so the header is read up to its
    colon rather than only the line that starts the def.
    """
    for position in range(index - 1, -1, -1):
        stripped = lines[position].strip()
        if not stripped.startswith("def "):
            continue
        header = stripped
        walk = position + 1
        while walk < index and not header.endswith(":"):
            header += " " + lines[walk].strip()
            walk += 1
        return header
    return ""


def _key_literal_calls(text: str, param: str, key: str, helper: str) -> str:
    """Bind the key at a helper call site from the key the same test asserts.

    A helper that takes the key as a parameter cannot be a pytest fixture, so the call site has to
    pass a value. The test's own record assertion names the server it called, and that is the value
    the fixture was built with; the file's key is the fallback for a test that asserts no key.

    A call site inside a def that already declares the parameter passes that parameter, so it is not
    a literal site: only a def without it needs the key written out.
    """
    call = re.compile(rf"(?<!def )(?<![\w.]){helper}\((?P<args>[^)\n]*), {param}\)")
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    for index, line in enumerate(lines):
        match = call.search(line)
        if not match:
            out.append(line)
            continue
        if re.search(rf"\(\b[^)]*\b{param}\b[^)]*\):", _enclosing_params(lines, index)):
            out.append(line)
            continue
        indent = len(line) - len(line.lstrip())
        end = index + 1
        while end < len(lines):
            stripped = lines[end].strip()
            current = len(lines[end]) - len(lines[end].lstrip())
            if (
                stripped
                and current <= indent
                and stripped.startswith(("def ", "class ", "@"))
            ):
                break
            end += 1
        block = "".join(lines[index:end])
        found = re.search(rf"{param}=\"([a-z_]+)\"", block)
        literal = found.group(1) if found else key
        out.append(
            line.replace(
                match.group(0),
                f'{helper}({match.group("args")}, "{literal}")',
            )
        )
    return "".join(out)


def _kept_lines(body: str, mock: str, drop: str = "") -> list[str]:
    """The body lines that are not the retired capture: the mock, its logger patch, the JSON
    read back, the docstring the fixture doc replaces, and the hand-off of the mock."""
    kept: list[str] = []
    in_docstring = False
    for line in body.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith('"""'):
            if in_docstring:
                in_docstring = False
            else:
                in_docstring = stripped.count('"""') < 2
            continue
        if in_docstring:
            continue
        if re.search(rf"{MOCK_CALL}\(\)", line):
            continue
        if re.search(rf"monkeypatch\.setattr\({_RECEIVER}, \"logger\"", line):
            continue
        if re.search(r"(?:json|orjson)\.loads\(", line):
            continue
        if stripped in (f"return {mock}", f"yield {mock}"):
            continue
        if drop and stripped.startswith(drop):
            continue
        kept.append(line)
    return kept


def _ensure_fixture_param(text: str, fx: str) -> str:
    """Give a test the fixture when its body reads the recorded events through it.

    An autouse fixture binds the boundary but hands the test nothing, so a test that reads the
    recorded events has to name the fixture in its own signature. A signature split across lines is
    handled as one span so the parameter lands inside the parentheses. A name that is only a helper,
    not a decorated fixture, is not something pytest can inject, so a file that calls it keeps the
    call instead of the parameter.
    """
    if not re.search(rf"^@pytest\.fixture[^\n]*\ndef {fx}\(", text, re.M):
        return text
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        # An async test is a test too: the signature is checked the same way.
        head = re.match(r"^([ \t]*)(?:async )?def (test_[^\(]*)\(", line)
        if not head or f"{fx}:" in line:
            out.append(line)
            index += 1
            continue
        span = [line]
        cursor = index + 1
        depth = line.count("(") - line.count(")")
        while depth:
            span.append(lines[cursor])
            depth += lines[cursor].count("(") - lines[cursor].count(")")
            cursor += 1
        body = "".join(lines[cursor : cursor + 40])
        # A test that already receives the fixture, split across lines or named by the file's own
        # spelling, does not need the parameter twice.
        span_text = "".join(span)
        if f"{fx}:" in span_text:
            out.extend(span)
            index = cursor
            continue
        if not re.search(rf"\b{fx}[.\(]|records\({fx}\)", body):
            out.extend(span)
            index = cursor
            continue
        params = "".join(span)
        match = re.match(
            r"^(?P<head>[ \t]*(?:async )?def test_[^\(]*\()(?P<params>.*)\)(?P<tail>.*)$",
            params,
            re.S,
        )
        if not match:
            out.append(params)
            index = cursor
            continue
        already = match.group("params").rstrip().rstrip(",")
        insert = f"{fx}: AuditClientFixture"
        joined = f"{already}, {insert}" if already else insert
        out.append(f"{match.group('head')}{joined}){match.group('tail')}")
        index = cursor
    return "".join(out)


def _import_block(text: str) -> tuple[int, int]:
    """The module's top import block as `(start, end)`, end just past the last import statement.

    A parenthesized import statement spans several lines, so the block end is the line after the
    last import statement whose parentheses are closed, not the first indented continuation line.
    Blank lines between groups stay inside the block; the first line that is neither an import nor
    blank ends it. The module docstring is not part of the block, so a word in it does not count as
    a name the file already imports.
    """
    lines = text.splitlines(keepends=True)
    start = next(
        (
            i
            for i, line in enumerate(lines)
            if re.match(r"^(import |from )", line)
            and not line.startswith("from __future__")
        ),
        0,
    )
    if start == 0:
        return 0, 0
    depth = 0
    end = start
    last = start
    while end < len(lines):
        line = lines[end]
        if depth == 0:
            if not line.strip():
                end += 1
                continue
            if not re.match(r"^(import |from )", line):
                break
        depth += line.count("(") - line.count(")")
        if depth == 0:
            last = end + 1
        end += 1
    return start, last


def _imported_names(block: str) -> set[str]:
    """The names an import block brings in, not the module path it imports from.

    `from mcp_servers.dispatch import dispatch_tool` makes `dispatch_tool` usable, not `dispatch`, so
    a name check that reads every identifier in the block thinks the module object is already
    imported and skips the line the fixture body needs.
    """
    names: set[str] = set()
    for line in block.splitlines():
        line = line.strip()
        if not line or line == "(":
            continue
        match = re.match(r"^(?:from\s+(?:\S+)\s+import\s+)?(.*)$", line)
        if not match:
            continue
        rest = match.group(1)
        if line.startswith("import "):
            names.add(rest.split(" ")[0].split(".")[0])
            continue
        names.update(part.strip().rstrip(")") for part in rest.split(","))
    return names


def _ensure_mcp_imports(text: str) -> str:
    """Add the imports the MCP shape rules rely on."""
    lines = text.splitlines(keepends=True)
    start, end = _import_block(text)
    block = "".join(lines[start:end])
    # Every name the file already brings in, including the names inside a parenthesized statement.
    tokens = _imported_names(block)
    for import_line in [
        "import dataclasses\n",
        "from collections.abc import Iterator\n",
        "from mcp_servers import dispatch\n",
        "from tests.conftest import AuditClientFixture, build_audit_fixture\n",
    ]:
        line_name = import_line.split(" import ")[-1].strip()
        names = {part.strip() for part in line_name.split(",")}
        if names <= tokens:
            continue
        block += import_line
    # A helper that returns the reader is annotated as a callable, so the typing import has to come in.
    if re.search(r"\bCallable\[", text) and "Callable" not in tokens:
        block += "from collections.abc import Callable\n"
    # A hashed comparison is a call the rules introduce, so the helper it calls has to come in too;
    # a name the file already imported under its own spelling is left alone.
    if "hash_query_value(" in text and "hash_query_value" not in tokens:
        block += "from mcp_servers.audit import hash_query_value\n"
    return "".join(lines[:start]) + block + "".join(lines[end:])


def _server_key_rename(text: str, views: set[str]) -> str:
    """Rename `server_key` only where the dict being indexed is a record dict view.

    `server_key` is not a contract field: it is the `service` value the client stamps (Plan row 24).
    A tools-response or health-posture block that still carries `server_key` is an HTTP response
    shape, not an audit record, so renaming it there would assert a field the response never has.
    """

    def sub(match: re.Match[str]) -> str:
        base = match.group("var").split("[", 1)[0].split(".", 1)[0]
        if base not in views:
            return match.group(0)
        expected = match.group("key") or match.group("value")
        if match.group("key"):
            expected = f'"{expected}"'
        return f'{match.group("var")}["service"] {match.group("op")} {expected}'

    return _RECORD_SERVER_KEY.sub(sub, text)
