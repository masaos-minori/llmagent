"""
tests/mcp_servers/shell/test_subprocess_runner.py
Characterization pins for the policy-aware kill path and contract cases for the typed process
record the runner builds. See TestKillPolicy in test_shell_mcp_service.py for the
through-service, happy-path coverage.

Requirement source: REQ-001, REQ-002, REQ-003, REQ-013, REQ-015, from
plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md.

These tests lock the following behavior in mcp_servers/shell/subprocess_runner.py:
  - _kill_timed_out_process (private, policy-aware): sigkill_only records the forced kill;
    sigterm_then_sigkill records the graceful signal and escalates to the forced kill when the
    grace-period wait times out; OSError is swallowed at every killpg call site; the final wait
    confirms the reap, and a timeout there is reported as the unconfirmed termination kind.
  - run_subprocess: the record carries the bounded partial output, the spawn flag, and the signal
    the process died from; the two limit signals are attributed to the resource-limit kind, a
    spawn failure records no exit evidence, and the timeout path releases the read task and the
    readers before it records the kill steps.
"""

from __future__ import annotations

import asyncio
import os
import signal
import tempfile
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest
from mcp_servers.shell import shell_service_static_helpers
from mcp_servers.shell.shell_models import ShellKillStep, ShellProcessResult
from mcp_servers.shell.subprocess_runner import RESOURCE_LIMIT_SIGNALS, SubprocessRunner

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_runner() -> SubprocessRunner:
    return SubprocessRunner(
        sandbox_backend="none",
        max_memory_mb=256,
        timeout_sec=30,
        exec_uid=None,
        exec_gid=None,
    )


def _make_stream(chunks: list[bytes]) -> MagicMock:
    """A pipe reader the runner can await: each read delivers one chunk, then EOF."""
    stream = MagicMock()
    stream.read = AsyncMock(side_effect=[*chunks, b""])
    return stream


def _make_proc(pid: int) -> MagicMock:
    proc = MagicMock()
    proc.pid = pid
    proc.returncode = 0
    proc.wait = AsyncMock(return_value=0)
    proc.stdout = _make_stream([])
    proc.stderr = _make_stream([])
    return proc


async def _reader_task(
    runner: SubprocessRunner, proc: MagicMock, buffers: list[bytearray]
) -> asyncio.Task[None]:
    """Start the read task the timeout path releases, so it is pending when the call runs."""
    deadline = asyncio.get_running_loop().time() + 30
    task = asyncio.create_task(runner._read_pipes(proc, deadline, buffers))
    await asyncio.sleep(0)
    return task


async def _hang(_: int) -> bytes:
    """A read that never returns, so the read task is pending when the timeout path runs."""
    await asyncio.sleep(30)
    return b""


async def _run(
    argv: list[str],
    *,
    timeout_sec: int,
    kill_policy: str,
    kill_grace_sec: float,
    max_output_bytes: int,
) -> ShellProcessResult:
    """Run one call through the runner with the environment the child needs to find a binary."""
    return await _make_runner().run_subprocess(
        argv,
        None,
        {"PATH": os.environ["PATH"]},
        timeout_sec,
        kill_policy,
        kill_grace_sec,
        max_output_bytes,
    )


# ── _kill_timed_out_process (private, policy-aware) ────────────────────────────


