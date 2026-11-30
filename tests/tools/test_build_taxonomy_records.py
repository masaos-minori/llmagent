"""tests/tools/test_build_taxonomy_records.py
Unit tests for tools/build_taxonomy_records.py against a procedure document in the form
`render_template.py` renders.

The tool adds no classification rule of its own, so these tests check only what it reads and
refuses: the `Records record` line, the `Target file` the record must belong to, the module facts the
record must match, the citation claim, and the exit codes. The marker validation is
`apply_test_taxonomy_markers.py`'s, covered by `test_apply_test_taxonomy_markers.py`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import tools.build_taxonomy_records as build

MODULE_WITHOUT_PYTEST = (
    "from __future__ import annotations\n\n\ndef test_a() -> None:\n    pass\n"
)
MODULE_IMPORTING_PYTEST = "import pytest\n\n\ndef test_a() -> None:\n    pass\n"
RECORD_LINE = (
    '- Records record: `{"path": "{path}", "pytestmark": "contract", "tests": [], '
    '"add_import": true}`\n'
)


def _prepare(tmp_path: Path, module: str, citation_step: bool = False) -> Path:
    """A procedure document and the module its record names, both under tmp_path."""
    module_path = tmp_path / "test_a.py"
    module_path.write_text(module, encoding="utf-8")
    doc = tmp_path / "procedure.md"
    steps = "1. Add the marker.\n"
    if citation_step:
        steps += "2. Add the `REQ-003` citation clause to the module docstring.\n"
    doc.write_text(
        "## Implementation\n"
        "### Target file\n"
        f"`{module_path}`\n\n"
        f"### Procedure\n{steps}\n"
        "### Details\n\n" + RECORD_LINE.replace("{path}", str(module_path)),
        encoding="utf-8",
    )
    return doc


def _records(tmp_path: Path) -> list[dict[str, object]]:
    parsed = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert isinstance(parsed, list)
    return [r for r in parsed if isinstance(r, dict)]


def test_record_is_read_from_the_procedure(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 0
    assert _records(tmp_path) == [
        {
            "path": str(tmp_path / "test_a.py"),
            "pytestmark": "contract",
            "tests": [],
            "add_import": True,
        }
    ]


def test_records_keep_the_order_the_procedures_are_given(tmp_path: Path) -> None:
    first = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    other = tmp_path / "test_b.py"
    other.write_text(MODULE_WITHOUT_PYTEST, encoding="utf-8")
    second = tmp_path / "b.md"
    second.write_text(
        "### Target file\n"
        f"`{other}`\n\n"
        '- Records record: `{"path": "'
        + str(other)
        + '", "pytestmark": "contract", "add_import": true}`\n',
        encoding="utf-8",
    )
    assert (
        build.main([str(second), str(first), "--output", str(tmp_path / "out.json")])
        == 0
    )
    assert [r["path"] for r in _records(tmp_path)] == [
        str(other),
        str(tmp_path / "test_a.py"),
    ]


def test_recorded_test_lines_are_kept_and_validated(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    doc_text = doc.read_text(encoding="utf-8").replace('"tests": []', '"tests": [4]')
    doc.write_text(doc_text, encoding="utf-8")
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 0
    assert _records(tmp_path)[0]["tests"] == [4]

    moved = doc_text.replace('"tests": [4]', '"tests": [7]')
    doc.write_text(moved, encoding="utf-8")
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1
    assert _records(tmp_path) == []


def test_procedure_without_a_record_line_is_refused_and_the_others_continue(
    tmp_path: Path,
) -> None:
    good = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    bad = tmp_path / "bad.md"
    bad.write_text("### Target file\n`tests/demo/test_b.py`\n", encoding="utf-8")
    assert (
        build.main([str(bad), str(good), "--output", str(tmp_path / "out.json")]) == 1
    )
    assert [r["path"] for r in _records(tmp_path)] == [str(tmp_path / "test_a.py")]


def test_record_for_another_module_is_refused(tmp_path: Path) -> None:
    doc = tmp_path / "procedure.md"
    doc.write_text(
        "### Target file\n`tests/demo/test_other.py`\n\n"
        '- Records record: `{"path": "tests/demo/test_a.py", "pytestmark": "contract"}`\n',
        encoding="utf-8",
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1
    assert _records(tmp_path) == []


def test_record_missing_the_marker_is_refused(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    doc.write_text(
        doc.read_text(encoding="utf-8").replace('"pytestmark": "contract", ', ""),
        encoding="utf-8",
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1


def test_record_that_is_not_json_is_refused(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(
            '"pytestmark": "contract"', '"pytestmark": contract'
        ),
        encoding="utf-8",
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1


def test_unreadable_procedure_is_refused(tmp_path: Path) -> None:
    assert (
        build.main(
            [str(tmp_path / "absent.md"), "--output", str(tmp_path / "out.json")]
        )
        == 1
    )


def test_add_import_that_the_module_contradicts_is_refused(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_IMPORTING_PYTEST)
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1

    flipped = doc.read_text(encoding="utf-8").replace(
        '"add_import": true', '"add_import": false'
    )
    doc.write_text(flipped, encoding="utf-8")
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 0


def test_module_that_already_assigns_pytestmark_is_refused(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, "import pytest\n\npytestmark = pytest.mark.repo_scan\n")
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1


def test_verify_reports_a_citation_the_module_already_carries(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, "import pytest\n\n# REQ-001\n", citation_step=True)
    assert build.main(["--verify", str(doc)]) == 1


def test_verify_reports_a_contract_module_with_no_citation(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST)
    assert build.main(["--verify", str(doc)]) == 1
    doc.write_text(
        doc.read_text(encoding="utf-8")
        + "\n2. Add the `REQ-003` citation clause to the module docstring.\n",
        encoding="utf-8",
    )
    assert build.main(["--verify", str(doc)]) == 0


def test_verify_reads_the_numbered_procedure_step_form(tmp_path: Path) -> None:
    doc = _prepare(tmp_path, MODULE_WITHOUT_PYTEST, citation_step=True)
    assert build.main(["--verify", str(doc)]) == 0
    doc.write_text(
        doc.read_text(encoding="utf-8").replace("2. Add", "- 2. Add"),
        encoding="utf-8",
    )
    assert build.main(["--verify", str(doc)]) == 0


def test_no_procedure_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        build.main([])
