"""tests/tools/test_clear_gated_markers.py

Tests for tools/clear_gated_markers.py: marker replacement with the operator
record, companion-cell folding, the Pending-row and pipe guards, `--rewrite`,
`--dry-run`, and the parse errors (exit 1).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tools import clear_gated_markers as cgm

TABLE = """# Procedure

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement | Pending | \u2014 | \u2014 | Gated: waiting for plan A |
| 2 | Test | Pending | \u2014 | \u2014 | Gated: stale claim | companion note |
| 3 | Review | Completed | t | t | ok |
"""


@pytest.fixture()
def doc(tmp_path: Path) -> Path:
    document = tmp_path / "proc.md"
    document.write_text(TABLE, encoding="utf-8")
    return document


def _notes(doc: Path, step: str) -> str:
    for line in doc.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and line.split("|")[1].strip() == step:
            return line.strip("|").split("|")[5].strip()
    raise AssertionError(f"no row for step {step}")


def test_marker_replaced_and_companion_kept(doc: Path) -> None:
    assert cgm.main([str(doc), "--record", "owner decision 2026-12-01"]) == 0
    assert _notes(doc, "1") == "owner decision 2026-12-01"
    assert _notes(doc, "2") == "owner decision 2026-12-01 - companion note"
    assert _notes(doc, "3") == "ok"


def test_rewrite_fixes_phrase_inside_notes(doc: Path) -> None:
    assert (
        cgm.main(
            [str(doc), "--record", "cleared", "--rewrite", "companion note:fixed note"]
        )
        == 0
    )
    assert _notes(doc, "2") == "cleared - fixed note"


def test_seventh_cell_folds_into_six_column_row(doc: Path) -> None:
    assert cgm.main([str(doc), "--record", "cleared"]) == 0
    for line in doc.read_text(encoding="utf-8").splitlines():
        if line.startswith("| 2 |"):
            assert line.count("|") == 7  # six cells plus the outer pipes
            return
    raise AssertionError("row 2 missing")


def test_marker_on_non_pending_row_fails_and_writes_nothing(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = doc.read_text(encoding="utf-8").replace(
        "| 1 | Implement | Pending", "| 1 | Implement | Completed"
    )
    doc.write_text(text, encoding="utf-8")
    assert cgm.main([str(doc), "--record", "cleared"]) == 1
    assert "expected Pending" in capsys.readouterr().err
    assert "Gated: waiting" in _notes(doc, "1")


def test_pipe_in_record_is_rejected(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cgm.main([str(doc), "--record", "bad | record"]) == 1
    assert "contains a pipe" in capsys.readouterr().err
    assert "Gated: waiting" in _notes(doc, "1")


def test_no_marker_reports_and_exits_0(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = doc.read_text(encoding="utf-8").replace("Gated:", "done:")
    doc.write_text(text, encoding="utf-8")
    assert cgm.main([str(doc), "--record", "cleared"]) == 0
    assert "no Gated marker found" in capsys.readouterr().out


def test_missing_heading_fails(doc: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc.write_text("# Procedure\n\nno table\n", encoding="utf-8")
    assert cgm.main([str(doc), "--record", "cleared"]) == 1
    assert "error:" in capsys.readouterr().err


def test_dry_run_prints_diff_and_writes_nothing(
    doc: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = doc.read_text(encoding="utf-8")
    assert cgm.main([str(doc), "--record", "cleared", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "+++ " in out
    assert doc.read_text(encoding="utf-8") == before
