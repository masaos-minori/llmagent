"""tests/tools/test_build_taxonomy_records.py
Unit tests for tools/build_taxonomy_records.py against a procedure document in the form
`render_template.py` renders.

The tool adds no classification rule of its own, so these tests check only what it reads and
refuses: the `Records record` line, the `Target file` the record must belong to, and the exit
codes. The marker validation is `apply_test_taxonomy_markers.py`'s, covered by
`test_apply_test_taxonomy_markers.py`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import tools.build_taxonomy_records as build

DOC = """## Implementation
### Target file
`tests/demo/test_a.py`

### Details

- Records record: `{"path": "tests/demo/test_a.py", "pytestmark": "contract", "add_import": true}`
"""


def _doc(tmp_path: Path, text: str, name: str = "procedure.md") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _records(tmp_path: Path) -> list[dict[str, object]]:
    parsed = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert isinstance(parsed, list)
    return [r for r in parsed if isinstance(r, dict)]


def test_record_is_read_from_the_procedure(tmp_path: Path) -> None:
    doc = _doc(tmp_path, DOC)
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 0
    assert _records(tmp_path) == [
        {
            "path": "tests/demo/test_a.py",
            "pytestmark": "contract",
            "add_import": True,
            "tests": [],
        }
    ]


def test_records_keep_the_order_the_procedures_are_given(tmp_path: Path) -> None:
    first = _doc(tmp_path, DOC, "a.md")
    second = _doc(tmp_path, DOC.replace("test_a.py", "test_b.py"), "b.md")
    assert (
        build.main([str(second), str(first), "--output", str(tmp_path / "out.json")])
        == 0
    )
    assert [r["path"] for r in _records(tmp_path)] == [
        "tests/demo/test_b.py",
        "tests/demo/test_a.py",
    ]


def test_recorded_test_lines_are_kept(tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        DOC.replace('"add_import": true', '"tests": [12, 15], "add_import": false'),
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 0
    assert _records(tmp_path)[0]["tests"] == [12, 15]
    assert _records(tmp_path)[0]["add_import"] is False


def test_procedure_without_a_record_line_is_refused_and_the_others_continue(
    tmp_path: Path,
) -> None:
    good = _doc(tmp_path, DOC, "good.md")
    bad = _doc(tmp_path, "### Target file\n`tests/demo/test_b.py`\n", "bad.md")
    assert (
        build.main([str(bad), str(good), "--output", str(tmp_path / "out.json")]) == 1
    )
    assert [r["path"] for r in _records(tmp_path)] == ["tests/demo/test_a.py"]


def test_record_for_another_module_is_refused(tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        "### Target file\n`tests/demo/test_other.py`\n\n"
        '- Records record: `{"path": "tests/demo/test_a.py", "pytestmark": "contract"}`\n',
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1
    assert _records(tmp_path) == []


def test_record_without_a_target_file_section_is_refused(tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        '- Records record: `{"path": "tests/demo/test_a.py", "pytestmark": "contract"}`\n',
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1
    assert _records(tmp_path) == []


def test_record_missing_the_marker_is_refused(tmp_path: Path) -> None:
    doc = _doc(tmp_path, DOC.replace('"pytestmark": "contract", ', ""))
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1


def test_record_that_is_not_json_is_refused(tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        DOC.replace('"pytestmark": "contract"', '"pytestmark": contract'),
    )
    assert build.main([str(doc), "--output", str(tmp_path / "out.json")]) == 1


def test_unreadable_procedure_is_refused(tmp_path: Path) -> None:
    assert (
        build.main(
            [str(tmp_path / "absent.md"), "--output", str(tmp_path / "out.json")]
        )
        == 1
    )


def test_no_procedure_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        build.main([])
