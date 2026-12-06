"""tests/tools/test_fix_rebase_conflicts.py
Tests for tools/fix_rebase_conflicts.py: resolving a conflict hunk from a decision map.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = (
    Path(__file__).resolve().parent.parent.parent / "tools" / "fix_rebase_conflicts.py"
)


def _conflicted(tmp_path: Path, hunk: str) -> Path:
    path = tmp_path / "file.py"
    path.write_text(f"head line\n{hunk}tail line\n", encoding="utf-8")
    return path


def _hunk(head: str, ours: str) -> str:
    return f"<<<<<<< HEAD\n{head}\n=======\n{ours}\n>>>>>>> commit\n"


def _decisions(path: Path, chosen: list[str], drop: str | None = None) -> Path:
    entry = {"path": str(path), "decisions": chosen}
    if drop:
        entry["drop"] = drop
    file = path.parent / "decisions.json"
    file.write_text(json.dumps([entry]), encoding="utf-8")
    return file


def _run(decisions: Path, dry_run: bool = False) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(TOOL), "--decisions", str(decisions)]
    if dry_run:
        cmd.append("--dry-run")
    return subprocess.run(cmd, capture_output=True, text=True)


class TestSideSelection:
    def test_head_side_wins(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        assert _run(_decisions(file, ["head"])).returncode == 0
        assert file.read_text(encoding="utf-8") == "head line\na\ntail line\n"

    def test_ours_side_wins(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        assert _run(_decisions(file, ["ours"])).returncode == 0
        assert file.read_text(encoding="utf-8") == "head line\nb\ntail line\n"

    def test_both_sides_are_kept_in_order(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        assert _run(_decisions(file, ["both"])).returncode == 0
        assert file.read_text(encoding="utf-8") == "head line\na\nb\ntail line\n"

    def test_chosen_side_lines_matching_drop_are_removed(self, tmp_path: Path) -> None:
        """A hunk mixing two independent changes keeps only the one the map decides."""
        file = _conflicted(tmp_path, _hunk("x = audit_client", "y = memory"))
        assert _run(_decisions(file, ["ours"], drop="memory")).returncode == 0
        assert file.read_text(encoding="utf-8") == "head line\ntail line\n"

    def test_hunk_count_mismatch_refuses_the_file(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        result = _run(_decisions(file, ["head", "ours"]))
        assert result.returncode == 1
        assert "1 hunks, 2 decisions" in result.stderr
        assert "<<<<<<< HEAD" in file.read_text(encoding="utf-8")

    def test_dry_run_writes_nothing(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        decisions = _decisions(file, ["ours"])
        result = _run(decisions, dry_run=True)
        assert result.returncode == 0
        assert "<<<<<<< HEAD" in file.read_text(encoding="utf-8")
        assert "-<<<<<<< HEAD" in result.stdout

    def test_unknown_side_is_refused(self, tmp_path: Path) -> None:
        file = _conflicted(tmp_path, _hunk("a", "b"))
        result = _run(_decisions(file, ["theirs"]))
        assert result.returncode == 1
        assert "must be one of" in result.stderr


class TestInputContract:
    def test_decisions_file_must_be_a_json_array(self, tmp_path: Path) -> None:
        decisions = tmp_path / "decisions.json"
        decisions.write_text("{}", encoding="utf-8")
        result = _run(decisions)
        assert result.returncode == 2
        assert "expected a JSON array" in result.stderr
