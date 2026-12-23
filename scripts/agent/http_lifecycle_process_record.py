"""scripts/agent/http_lifecycle_process_record.py — single ownership record for one HTTP MCP subprocess.

ManagedProcessRecord: the single ownership record for one HTTP MCP subprocess.

One record owns the process handle, pid, pgid, lifecycle
state, last termination outcome, and the startup-failure retention flag. It
replaces the three parallel tracking dicts in http_lifecycle.py (REQ-001) and
is released from the registry only when its exit is confirmed (REQ-002).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from agent.http_lifecycle_errors import TerminationOutcome
from agent.lifecycle import LifecycleState


@dataclass
class ManagedProcessRecord:
    """Per-server process record; outcome and state update in place.

    The record is mutable on purpose: ``state`` and ``last_outcome`` are
    rewritten during termination. The stderr log handle is held by the manager's
    ``_stderr_files``, and ``StderrLogManager`` owns the log path.
    """

    process: subprocess.Popen[bytes]
    pid: int
    pgid: int | None
    state: LifecycleState
    last_outcome: TerminationOutcome | None = None
    failed_start: bool = False

    def settle(self, outcome: TerminationOutcome) -> bool:
        """Apply a termination outcome to the record; return True when releasable.

        A confirmed outcome moves the state to STOPPED and the caller releases
        the record from the registry. An unconfirmed outcome moves it to
        EXIT_UNCONFIRMED (or SIGNAL_NOT_DELIVERED) and the caller must retain
        it so status surfaces still name the process (REQ-002, REQ-003).
        """
        self.last_outcome = outcome
        if outcome.confirmed:
            self.state = LifecycleState.STOPPED
            return True
        self.state = (
            LifecycleState.SIGNAL_NOT_DELIVERED
            if outcome is TerminationOutcome.SIGNAL_NOT_DELIVERED
            else LifecycleState.EXIT_UNCONFIRMED
        )
        return False

    def manual_stop_command(self) -> str:
        """Return the command that stops this process by hand: the group form when the pgid is known."""
        if self.pgid is not None:
            return f"kill -TERM -{self.pgid}"
        return f"kill -TERM {self.pid}"
