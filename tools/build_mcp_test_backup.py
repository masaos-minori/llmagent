#!/usr/bin/env python3
"""tools/build_mcp_test_backup.py

Rebuild the pre-conversion backup of the MCP test files from HEAD so the conversion loop has a
clean source of truth.

The earlier one-off shell loop made a directory for every file path instead of the file, so the
first pass stored nothing; this tool creates only the parent directory and writes the file. Entries
that differ from HEAD (recorded hand decisions) are skipped so a hand fix is not overwritten.

Usage:
    python tools/build_mcp_test_backup.py [backup_dir] [file_list]

Exit code: 0 when every backup entry matches HEAD, 1 when a hand-decision entry was skipped.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BACKUP = Path("/tmp/opencode/mcp_clean_backup")


def _files(backup_dir: Path) -> list[Path]:
    entries = sorted(backup_dir.rglob("test_*.py"))
    return [path for path in entries if path.is_file()]


def main(argv: list[str]) -> int:
    backup_dir = Path(argv[1]) if len(argv) > 1 else DEFAULT_BACKUP
    backup_dir.mkdir(parents=True, exist_ok=True)

    # A path the earlier loop turned into a directory has to go before the file can be written.
    for path in sorted(backup_dir.rglob("*"), key=lambda p: -len(str(p))):
        if path.is_dir() and path.name.endswith(".py"):
            path.rmdir()

    listing = subprocess.run(
        ["git", "ls-files", "tests/mcp_servers/"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    tracked = [line for line in listing if line.endswith(".py")]

    skipped = 0
    for tracked_path in tracked:
        # The loop resolves a repo-relative test path against this directory, so the backup mirrors
        # the repository path rather than the path under tests/mcp_servers/.
        target = backup_dir / tracked_path
        if target.exists():
            show = subprocess.run(
                ["git", "show", f"HEAD:{tracked_path}"],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            if show != target.read_text():
                skipped += 1
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        show = subprocess.run(
            ["git", "show", f"HEAD:{tracked_path}"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        target.write_text(show)

    stale = [path for path in backup_dir.rglob("test_*.py") if path.is_dir()]
    for path in stale:
        path.rmdir()

    print(f"backup: {len(tracked)} files, {skipped} kept as hand decisions")
    return 1 if skipped else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
