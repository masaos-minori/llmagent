"""tests/tools/test_amend_plan_batch.py
Unit tests for tools/amend_plan_batch.py against a captured `amend_plan.py` call.

The batch driver adds no amendment rule of its own, so these tests check only the
argv it builds per record, the defaults it applies, and its exit codes. The refusal
and check behavior is `amend_plan.py`'s, covered by `test_amend_plan.py`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import tools.amend_plan as ap
import tools.amend_plan_batch as batch

PLAN = "plans/demo_plan.md"
RECORDS = [
    {
        "file": "tests/demo/test_a.py",
        "responsibility": "add marker",
        "reason": "r",
        "requirement": "REQ-003",
        "evidence": "e",
        "tests": "itself",
        "step": "4",
        "class": "fallout",
        "procedure": "implementations/48_test_a.py.md",
    }
]


def _records_file(tmp_path: Path, records: list[dict[str, Any]]) -> Path:
    path = tmp_path / "records.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Record each argv `amend_plan.py` is called with, without running it."""
    seen: list[list[str]] = []

    def fake_main(argv: list[str] | None) -> int:
        seen.append(list(argv or []))
        return 0

    monkeypatch.setattr(ap, "main", fake_main)
    return seen


def test_record_builds_the_positional_plan_and_every_flag(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    records = _records_file(tmp_path, RECORDS)
    assert batch.main(["--plan", PLAN, "--records", str(records)]) == 0
    argv = calls[0]
    assert argv[0] == PLAN
    assert argv[1:] == [
        "--file",
        "tests/demo/test_a.py",
        "--responsibility",
        "add marker",
        "--reason",
        "r",
        "--requirement",
        "REQ-003",
        "--evidence",
        "e",
        "--tests",
        "itself",
        "--step",
        "4",
        "--class",
        "fallout",
        "--procedure",
        "implementations/48_test_a.py.md",
    ]


def test_command_line_defaults_fill_a_record_that_omits_them(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    record = {k: v for k, v in RECORDS[0].items() if k not in ("class", "requirement")}
    records = _records_file(tmp_path, [record])
    assert (
        batch.main(
            [
                "--plan",
                PLAN,
                "--records",
                str(records),
                "--class",
                "scope",
                "--requirement",
                "REQ-009",
            ]
        )
        == 0
    )
    argv = calls[0]
    assert argv[argv.index("--class") + 1] == "scope"
    assert argv[argv.index("--requirement") + 1] == "REQ-009"
    # The record's own value wins over the default.
    assert argv[argv.index("--file") + 1] == "tests/demo/test_a.py"


def test_dry_run_is_passed_to_every_call(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    records = _records_file(tmp_path, RECORDS)
    assert batch.main(["--plan", PLAN, "--records", str(records), "--dry-run"]) == 0
    assert calls[0][-1] == "--dry-run"


def test_missing_required_field_stops_the_batch(
    tmp_path: Path, calls: list[list[str]]
) -> None:
    record = {k: v for k, v in RECORDS[0].items() if k != "evidence"}
    records = _records_file(tmp_path, [record, dict(RECORDS[0])])
    assert batch.main(["--plan", PLAN, "--records", str(records)]) == 2
    assert len(calls) == 0


def test_refused_record_is_reported_and_the_batch_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    codes = [1, 0]
    seen: list[list[str]] = []

    def fake_main(argv: list[str] | None) -> int:
        seen.append(list(argv or []))
        return codes[len(seen) - 1]

    monkeypatch.setattr(ap, "main", fake_main)
    records = _records_file(tmp_path, [dict(RECORDS[0]), dict(RECORDS[0])])
    assert batch.main(["--plan", PLAN, "--records", str(records)]) == 1
    assert len(seen) == 2


def test_unreadable_records_file_is_a_usage_error(tmp_path: Path) -> None:
    assert batch.main(["--plan", PLAN, "--records", str(tmp_path / "absent.json")]) == 2


def test_empty_records_array_is_a_usage_error(tmp_path: Path) -> None:
    records = _records_file(tmp_path, [])
    assert batch.main(["--plan", PLAN, "--records", str(records)]) == 2