class TestKillTimedOutProcessPrivate:
    @pytest.mark.asyncio
    async def test_sigkill_only_swallows_oserror(self) -> None:
        runner = _make_runner()
        proc = _make_proc(pid=600)
        steps: list[ShellKillStep] = []
        with patch("os.killpg", side_effect=OSError("gone")):
            assert await runner._kill_timed_out_process(
                proc, "sigkill_only", 2.0, steps
            )
        assert steps == ["forced_kill", "final_wait"]

    @pytest.mark.asyncio
    async def test_sigterm_then_sigkill_swallows_oserror_on_sigterm(self) -> None:
        runner = _make_runner()
        proc = _make_proc(pid=601)
        steps: list[ShellKillStep] = []
        with patch("os.killpg", side_effect=OSError("gone")) as mock_killpg:
            assert await runner._kill_timed_out_process(
                proc, "sigterm_then_sigkill", 2.0, steps
            )
        mock_killpg.assert_called_once_with(601, signal.SIGTERM)
        assert steps == ["graceful_signal", "final_wait"]

    @pytest.mark.asyncio
    async def test_escalates_to_sigkill_when_grace_period_expires(self) -> None:
        runner = _make_runner()
        proc = _make_proc(pid=602)
        proc.wait = AsyncMock(side_effect=[TimeoutError(), 0])
        steps: list[ShellKillStep] = []
        with patch("os.killpg") as mock_killpg:
            assert await runner._kill_timed_out_process(
                proc, "sigterm_then_sigkill", 0.01, steps
            )
        assert mock_killpg.call_args_list == [
            call(602, signal.SIGTERM),
            call(602, signal.SIGKILL),
        ]
        assert steps == ["graceful_signal", "forced_kill", "final_wait"]

    @pytest.mark.asyncio
    async def test_escalation_sigkill_oserror_is_swallowed(self) -> None:
        runner = _make_runner()
        proc = _make_proc(pid=603)
        proc.wait = AsyncMock(side_effect=[TimeoutError(), 0])
        steps: list[ShellKillStep] = []
        with patch("os.killpg", side_effect=[None, OSError("gone")]):
            assert await runner._kill_timed_out_process(
                proc, "sigterm_then_sigkill", 0.01, steps
            )
        assert steps == ["graceful_signal", "forced_kill", "final_wait"]

    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_a_final_wait_timeout_reports_the_reap_as_unconfirmed(self) -> None:
        # The swallowed safety-net pin is replaced by this: a timeout there is the evidence that
        # the process group was not accounted for, so the caller records it as its own kind.
        runner = _make_runner()
        proc = _make_proc(pid=604)
        proc.returncode = None
        proc.wait = AsyncMock(side_effect=TimeoutError())
        steps: list[ShellKillStep] = []
        with patch("os.killpg"):
            assert not await runner._kill_timed_out_process(
                proc, "sigkill_only", 2.0, steps
            )
        assert steps == ["forced_kill", "final_wait"]
        buffers = [bytearray(), bytearray()]
        task = await _reader_task(runner, proc, buffers)
        with patch("os.killpg"):
            record = await runner._record_timeout(
                proc, task, buffers, "sigkill_only", 2.0, 1024
            )
        assert record.termination_kind == "unconfirmed_exit"
        assert record.returncode is None
        assert record.kill_steps == ("forced_kill", "final_wait")


# ── The typed process record ───────────────────────────────────────────────────


class TestBoundedPartialOutput:
    @pytest.mark.contract
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_output_over_the_cap_is_bounded_and_flagged(self) -> None:
        record = await _run(
            ["sh", "-c", "printf 'a%.0s' 1 2 3 4 5 6 7 8 9 10"],
            timeout_sec=30,
            kill_policy="sigkill_only",
            kill_grace_sec=1.0,
            max_output_bytes=6,
        )
        # The pipes reached EOF, so the exit is an observation, and the record holds the first
        # half of the cap with the flag that says the bound was applied.
        assert record.termination_kind == "confirmed_exit"
        assert record.stdout == b"aaa"
        assert record.truncated is True

    @pytest.mark.contract
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_the_bytes_read_before_the_deadline_survive_the_cancelled_read(
        self,
    ) -> None:
        record = await _run(
            ["sh", "-c", "printf 'b%.0s' 1 2 3 4 5 6 7 8 9 10; sleep 30"],
            timeout_sec=1,
            kill_policy="sigkill_only",
            kill_grace_sec=0.1,
            max_output_bytes=6,
        )
        assert record.termination_kind == "timeout"
        assert record.stdout == b"bbb"
        assert record.truncated is True
        assert record.kill_steps == ("forced_kill", "final_wait")
        assert record.spawned is True


