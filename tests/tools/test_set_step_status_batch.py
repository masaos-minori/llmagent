"""tests/tools/test_set_step_status_batch.py

Tests for tools/set_step_status_batch.py: record application through the shared
status-table engine, the notes-replace idempotence, the timestamp stamping rules,
the explicit `started`/`completed` overrides, the failure report-and-continue mode,
the usage and file errors (exit 2), `--dry-run`, and `SOURCE_DATE_EPOCH`.
"""

from __future__ import annotations

import datetime
import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tools import set_step_status_batch as ssb

TABLE = """# Procedure

### Execution Status

| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the procedure | Pending | \u2014 | \u2014 | \u2014 |
| 2 | Validate | Pending | \u2014 | \u2014 | gate: owner |
"""


_STAMP_A = "20261217-090000"
_STAMP_B = "20261217-090001"


@pytest.fixture()
def procedure(tmp_path: Path) -> Path:
    doc = tmp_path / "proc.md"
    doc.write_text(TABLE, encoding="utf-8")
    return doc


def _run(records: Sequence[object], tmp_path: Path, argv_extra: list[str] = []) -> int:
    records_file = tmp_path / "records.json"
    records_file.write_text(json.dumps(records), encoding="utf-8")
    return ssb.main([str(records_file), *argv_extra])


def _cells(doc: Path, step: int) -> list[str]:
    for line in doc.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and line.split("|")[1].strip() == str(step):
            return [cell.strip() for cell in line.strip("|").split("|")]
    raise AssertionError(f"no row for step {step}")


def test_record_applies_row_and_stamps_started(procedure: Path, tmp_path: Path) -> None:
    assert (
        _run([{"path": str(procedure), "step": 1, "status": "In Progress"}], tmp_path)
        == 0
    )
    cells = _cells(procedure, 1)
    assert cells[2] == "In Progress"
    assert cells[3] != "\u2014"


def test_notes_replace_is_idempotent(procedure: Path, tmp_path: Path) -> None:
    # Both calls carry the same explicit stamps, so no wall-clock read can straddle a second.
    record = [
        {
            "path": str(procedure),
            "step": 1,
            "status": "Completed",
            "notes": "done",
            "started": _STAMP_A,
            "completed": _STAMP_A,
        }
    ]
    assert _run(record, tmp_path) == 0
    first = procedure.read_text(encoding="utf-8")
    assert _run(record, tmp_path) == 0
    assert procedure.read_text(encoding="utf-8") == first


def test_notes_replace_keeps_the_notes_when_the_stamps_differ(
    procedure: Path, tmp_path: Path
) -> None:
    """Two calls one second apart replace the stamps and leave the notes cell unchanged."""

    def record(stamp: str) -> list[object]:
        return [
            {
                "path": str(procedure),
                "step": 1,
                "status": "Completed",
                "notes": "done",
                "started": stamp,
                "completed": stamp,
            }
        ]

    assert _run(record(_STAMP_A), tmp_path) == 0
    first = _cells(procedure, 1)
    assert first[2:] == ["Completed", _STAMP_A, _STAMP_A, "done"]
    assert _run(record(_STAMP_B), tmp_path) == 0
    second = _cells(procedure, 1)
    assert second[2:] == ["Completed", _STAMP_B, _STAMP_B, "done"]


def test_description_selects_row_and_keeps_other_rows(
    procedure: Path, tmp_path: Path
) -> None:
    assert (
        _run(
            [
                {
                    "path": str(procedure),
                    "description": "Validate",
                    "status": "Completed",
                }
            ],
            tmp_path,
        )
        == 0
    )
    assert _cells(procedure, 2)[2] == "Completed"
    assert _cells(procedure, 1)[2] == "Pending"


def test_explicit_timestamps_override_the_stamp(
    procedure: Path, tmp_path: Path
) -> None:
    record = [
        {
            "path": str(procedure),
            "step": 1,
            "status": "Completed",
            "started": "20260101-000000",
            "completed": "20260102-000000",
        }
    ]
    assert _run(record, tmp_path) == 0
    cells = _cells(procedure, 1)
    assert cells[3] == "20260101-000000"
    assert cells[4] == "20260102-000000"


def test_failures_are_reported_and_the_others_still_apply(
    procedure: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    records = [
        {"path": str(tmp_path / "missing.md"), "step": 1, "status": "Completed"},
        {"path": str(procedure), "step": "x", "status": "Completed"},
        {"path": str(procedure), "step": 1, "status": "Completed"},
    ]
    assert _run(records, tmp_path) == 1
    err = capsys.readouterr().err
    assert "source file not found" in err
    assert "step must be an integer" in err
    assert _cells(procedure, 1)[2] == "Completed"


def test_malformed_records_file_exits_2(
    procedure: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    records_file = tmp_path / "records.json"
    records_file.write_text('{"path": "x"}', encoding="utf-8")
    assert ssb.main([str(records_file)]) == 2
    assert "must contain a JSON array" in capsys.readouterr().err
    assert ssb.main([str(tmp_path / "nope.json")]) == 2


def test_no_arguments_exits_2() -> None:
    with pytest.raises(SystemExit) as excinfo:
        ssb.main([])
    assert excinfo.value.code == 2


def test_dry_run_prints_diff_and_writes_nothing(
    procedure: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = procedure.read_text(encoding="utf-8")
    assert (
        _run(
            [{"path": str(procedure), "step": 1, "status": "In Progress"}],
            tmp_path,
            ["--dry-run"],
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "+++ " in out
    assert procedure.read_text(encoding="utf-8") == before


def test_source_date_epoch_makes_the_stamp_deterministic(
    procedure: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    epoch = 1767225600  # fixed instant
    monkeypatch.setenv("SOURCE_DATE_EPOCH", str(epoch))
    expected = datetime.datetime.fromtimestamp(epoch).strftime("%Y%m%d-%H%M%S")
    assert ssb._ts() == expected
    assert (
        _run([{"path": str(procedure), "step": 1, "status": "In Progress"}], tmp_path)
        == 0
    )
    assert _cells(procedure, 1)[3] == expected


def test_non_integer_epoch_exits_2(
    procedure: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "not-an-int")
    assert (
        _run([{"path": str(procedure), "step": 1, "status": "In Progress"}], tmp_path)
        == 2
    )
    assert "SOURCE_DATE_EPOCH" in capsys.readouterr().err
    assert _cells(procedure, 1)[2] == "Pending"
