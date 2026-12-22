"""tests/mcp_servers/test_input_schema_source.py
Every tool `inputSchema` is built through `build_input_schema()`.

`docs/22_mcp/mcp_07_tool_schema_export_policy.md` states the shared-source rule: each server
builds `inputSchema` from its request model through `build_input_schema()`. This test scans
`scripts/mcp_servers/*/*_tools.py` and `scripts/mcp_servers/*/tools_*.py` with `ast` only (no
server module is imported) and reports every `inputSchema` value that is not such a call.

Rule `input-schema-source`: for every dictionary key `"inputSchema"`, every subscript
assignment to `["inputSchema"]`, and every keyword argument `inputSchema=`, the value must be
a call whose callee is the name `build_input_schema` or an attribute of that name. One
module is covered by a dated exception record in the shape of the mdq boundary test; a
record is valid only while its module still has a finding.

Source plan: plans/done/20261222-221723_mcpconv004_input-schema-source-rule.md.
"""

from __future__ import annotations

import ast
import sys
from datetime import date
from pathlib import Path

import pytest

from tests.mcp_servers.mdq._boundary_ast import ExceptionRecord

pytestmark = pytest.mark.contract

_ROOT = Path(__file__).resolve().parents[2]
_SERVERS = _ROOT / "scripts" / "mcp_servers"

RULE = "input-schema-source"
RECORD_FIELDS = ("rule", "module", "reason", "owner", "expiry")
UNACCEPTABLE_OWNERS = ("Team", "Unassigned")

EXCEPTIONS: tuple[ExceptionRecord, ...] = (
    ExceptionRecord(
        rule=RULE,
        module="scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py",
        reason=(
            "The four rag_pipeline tool schemas are dictionary literals; the "
            "rag_pipeline schema-models work replaces them with request models built "
            "through build_input_schema() and removes this record."
        ),
        owner="Masao SUGIMOTO",
        expiry=date(2027, 2, 28),
    ),
)


