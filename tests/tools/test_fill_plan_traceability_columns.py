"""tests/tools/test_fill_plan_traceability_columns.py

Tests for tools/fill_plan_traceability_columns.py: filling the source and Status
columns by `req` id and optional `target`, the idempotence of re-application, the
refusal of an already authored cell, the report-and-continue mode, the missing-field
and no-match failures, the usage and file errors (exit 2), and `--dry-run`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import fill_plan_traceability_columns as fptc

TABLE = """# Plan

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `scripts/a.py` | 1 | AC-1 | `tests/test_a.py` |  |
| REQ-001 |  | `scripts/b.py` | 1 | AC-1 | `tests/test_b.py` |  |
| REQ-002 |  | `scripts/a.py` | 2 | AC-2 | `tests/test_a.py` |  |
"""


@pytest.fixture()
def plan(tmp_path: Path) -> Path:
    doc = tmp_path / "plan.md"
    doc.write_text(TABLE, encoding="utf-8")
    return doc


def _run(records: list[object], tmp_path: Path, argv_extra: list[str] = []) -> int:
    records_file = tmp_path / "records.json"
    records_file.write_text(json.dumps(records), encoding="utf-8")
    return fptc.main([str(records_file), *argv_extra])


def test_fills_source_and_status_by_req(tmp_path: Path, plan: Path) -> None:
    assert (
        _run(
            [
                {
                    "path": str(plan),
                    "req": "REQ-002",
                    "source": "Requirements",
                    "status": "Explicit in issue",
                }
            ],
            tmp_path,
        )
        == 0
    )
    lines = plan.read_text(encoding="utf-8").splitlines()
    assert (
        "| REQ-002 | Requirements | `scripts/a.py` | 2 | AC-2 | `tests/test_a.py` | Explicit in issue |"
        in lines
    )


def test_target_selects_one_row(tmp_path: Path, plan: Path) -> None:
    assert (
        _run(
            [
                {
                    "path": str(plan),
                    "req": "REQ-001",
                    "target": "scripts/a.py",
                    "source": "Background",
                    "status": "Confirmed",
                },
                {
                    "path": str(plan),
                    "req": "REQ-001",
                    "target": "scripts/b.py",
                    "source": "Problem",
                    "status": "Explicit in issue",
                },
            ],
            tmp_path,
        )
        == 0
    )
    lines = plan.read_text(encoding="utf-8").splitlines()
    assert (
        "| REQ-001 | Background | `scripts/a.py` | 1 | AC-1 | `tests/test_a.py` | Confirmed |"
        in lines
    )
    assert (
        "| REQ-001 | Problem | `scripts/b.py` | 1 | AC-1 | `tests/test_b.py` | Explicit in issue |"
        in lines
    )


def test_reapplication_leaves_file_unchanged(tmp_path: Path, plan: Path) -> None:
    record = {
        "path": str(plan),
        "req": "REQ-002",
        "source": "Requirements",
        "status": "Explicit in issue",
    }
    assert _run([record], tmp_path) == 0
    first = plan.read_text(encoding="utf-8")
    assert _run([record], tmp_path) == 0
    assert plan.read_text(encoding="utf-8") == first


def test_already_authored_cell_is_refused(tmp_path: Path, plan: Path) -> None:
    assert (
        _run(
            [
                {
                    "path": str(plan),
                    "req": "REQ-002",
                    "source": "Requirements",
                    "status": "Explicit in issue",
                }
            ],
            tmp_path,
        )
        == 0
    )
    after_first = plan.read_text(encoding="utf-8")
    assert (
        _run(
            [
                {
                    "path": str(plan),
                    "req": "REQ-002",
                    "source": "Other section",
                    "status": "Explicit in issue",
                }
            ],
            tmp_path,
        )
        == 1
    )
    assert plan.read_text(encoding="utf-8") == after_first
    assert "Other section" not in plan.read_text(encoding="utf-8")


def test_missing_field_and_no_match_report_and_continue(
    tmp_path: Path, plan: Path, capsys
) -> None:
    code = _run(
        [
            {
                "path": str(plan),
                "req": "REQ-003",
                "source": "Requirements",
                "status": "Explicit in issue",
            },
            {"path": str(plan), "req": "REQ-002", "status": "Explicit in issue"},
            {
                "path": str(plan),
                "req": "REQ-002",
                "source": "Requirements",
                "status": "Explicit in issue",
            },
        ],
        tmp_path,
    )
    assert code == 1
    report = capsys.readouterr().err
    assert "no row matched req=REQ-003" in report
    assert "record has no source" in report
    lines = plan.read_text(encoding="utf-8").splitlines()
    assert (
        "| REQ-002 | Requirements | `scripts/a.py` | 2 | AC-2 | `tests/test_a.py` | Explicit in issue |"
        in lines
    )


def test_missing_records_file_and_non_array_exit_2(tmp_path: Path) -> None:
    assert fptc.main([str(tmp_path / "absent.json")]) == 2
    records_file = tmp_path / "records.json"
    records_file.write_text(json.dumps({"path": "plan.md"}), encoding="utf-8")
    assert fptc.main([str(records_file)]) == 2


def test_missing_plan_file_exits_1(tmp_path: Path) -> None:
    assert (
        _run(
            [
                {
                    "path": str(tmp_path / "absent.md"),
                    "req": "REQ-001",
                    "source": "x",
                    "status": "y",
                }
            ],
            tmp_path,
        )
        == 1
    )


def test_dry_run_prints_diff_and_writes_nothing(
    tmp_path: Path, plan: Path, capsys
) -> None:
    before = plan.read_text(encoding="utf-8")
    code = _run(
        [
            {
                "path": str(plan),
                "req": "REQ-002",
                "source": "Requirements",
                "status": "Explicit in issue",
            }
        ],
        tmp_path,
        ["--dry-run"],
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "+| REQ-002 | Requirements |" in out
    assert plan.read_text(encoding="utf-8") == before
