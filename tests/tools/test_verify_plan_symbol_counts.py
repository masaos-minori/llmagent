"""tests/tools/test_verify_plan_symbol_counts.py
Tests for tools/verify_plan_symbol_counts.py: re-measuring a Plan's inventory counts.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

TOOL = (
    Path(__file__).resolve().parent.parent.parent
    / "tools"
    / "verify_plan_symbol_counts.py"
)


@pytest.fixture(autouse=True)
def _cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Run each test from its own directory so the tool's roots are relative to it."""
    monkeypatch.chdir(tmp_path)
    yield


@pytest.fixture
def measured(tmp_path: Path) -> Path:
    """A `scripts/` root with two files: one carries two hits of the symbol, one carries one."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "enums.py").write_text("MemoryType\nMemoryType\n", encoding="utf-8")
    (scripts / "models.py").write_text("MemoryType\n", encoding="utf-8")
    return scripts


def _plan(tmp_path: Path, row: str, test_row: str = "") -> Path:
    body = [
        "### Symbol inventory (`REQ-001`)",
        "| Symbol | scripts/ | tests/ | docs/ | Classification |",
        "|---|---|---|---|---|",
        row.strip(),
    ]
    if test_row:
        body += ["### Test classification (`REQ-007`)", test_row.strip()]
    path = tmp_path / "plan.md"
    path.write_text("\n".join(body) + "\n", encoding="utf-8")
    return path


def _run(plan: Path, *roots: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), str(plan), *roots], capture_output=True, text=True
    )


def test_matching_row_exits_zero(tmp_path: Path, measured: Path) -> None:
    plan = _plan(
        tmp_path, "| `MemoryType` | 2 | — | — | `scripts/enums.py`, `models.py` |"
    )
    result = _run(plan, "scripts")
    assert result.returncode == 0
    assert "scripts=2" in result.stdout


def test_symbol_count_mismatch_is_reported(tmp_path: Path, measured: Path) -> None:
    plan = _plan(
        tmp_path, "| `MemoryType` | 1 | — | — | `scripts/enums.py`, `models.py` |"
    )
    result = _run(plan, "scripts")
    assert result.returncode == 1
    assert "scripts=1->2" in result.stdout


def test_meaning_split_row_is_skipped(tmp_path: Path, measured: Path) -> None:
    plan = _plan(
        tmp_path,
        "| `MemoryType` — flag | 1 | — | — | `scripts/enums.py`, `models.py` |",
    )
    result = _run(plan, "scripts")
    assert result.returncode == 0
    assert "skipped (meaning split" in result.stdout


def test_aggregate_phrase_is_verified(tmp_path: Path, measured: Path) -> None:
    plan = _plan(
        tmp_path, "| `MemoryType` — flag | 2 | — | — | 2 files under `scripts/` |"
    )
    result = _run(plan, "scripts")
    assert result.returncode == 0
    assert "plan=2 measured=2 (match)" in result.stdout

    stale = _plan(
        tmp_path, "| `MemoryType` — flag | 3 | — | — | 3 files under `scripts/` |"
    )
    result = _run(stale, "scripts")
    assert result.returncode == 1
    assert "plan=3 measured=2" in result.stdout


def test_test_hit_count_mismatch_is_reported(tmp_path: Path, measured: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_enums.py").write_text("MemoryType\n", encoding="utf-8")
    plan = _plan(
        tmp_path,
        "| `MemoryType` | 2 | 1 | — | `scripts/enums.py`, `models.py` |",
        "- `tests/test_enums.py` (2)",
    )
    result = _run(plan, "scripts", "tests")
    assert result.returncode == 1
    assert "plan=2 measured=1" in result.stdout


def test_test_hit_count_match_exits_zero(tmp_path: Path, measured: Path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_enums.py").write_text("MemoryType\n", encoding="utf-8")
    plan = _plan(
        tmp_path,
        "| `MemoryType` | 2 | 1 | — | `scripts/enums.py`, `models.py` |",
        "- `tests/test_enums.py` (1)",
    )
    assert _run(plan, "scripts", "tests").returncode == 0


def test_unnamed_measured_file_is_a_finding(tmp_path: Path, measured: Path) -> None:
    plan = _plan(tmp_path, "| `MemoryType` | 2 | — | — | names `enums.py` only |")
    result = _run(plan, "scripts")
    assert result.returncode == 1
    assert "not named=1" in result.stdout
    assert "models.py" in result.stdout


def test_file_covered_by_basename_or_aggregate_is_not_a_finding(
    tmp_path: Path, measured: Path
) -> None:
    by_basename = _plan(
        tmp_path, "| `MemoryType` | 2 | — | — | `enums.py` and `models.py` |"
    )
    assert _run(by_basename, "scripts").returncode == 0

    by_aggregate = _plan(
        tmp_path, "| `MemoryType` — flag | 2 | — | — | 2 files under `scripts/` |"
    )
    assert _run(by_aggregate, "scripts").returncode == 0
