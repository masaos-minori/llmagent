"""tests/tools/test_fix_procedure_records.py
Unit tests for tools/fix_procedure_records.py against a procedure document in the form
`render_template.py` renders.

The tool writes only two things: the `add_import` value in the record line, and the findings bullets
under `## Assumptions`. These tests check both, and that it writes nothing else — a stale citation
step, a stale prose claim, and a test line the record no longer matches are reported, not rewritten.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import tools.fix_procedure_records as fix

BODY = (
    "## Goal\n\nClassify the module.\n\n"
    "## Assumptions\n\n- Recorded by hand.\n\n"
    "## Implementation\n### Target file\n`{module}`\n\n### Procedure\n{steps}\n"
    "### Details\n\n- Records record: `{record}`\n"
)


def _prepare(
    tmp_path: Path, module: str, record: str, steps: str = "1. Add the marker.\n"
) -> Path:
    """A procedure document and the module its record names, both under tmp_path."""
    module_path = tmp_path / "test_a.py"
    module_path.write_text(module, encoding="utf-8")
    doc = tmp_path / "procedure.md"
    doc.write_text(
        BODY.format(
            module=module_path,
            steps=steps,
            record=record.replace("{module}", str(module_path)),
        ),
        encoding="utf-8",
    )
    return doc


def _record_line(doc: Path) -> str:
    match = fix.RECORD_RE.search(doc.read_text(encoding="utf-8"))
    assert match is not None
    return match.group("record")


def test_placeholder_is_filled_with_the_value_the_module_gives(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\n\ndef test_a() -> None:\n    pass\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": <placeholder>}',
    )
    assert fix.main([str(doc)]) == 1
    assert '"add_import": false' in _record_line(doc)
    text = doc.read_text(encoding="utf-8")
    assert "- Preflight verification (2026-11-30):" in text
    assert "`add_import` is corrected from `<placeholder>` to false" in text
    assert "the module imports pytest at line 1" in text


def test_a_value_the_module_contradicts_is_corrected(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": true}',
    )
    assert fix.main([str(doc)]) == 1
    assert '"add_import": false' in _record_line(doc)
    assert "`add_import` is corrected from `true` to false" in doc.read_text(
        encoding="utf-8"
    )


def test_a_record_that_is_not_json_is_written_from_the_module(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": False}',
    )
    assert fix.main([str(doc)]) == 1
    assert '"add_import": false' in _record_line(doc)


def test_a_marker_the_module_already_carries_is_reported(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\npytestmark = pytest.mark.contract\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert fix.main([str(doc)]) == 1
    assert "executed by the marker present at current HEAD" in doc.read_text(
        encoding="utf-8"
    )
    assert "must not be applied" in doc.read_text(encoding="utf-8")


def test_a_marker_of_another_kind_is_reported_as_the_list_form(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\npytestmark = pytest.mark.repo_scan\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert fix.main([str(doc)]) == 1
    assert "[pytest.mark.repo_scan, pytest.mark.contract]" in doc.read_text(
        encoding="utf-8"
    )


def test_a_test_line_the_record_no_longer_matches_is_reported(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\n# REQ-001\n\n\ndef test_a() -> None:\n    pass\n",
        '{"path": "{module}", "pytestmark": "contract", "tests": [6], "add_import": false}',
    )
    assert fix.main([str(doc)]) == 0
    doc.write_text(
        doc.read_text(encoding="utf-8").replace('"tests": [6]', '"tests": [9]'),
        encoding="utf-8",
    )
    assert fix.main([str(doc)]) == 1
    assert '"tests": [9]' in _record_line(doc)
    assert "line 9" in doc.read_text(encoding="utf-8")


def test_a_citation_step_the_module_contradicts_is_reported_not_rewritten(
    tmp_path: Path,
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\n# REQ-001\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
        steps="1. Add the marker.\n2. Add the `REQ-003` citation clause to the module docstring.\n",
    )
    assert fix.main([str(doc)]) == 1
    text = doc.read_text(encoding="utf-8")
    assert "carries the `REQ-001` citation at line 3" in text
    assert "2. Add the `REQ-003` citation clause" in text


def test_a_contract_module_with_no_citation_and_no_step_is_reported(
    tmp_path: Path,
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert fix.main([str(doc)]) == 1
    assert "the clause has to be written" in doc.read_text(encoding="utf-8")
    assert "## Assumptions" in doc.read_text(encoding="utf-8")


def test_a_procedure_with_no_findings_is_written_by_nothing(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "characterization", "add_import": false}',
    )
    before = doc.read_text(encoding="utf-8")
    assert fix.main([str(doc)]) == 0
    assert doc.read_text(encoding="utf-8") == before


def test_dry_run_reports_without_writing(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": <placeholder>}',
    )
    before = doc.read_text(encoding="utf-8")
    assert fix.main([str(doc), "--dry-run"]) == 1
    assert doc.read_text(encoding="utf-8") == before


def test_a_procedure_without_a_record_line_is_refused(tmp_path: Path) -> None:
    doc = tmp_path / "procedure.md"
    doc.write_text("### Target file\n`tests/demo/test_b.py`\n", encoding="utf-8")
    assert fix.main([str(doc)]) == 1


def test_an_unreadable_module_is_refused(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(
            str(tmp_path / "test_a.py"), str(tmp_path / "gone.py")
        ),
        encoding="utf-8",
    )
    assert fix.main([str(doc)]) == 1


def test_a_registry_path_in_the_module_text_is_an_accepted_citation(
    tmp_path: Path,
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\n# scripts/mcp_servers/mdq\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
        steps="1. Add the marker.\n2. Add the `REQ-003` citation clause to the module docstring.\n",
    )
    state = fix.module_facts(tmp_path / "test_a.py")
    assert state is not None
    found = fix.findings(
        doc,
        '{"path": "%s", "pytestmark": "contract", "add_import": false}'
        % (tmp_path / "test_a.py"),
        state,
        frozenset({"scripts/mcp_servers/mdq"}),
    )
    assert found == [
        f"{tmp_path / 'test_a.py'}: carries the `registry path scripts/mcp_servers/mdq` citation "
        "at line 3, so the procedure's citation step is stale and the row writes the marker only."
    ]


def test_no_procedure_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        fix.main([])
