#!/usr/bin/env python3
"""scripts/mcp_servers/shell/subprocess_runner.py

Subprocess execution logic for shell-mcp.

Dependency direction: mcp_servers.shell.subprocess_runner → shell_models, shell_service_static_helpers,
shell_sandbox_contract
Import from here:  from mcp_servers.shell.subprocess_runner import SubprocessRunner
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal
from collections.abc import Callable, Sequence

from .shell_models import ShellKillStep, ShellProcessResult, ShellTerminationKind
from .shell_sandbox_contract import build_child_args
from .shell_service_static_helpers import make_preexec

# The signals the resource limits deliver, so a death by one of them is attributable to the limit
# (UNK-01, resolved by the owner on 2026-12-08). Any other signal is recorded as observed and
# attributed by the mapping, which is where the code decision lives.
RESOURCE_LIMIT_SIGNALS: frozenset[int] = frozenset({signal.SIGXCPU, signal.SIGXFSZ})

# The bytes one read receives from a pipe, so partial output accumulates in fixed-size pieces.
_READ_CHUNK_SIZE: int = 4096


class SubprocessRunner:
    """Handles subprocess creation, timeout killing, and output truncation."""

    def __init__(
        self,
        sandbox_backend: str,
        max_memory_mb: int,
        timeout_sec: int,
        exec_uid: int | None,
        exec_gid: int | None,
        groups: Sequence[int] = (),
        contract: Callable[[str, Sequence[str]], list[str]] = build_child_args,
    ) -> None:
        """Initialize the subprocess runner with sandbox configuration and resource limits.

        `groups` is the supplementary group set the plan resolved, applied before GID and UID by
        `make_preexec` (REQ-008). An empty sequence means no groups are applied. The contract is
        the argument builder the service passes, so this module performs no contract lookup and
        reads no configuration; the default is the contract module itself (plan row 4).
        """
        self._sandbox_backend = sandbox_backend
        self._max_memory_mb = max_memory_mb
        self._exec_uid = exec_uid
        self._exec_gid = exec_gid
        self._groups = tuple(groups)
        self._contract = contract

    def build_argv(self, argv: list[str], cwd: str = "") -> list[str]:
        """Prepend the contract's argument set for the authorized working directory.

        The set comes from the contract passed at construction, so this module adds or drops no
        isolation element (AC-1). An empty `cwd` means no working directory is in scope: the
        working-directory argument group stays empty and the contract arguments still apply,
        which is the executed vector while the isolation mechanism is unconfirmed (`UNK-06`).
        The vector is returned unchanged when the service did not select the sandbox.
        """
        if self._sandbox_backend != "firejail":
            return argv
        return self._contract(cwd, argv)

    async def run_subprocess(
        self,
        argv: list[str],
        cwd: str | None,
        env: dict[str, str],
        timeout_sec: int,
        kill_policy: str,
        kill_grace_sec: float,
        max_output_bytes: int,
    ) -> ShellProcessResult:
        """Launch the process and record how it ended as the typed process record (REQ-001).

        `max_output_bytes` is the configured cap the record is bounded by, which is what keeps a
        long-running command from growing the record past the limit (REQ-002). The record carries
        evidence only: the termination kind, the exit evidence, the kill steps performed, the bounded
        partial output, and the flag that says whether the bound was applied, which the caller cannot
        recompute from a bounded pair. The outcome and the code are decided by the mapping, not here.
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
                env=env,
                start_new_session=True,
                preexec_fn=make_preexec(
                    self._max_memory_mb,
                    timeout_sec,
                    self._exec_uid,
                    self._exec_gid,
                    self._groups,
                ),
            )
        except (OSError, ValueError):
            # Nothing was spawned, so there is no process group to account for and no exit
            # evidence to record. The spawn flag is what the mapping reads (REQ-008).
            return ShellProcessResult(
                termination_kind="spawn_failed",
                returncode=None,
                signal_number=None,
                kill_steps=(),
                stdout=b"",
                stderr=b"",
                truncated=False,
                spawned=False,
                code=None,
            )

        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout_sec
        # The buffers are the accumulator the record reads, so the bytes the pipes delivered
        # survive a cancelled read task instead of being lost with it (REQ-002).
        buffers: list[bytearray] = [bytearray(), bytearray()]
        read_task = asyncio.create_task(self._read_pipes(proc, deadline, buffers))
        try:
            await asyncio.wait_for(read_task, timeout=timeout_sec)
        except TimeoutError:
            return await self._record_timeout(
                proc, read_task, buffers, kill_policy, kill_grace_sec, max_output_bytes
            )

        # The pipes reached EOF, so the exit is an observation the record can carry.
        return self._record_from_buffers(
            proc, buffers, await proc.wait(), max_output_bytes
        )

    async def _record_timeout(
        self,
        proc: asyncio.subprocess.Process,
        read_task: asyncio.Task[None],
        buffers: list[bytearray],
        kill_policy: str,
        grace: float,
        max_output_bytes: int,
    ) -> ShellProcessResult:
        """Record a run the deadline ended: release the reader, kill, then reap (REQ-003).

        The read task is cancelled, the readers are marked at EOF so no reader holds a pipe open,
        and the process group is accounted for by the kill steps and the final wait, which is what
        closes the pipe transports.
        """
        read_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await read_task
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                stream.feed_eof()

        steps: list[ShellKillStep] = []
        confirmed = await self._kill_timed_out_process(proc, kill_policy, grace, steps)
        kind: ShellTerminationKind = "timeout" if confirmed else "unconfirmed_exit"
        stdout_b, stderr_b, truncated = self.truncate_output(
            bytes(buffers[0]), bytes(buffers[1]), max_output_bytes
        )
        return ShellProcessResult(
            termination_kind=kind,
            returncode=proc.returncode,
            signal_number=self._signal_of(proc.returncode),
            kill_steps=tuple(steps),
            stdout=stdout_b,
            stderr=stderr_b,
            truncated=truncated,
            spawned=True,
            code=None,
        )

    def _record_from_buffers(
        self,
        proc: asyncio.subprocess.Process,
        buffers: list[bytearray],
        returncode: int,
        max_output_bytes: int,
    ) -> ShellProcessResult:
        """Record a run the pipes closed on their own, with the kind the exit evidence shows."""
        stdout_b, stderr_b, truncated = self.truncate_output(
            bytes(buffers[0]), bytes(buffers[1]), max_output_bytes
        )
        return ShellProcessResult(
            termination_kind=self._termination_kind(returncode),
            returncode=returncode,
            signal_number=self._signal_of(returncode),
            kill_steps=(),
            stdout=stdout_b,
            stderr=stderr_b,
            truncated=truncated,
            spawned=True,
            code=None,
        )

    async def _kill_timed_out_process(
        self,
        proc: asyncio.subprocess.Process,
        kill_policy: str,
        grace: float,
        steps: list[ShellKillStep],
    ) -> bool:
        """Kill the process group with the policy-aware path and record each step performed.

        Returns whether the exit was confirmed by a wait. A final wait that times out is reported
        rather than swallowed, so the caller can record an unconfirmed exit as its own kind
        (REQ-001). OSError is swallowed at each kill site because a process that is already gone
        has nothing left to signal.
        """
        if kill_policy == "sigkill_only":
            steps.append("forced_kill")
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass
        else:
            steps.append("graceful_signal")
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                await asyncio.wait_for(proc.wait(), timeout=grace)
            except TimeoutError:
                steps.append("forced_kill")
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass

        steps.append("final_wait")
        try:
            await asyncio.wait_for(proc.wait(), timeout=5.0)
        except TimeoutError:
            return False
        return True

    @staticmethod
    def _signal_of(returncode: int | None) -> int | None:
        """Return the signal a negative returncode reports, or None when there is no such evidence."""
        if returncode is None or returncode >= 0:
            return None
        return -returncode

    @staticmethod
    def _termination_kind(returncode: int | None) -> ShellTerminationKind:
        """Return the kind the exit evidence shows for a process the pipes closed on.

        `resource_limit_kill` is the attributable case only, so a death from a signal the limits
        did not deliver is recorded as `signal_exit` and attributed by the mapping (UNK-01).
        """
        if returncode is None:
            return "unconfirmed_exit"
        if returncode == 0:
            return "confirmed_exit"
        if returncode < 0:
            if -returncode in RESOURCE_LIMIT_SIGNALS:
                return "resource_limit_kill"
            return "signal_exit"
        return "nonzero_exit"

    async def _read_pipes(
        self,
        proc: asyncio.subprocess.Process,
        deadline: float,
        buffers: list[bytearray],
    ) -> None:
        """Read both pipes until EOF or the deadline, accumulating what each delivered."""
        await asyncio.gather(
            self._read_stream(proc.stdout, deadline, buffers[0]),
            self._read_stream(proc.stderr, deadline, buffers[1]),
        )

    @staticmethod
    async def _read_stream(
        stream: asyncio.StreamReader | None, deadline: float, buffer: bytearray
    ) -> None:
        """Read one pipe into the accumulator until EOF, the deadline, or cancellation."""
        if stream is None:
            return
        loop = asyncio.get_running_loop()
        while True:
            remaining = deadline - loop.time()
            if remaining <= 0:
                return
            try:
                chunk = await asyncio.wait_for(
                    stream.read(_READ_CHUNK_SIZE), timeout=remaining
                )
            except TimeoutError:
                return
            if not chunk:
                return
            buffer.extend(chunk)

    @staticmethod
    def truncate_output(
        stdout_b: bytes, stderr_b: bytes, max_output_bytes: int
    ) -> tuple[bytes, bytes, bool]:
        """Split max_output_bytes evenly between stdout and stderr; return (stdout, stderr, truncated)."""
        if len(stdout_b) + len(stderr_b) <= max_output_bytes:
            return stdout_b, stderr_b, False
        half = max_output_bytes // 2
        return stdout_b[:half], stderr_b[:half], True
