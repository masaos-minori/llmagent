"""tests/tools/test_apply_phase4_cycle.py
Unit tests for tools/apply_phase4_cycle.py.

A cycle is the calls the tool makes for one procedure, so the tests drive one cycle at a time and patch
`run_command`, where the tool's only external calls happen: the marker writer and the targeted pytest run.
The cycle's own decisions - which record a procedure documents, whether the module contradicts it, and
whether a marker already present makes the write unnecessary - are what the tests assert.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import tools.apply_phase4_cycle as cycle_tool

BODY = (
    "## Goal\n\nClassify the module.\n\n"
    "## Assumptions\n\n- Recorded by hand.\n\n"
    "## Implementation\n### Target file\n`{module}`\n\n### Procedure\n1. Add the marker.\n"
    "### Details\n\n- Records record: `{record}`\n"
)


def _prepare(tmp_path: Path, module: str, record: str) -> Path:
    """A procedure document and the module its record names, both under tmp_path."""
    module_path = tmp_path / "test_a.py"
    module_path.write_text(module, encoding="utf-8")
    doc = tmp_path / "procedure.md"
    doc.write_text(
        BODY.format(
            module=module_path, record=record.replace("{module}", str(module_path))
        ),
        encoding="utf-8",
    )
    return doc


def _is_pytest(argv: list[str]) -> bool:
    """Whether a cycle command is the targeted pytest run rather than the marker writer."""
    return "pytest" in argv


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[list[str]]:
    """The commands a cycle ran, with the writer writing and pytest reporting one passed test."""
    seen: list[list[str]] = []

    def fake(argv: list[str]) -> tuple[int, str]:
        seen.append(argv)
        if _is_pytest(argv):
            return 0, "1 passed in 0.01s"
        record = json.loads(Path(argv[1]).read_text(encoding="utf-8"))[0]
        Path(record["path"]).write_text(
            "import pytest\n\npytestmark = pytest.mark.contract\n", encoding="utf-8"
        )
        return 0, "1 file changed"

    monkeypatch.setattr(cycle_tool, "run_command", fake)
    return seen


def test_a_cycle_reports_the_record_it_writes_and_the_test_result(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert cycle_tool.main([str(doc)]) == 0
    assert len(calls) == 2
    assert not _is_pytest(calls[0])
    assert _is_pytest(calls[1])


def test_dry_run_reports_the_cycle_without_writing_or_testing(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    before = (tmp_path / "test_a.py").read_text(encoding="utf-8")
    assert cycle_tool.main([str(doc), "--dry-run"]) == 0
    assert calls == []
    assert (tmp_path / "test_a.py").read_text(encoding="utf-8") == before


def test_a_marker_already_present_makes_the_write_unnecessary(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\npytestmark = pytest.mark.contract\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert cycle_tool.main([str(doc)]) == 0
    assert len(calls) == 1
    assert _is_pytest(calls[0])
    assert "skipped" in cycle_tool.run_cycle(doc, False, tmp_path)["applied"]


def test_a_marker_of_another_kind_refuses_the_write(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\npytestmark = pytest.mark.repo_scan\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    assert cycle_tool.main([str(doc)]) == 1
    assert calls == []
    assert "list form" in cycle_tool.run_cycle(doc, False, tmp_path)["applied"]


def test_a_record_that_is_not_json_is_refused(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": <placeholder>}',
    )
    assert cycle_tool.main([str(doc)]) == 1
    assert calls == []


def test_a_failing_module_reports_the_cycle_as_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )

    def fake(argv: list[str]) -> tuple[int, str]:
        if _is_pytest(argv):
            return 1, "1 failed in 0.01s"
        return 0, "1 file changed"

    monkeypatch.setattr(cycle_tool, "run_command", fake)
    assert cycle_tool.main([str(doc)]) == 1


def test_a_writer_refusal_stops_the_cycle_before_the_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": true}',
    )

    def fake(argv: list[str]) -> tuple[int, str]:
        if _is_pytest(argv):
            raise AssertionError("a cycle that refuses a write must not run the test")
        return 1, "already imports pytest"

    monkeypatch.setattr(cycle_tool, "run_command", fake)
    assert cycle_tool.main([str(doc)]) == 1


def test_a_preflight_finding_is_reported_with_the_cycle(tmp_path: Path) -> None:
    doc = _prepare(
        tmp_path,
        "import pytest\n\n# REQ-001\n",
        '{"path": "{module}", "pytestmark": "contract", "add_import": false}',
    )
    doc.write_text(
        doc.read_text(encoding="utf-8").replace(
            "1. Add the marker.",
            "1. Add the marker.\n2. Add the `REQ-003` citation clause to the module docstring.",
        ),
        encoding="utf-8",
    )
    cycle = cycle_tool.run_cycle(doc, True, tmp_path)
    assert any("citation step is stale" in bullet for bullet in cycle["preflight"])


def test_no_procedure_is_a_usage_error() -> None:
    with pytest.raises(SystemExit):
        cycle_tool.main([])
