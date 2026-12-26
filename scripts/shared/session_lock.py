"""scripts/shared/session_lock.py

Per-session advisory lock — one process at a time works on a session.

A lock is an exclusive ``flock`` on an empty file under ``<session_db_path>.lock.d/``.
The kernel releases it when the holding process ends, so a crash leaves nothing to
clean up. The files are never unlinked, which avoids an unlink race. It works on a
local filesystem only.
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path


class SessionLockedError(RuntimeError):
    """Raised when another process holds the lock of the requested session."""

    def __init__(self, session_id: int) -> None:
        super().__init__(f"Session {session_id} is in use by another process.")
        self.session_id = session_id


class SessionLock:
    """A held session lock; ``close()`` releases it and may be called twice."""

    def __init__(self, fd: int | None) -> None:
        self._fd = fd

    def close(self) -> None:
        if self._fd is None:
            return
        fd, self._fd = self._fd, None
        os.close(fd)

    def __del__(self) -> None:
        # An owner that is dropped without closing must not keep the session locked.
        self.close()


def acquire(db_path: str, session_id: int) -> SessionLock | None:
    """Lock ``session_id`` of the database at ``db_path`` without blocking.

    Returns None when the lock is held elsewhere. With no configured database path
    there is nothing to protect, and an inert handle is returned.
    """
    if not db_path:
        return SessionLock(None)
    directory = Path(f"{db_path}.lock.d")
    directory.mkdir(parents=True, exist_ok=True)
    fd = os.open(directory / f"{session_id}.lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return SessionLock(fd)
