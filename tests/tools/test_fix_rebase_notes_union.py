"""tests/tools/test_fix_rebase_notes_union.py
Tests for tools/fix_rebase_notes_union.py: row-union resolution of workitem
Execution Status conflicts, its two refusal rules, and its exit codes
(toolcov001 REQ-002; issues/20261225-072351_toolcov001_four-untested-tools-lack.md).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TOOL = (
    Path(__file__).resolve().parent.parent.parent
    / "tools"
    / "fix_rebase_notes_union.py"
)


def _row(status: str, started: str, completed: str, notes: str, step: int = 1) -> str:
    return f"| {step} | step | {status} | {started} | {completed} | {notes} |"


def _conflict(tmp_path: Path, remote: str, incoming: str) -> Path:
    path = tmp_path / "plan.md"
    path.write_text(
        f"head\n<<<<<<< HEAD\n{remote}\n=======\n{incoming}\n>>>>>>> commit\ntail\n",
        encoding="utf-8",
    )
    return path


def _run(*files: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), *map(str, files)],
        capture_output=True,
        text=True,
    )


class TestRowUnion:
    def test_single_row_keeps_status_larger_stamp_and_joins_notes_remote_first(
        self, tmp_path: Path
    ) -> None:
        path = _conflict(
            tmp_path,
            _row("Completed", "2026-12-24", "2026-12-25", "remote note"),
            _row("Completed", "2026-12-23", "2026-12-26", "incoming note"),
        )
        result = _run(path)
        assert result.returncode == 0
        assert f"resolved {path}" in result.stdout
        text = path.read_text(encoding="utf-8")
        assert "<<<<<<<" not in text
        assert (
            "| 1 | step | Completed | 2026-12-24 | 2026-12-26 | remote note | incoming note |"
            in text
        )

    def test_empty_stamp_yields_to_the_non_empty_one(self, tmp_path: Path) -> None:
        path = _conflict(
            tmp_path,
            _row("In Progress", "—", "—", "a"),
            _row("In Progress", "2026-12-25", "—", ""),
        )
        assert _run(path).returncode == 0
        assert "| In Progress | 2026-12-25 | — | a |" in path.read_text(
            encoding="utf-8"
        )


class TestRefusals:
    def test_status_mismatch_is_refused_and_file_unchanged(
        self, tmp_path: Path
    ) -> None:
        path = _conflict(
            tmp_path,
            _row("Completed", "—", "—", "a"),
            _row("Pending", "—", "—", "b"),
        )
        before = path.read_text(encoding="utf-8")
        result = _run(path)
        assert result.returncode == 1
        assert f"refused {path}: status differs" in result.stdout
        assert path.read_text(encoding="utf-8") == before

    def test_step_mismatch_is_refused_and_file_unchanged(self, tmp_path: Path) -> None:
        path = _conflict(
            tmp_path,
            _row("Completed", "—", "—", "a", step=1),
            _row("Completed", "—", "—", "b", step=2),
        )
        before = path.read_text(encoding="utf-8")
        result = _run(path)
        assert result.returncode == 1
        assert f"refused {path}: step differs (1 vs 2)" in result.stdout
        assert path.read_text(encoding="utf-8") == before

    def test_multi_line_block_is_refused(self, tmp_path: Path) -> None:
        path = tmp_path / "plan.md"
        path.write_text(
            "<<<<<<< HEAD\nline a\nline b\n=======\nline c\n>>>>>>> commit\n",
            encoding="utf-8",
        )
        result = _run(path)
        assert result.returncode == 1
        assert (
            f"refused {path}: non-row or non-single-line conflict block"
            in result.stdout
        )


class TestUntouchedAndExitCodes:
    def test_file_without_conflicts_is_left_untouched(self, tmp_path: Path) -> None:
        path = tmp_path / "plan.md"
        path.write_text("no conflict here\n", encoding="utf-8")
        result = _run(path)
        assert result.returncode == 0
        assert path.read_text(encoding="utf-8") == "no conflict here\n"

    def test_no_files_exits_two(self) -> None:
        result = _run()
        assert result.returncode == 2
        assert "no files given" in result.stdout

    def test_one_refused_file_makes_the_run_exit_one(self, tmp_path: Path) -> None:
        good = _conflict(
            tmp_path, _row("Pending", "—", "—", "a"), _row("Pending", "—", "—", "b")
        )
        bad_dir = tmp_path / "bad"
        bad_dir.mkdir()
        bad = _conflict(
            bad_dir, _row("Pending", "—", "—", "a"), _row("Completed", "—", "—", "b")
        )
        assert _run(good, bad).returncode == 1
