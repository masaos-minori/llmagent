"""Tests for the per-session advisory lock (scripts/shared/session_lock.py)."""

from __future__ import annotations

import subprocess  # nosec B404 — starts this interpreter with a fixed script
import sys
from pathlib import Path

import pytest
from shared.session_lock import acquire

pytestmark = pytest.mark.characterization

_SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
_HOLD = (
    "import sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "from shared.session_lock import acquire\n"
    "lock = acquire(sys.argv[2], 1)\n"
    "print('held', flush=True)\n"
    "sys.stdin.read()\n"
)


def test_second_holder_is_refused_until_the_first_closes(tmp_path: Path) -> None:
    db = str(tmp_path / "session.sqlite")
    first = acquire(db, 1)
    assert first is not None
    assert acquire(db, 1) is None
    assert acquire(db, 2) is not None

    first.close()
    first.close()

    assert acquire(db, 1) is not None


def test_lock_of_a_killed_process_is_released(tmp_path: Path) -> None:
    db = str(tmp_path / "session.sqlite")
    child = subprocess.Popen(  # nosec B603 — fixed argument list, no shell
        [sys.executable, "-c", _HOLD, str(_SCRIPTS), db],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert child.stdout is not None
        assert child.stdout.readline().strip() == "held"
        assert acquire(db, 1) is None
    finally:
        child.kill()
        child.wait(timeout=10)

    assert acquire(db, 1) is not None


def test_no_database_path_needs_no_lock() -> None:
    assert acquire("", 1) is not None
    assert acquire("", 1) is not None