class TestSignalExitAndResourceLimitAttribution:
    @pytest.mark.contract
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_a_death_from_an_unattributable_signal_is_recorded_as_signal_exit(
        self,
    ) -> None:
        record = await _run(
            ["sh", "-c", "kill -USR1 $$"],
            timeout_sec=30,
            kill_policy="sigkill_only",
            kill_grace_sec=1.0,
            max_output_bytes=1024,
        )
        assert record.termination_kind == "signal_exit"
        assert record.signal_number == signal.SIGUSR1
        assert record.returncode == -signal.SIGUSR1
        assert record.kill_steps == ()

    @pytest.mark.contract
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_the_limit_signal_the_runner_applies_is_recorded_as_the_limit_kind(
        self,
    ) -> None:
        # `set_resource_limits` applies RLIMIT_FSIZE from the module constant, so the limit is
        # lowered for one call to make the delivered signal observable. Attribution to the code
        # is the mapping's decision (Plan row 19), so this asserts the observed signal only.
        with tempfile.TemporaryDirectory() as workdir:
            with patch.object(shell_service_static_helpers, "_MAX_WRITTEN_FILE_MB", 1):
                record = await _make_runner().run_subprocess(
                    ["sh", "-c", "dd if=/dev/zero of=f.bin bs=1024 count=2000"],
                    workdir,
                    {"PATH": os.environ["PATH"]},
                    30,
                    "sigkill_only",
                    1.0,
                    1024,
                )
            assert record.termination_kind == "resource_limit_kill"
            assert record.signal_number == signal.SIGXFSZ
            assert record.kill_steps == ()
            # The write stopped at the limit, so the runaway write the limit exists to prevent
            # did not happen.
            assert os.path.getsize(os.path.join(workdir, "f.bin")) <= 1024 * 1024

    @pytest.mark.contract
    def test_the_attributable_signals_are_the_two_limit_signals(self) -> None:
        assert RESOURCE_LIMIT_SIGNALS == frozenset({signal.SIGXCPU, signal.SIGXFSZ})
        runner = _make_runner()
        assert runner._termination_kind(-signal.SIGXCPU) == "resource_limit_kill"
        assert runner._termination_kind(-signal.SIGXFSZ) == "resource_limit_kill"
        assert runner._termination_kind(-signal.SIGUSR1) == "signal_exit"
        assert runner._termination_kind(3) == "nonzero_exit"
        assert runner._signal_of(-signal.SIGXFSZ) == signal.SIGXFSZ
        assert runner._signal_of(3) is None
        assert runner._signal_of(None) is None


class TestSpawnFailure:
    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_a_spawn_failure_records_no_exit_evidence(self) -> None:
        record = await _run(
            ["/nonexistent-binary-for-this-test"],
            timeout_sec=30,
            kill_policy="sigkill_only",
            kill_grace_sec=1.0,
            max_output_bytes=1024,
        )
        assert record.termination_kind == "spawn_failed"
        assert record.spawned is False
        assert record.returncode is None
        assert record.signal_number is None
        assert record.kill_steps == ()


class TestResourceCleanup:
    @pytest.mark.contract
    @pytest.mark.asyncio
    async def test_the_read_task_is_released_and_the_readers_marked_at_eof(
        self,
    ) -> None:
        runner = _make_runner()
        proc = _make_proc(pid=700)
        pending = MagicMock()
        pending.read = _hang
        proc.stdout, proc.stderr = pending, MagicMock(read=AsyncMock(return_value=b""))
        buffers = [bytearray(b"partial"), bytearray()]
        task = asyncio.create_task(
            runner._read_pipes(proc, asyncio.get_running_loop().time() + 30, buffers)
        )
        await asyncio.sleep(0)
        assert not task.done()
        with patch("os.killpg"):
            record = await runner._record_timeout(
                proc, task, buffers, "sigkill_only", 2.0, 1024
            )
        assert task.cancelled()
        pending.feed_eof.assert_called_once()
        assert record.stdout == b"partial"
        assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]

    @pytest.mark.contract
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_no_process_task_or_reader_survives_the_timeout_call(self) -> None:
        runner = _make_runner()
        record = await runner.run_subprocess(
            ["sh", "-c", "echo $$; sleep 30"],
            None,
            {"PATH": os.environ["PATH"]},
            1,
            "sigkill_only",
            0.1,
            1024,
        )
        pid = int(record.stdout.decode().strip())
        await asyncio.sleep(0.1)
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            pytest.fail(f"child process {pid} still exists")
        assert record.kill_steps == ("forced_kill", "final_wait")
        assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