def is_build_input_schema_call(node: ast.expr) -> bool:
    """True for a call of `build_input_schema` by name or as an attribute."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == "build_input_schema"
    return isinstance(func, ast.Attribute) and func.attr == "build_input_schema"


def _is_input_schema_key(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value == "inputSchema"


def _schema_values(tree: ast.AST) -> list[ast.expr]:
    """Collect every `inputSchema` value in the three syntactic forms."""
    values: list[ast.expr] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            values.extend(
                value
                for key, value in zip(node.keys, node.values, strict=True)
                if _is_input_schema_key(key)
            )
        elif isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Subscript) and _is_input_schema_key(target.slice)
                for target in node.targets
            ):
                values.append(node.value)
        elif isinstance(node, ast.Call):
            values.extend(
                keyword.value
                for keyword in node.keywords
                if keyword.arg == "inputSchema"
            )
    return values


def find_violations(source: str, module: str) -> list[str]:
    """Return one text per `inputSchema` value that is not a `build_input_schema()` call."""
    return [
        f"{module}:{value.lineno}: inputSchema is not a build_input_schema() call"
        for value in _schema_values(ast.parse(source))
        if not is_build_input_schema_call(value)
    ]


def tools_modules() -> list[Path]:
    """Return the scanned tools modules: `*_tools.py` and `tools_*.py` one level down."""
    return sorted(
        set(_SERVERS.glob("*/*_tools.py")) | set(_SERVERS.glob("*/tools_*.py"))
    )


def record_problem(record: ExceptionRecord, root: Path, today: date) -> str:
    """Return the first problem of a record, or an empty string when it is valid."""
    missing = [name for name in RECORD_FIELDS if not getattr(record, name)]
    if missing:
        return f"{record.rule}: {record.module} is missing {', '.join(missing)}"
    if record.owner in UNACCEPTABLE_OWNERS:
        return f"{record.rule}: {record.module} owner {record.owner!r} is not a person"
    if record.expiry < today:
        return f"{record.rule}: {record.module} expired {record.expiry} (owner {record.owner})"
    if not (root / record.module).is_file():
        return f"{record.rule}: {record.module} names a module that no longer exists"
    return ""


def scan_problems(
    sources: dict[str, str],
    records: tuple[ExceptionRecord, ...],
    root: Path,
    today: date,
) -> list[str]:
    """Return every problem: findings in modules without a record, bad records, and
    records whose module has no finding."""
    covered = {record.module for record in records if record.rule == RULE}
    problems: list[str] = []
    found_in: set[str] = set()
    for module, source in sorted(sources.items()):
        findings = find_violations(source, module)
        if findings:
            found_in.add(module)
        if module not in covered:
            problems.extend(findings)
    for record in records:
        if record.rule != RULE:
            continue
        if problem := record_problem(record, root, today):
            problems.append(problem)
        elif record.module not in found_in:
            problems.append(
                f"{record.rule}: {record.module} has a record but no finding; remove the record"
            )
    return problems


def _shipped_sources() -> dict[str, str]:
    return {
        str(path.relative_to(_ROOT)): path.read_text(encoding="utf-8")
        for path in tools_modules()
    }


def test_shipped_tools_modules_follow_the_rule() -> None:
    assert scan_problems(_shipped_sources(), EXCEPTIONS, _ROOT, date.today()) == []


def test_exactly_one_exception_record_exists() -> None:
    assert [record.module for record in EXCEPTIONS] == [
        "scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py"
    ]


def test_scan_covers_both_filename_patterns() -> None:
    names = {path.name for path in tools_modules()}
    assert "git_tools.py" in names
    assert "tools_issues.py" in names
    assert len(names) >= 14


def test_scan_imports_no_server_module() -> None:
    before = {name for name in sys.modules if name.endswith("_tools")}
    _shipped_sources()
    scan_problems(_shipped_sources(), EXCEPTIONS, _ROOT, date.today())
    assert {name for name in sys.modules if name.endswith("_tools")} == before


_MODULE = "scripts/mcp_servers/synthetic/synthetic_tools.py"
_GOOD = (
    "from mcp_servers.request_contract import build_input_schema\n"
    "TOOL_LIST = [{'name': 'a', 'inputSchema': build_input_schema(Req)}]\n"
)


def _problems(source: str) -> list[str]:
    return scan_problems({_MODULE: source}, (), _ROOT, date.today())


def test_dictionary_literal_is_a_finding() -> None:
    problems = _problems(
        "TOOL_LIST = [{'name': 'a', 'inputSchema': {'type': 'object'}}]\n"
    )
    assert len(problems) == 1
    assert f"{_MODULE}:1" in problems[0]


@pytest.mark.parametrize(
    "value", ["SCHEMA", "make_schema(Req)", "other.helper(Req)", "None"]
)
def test_value_not_from_build_input_schema_is_a_finding(value: str) -> None:
    assert len(_problems(f"TOOL_LIST = [{{'inputSchema': {value}}}]\n")) == 1


def test_subscript_and_keyword_forms_are_checked() -> None:
    assert len(_problems("tool = {}\ntool['inputSchema'] = {'type': 'object'}\n")) == 1
    assert (
        len(_problems("tool = dict(name='a', inputSchema={'type': 'object'})\n")) == 1
    )


def test_build_input_schema_call_forms_pass() -> None:
    assert _problems(_GOOD) == []
    attribute = "TOOL_LIST = [{'inputSchema': contract.build_input_schema(Req)}]\n"
    assert _problems(attribute) == []


def _record(**changes: object) -> ExceptionRecord:
    fields: dict[str, object] = {
        "rule": RULE,
        "module": "scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py",
        "reason": "synthetic",
        "owner": "Masao SUGIMOTO",
        "expiry": date(2099, 1, 1),
    }
    fields.update(changes)
    return ExceptionRecord(**fields)  # type: ignore[arg-type] — object-typed dict kwargs


_LITERAL = "TOOL_LIST = [{'inputSchema': {'type': 'object'}}]\n"
_RECORDED = "scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py"


def _with_record(record: ExceptionRecord, source: str = _LITERAL) -> list[str]:
    return scan_problems({_RECORDED: source}, (record,), _ROOT, date.today())


def test_valid_record_covers_its_module() -> None:
    assert _with_record(_record()) == []


def test_expired_record_fails() -> None:
    problems = _with_record(_record(expiry=date(2000, 1, 1)))
    assert len(problems) == 1
    assert "expired" in problems[0]


def test_incomplete_record_fails() -> None:
    assert "missing reason" in _with_record(_record(reason=""))[0]
    assert "is not a person" in _with_record(_record(owner="Unassigned"))[0]


def test_missing_module_record_fails() -> None:
    record = _record(module="scripts/mcp_servers/gone/gone_tools.py")
    problems = scan_problems(
        {"scripts/mcp_servers/gone/gone_tools.py": _LITERAL},
        (record,),
        _ROOT,
        date.today(),
    )
    assert len(problems) == 1
    assert "no longer exists" in problems[0]


def test_record_without_a_finding_fails() -> None:
    problems = _with_record(_record(), source=_GOOD)
    assert len(problems) == 1
    assert "no finding" in problems[0]
