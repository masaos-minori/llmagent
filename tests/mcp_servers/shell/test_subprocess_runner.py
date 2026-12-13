"""tests/mcp_servers/shell/test_subprocess_runner.py — Characterization pins for the policy-aware
kill path and contract cases for the typed process record the runner builds.

See `TestKillPolicy` in `tests/mcp_servers/shell/test_shell_mcp_service.py` for the
through-service, happy-path coverage.

Requirement source for the contract cases:
`issues/done/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`.

The contract cases at the end of this module assert the declared argument vector: the vector
`build_argv()` builds comes from the declared contract, read through `build_child_args`, so a dropped
isolation argument fails its own case instead of passing.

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
import resource
import signal
import tempfile
from contextlib import AbstractContextManager
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest
from mcp_servers.shell import shell_sandbox_contract as contract
from mcp_servers.shell import shell_service_static_helpers
from mcp_servers.shell.shell_models import ShellKillStep, ShellProcessResult
from mcp_servers.shell.subprocess_runner import RESOURCE_LIMIT_SIGNALS, SubprocessRunner

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_runner() -> SubprocessRunner:
    return SubprocessRunner(
        sandbox_backend="none",
        max_memory_mb=256,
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


# The runner applies the production process limit (64) to the child, and the limit counts
# every task of the user the child runs as. These tests run it as the test user, so a host
# where that user already runs many tasks makes the child fail to fork. The calls that start
# a real child lift the limit to a value that holds on any host, never above the host's own
# hard limit, which the child may not exceed.
_LIFTED_TASK_LIMIT = 4096


def _lifted_task_limit() -> AbstractContextManager[object]:
    hard = resource.getrlimit(resource.RLIMIT_NPROC)[1]
    value = (
        _LIFTED_TASK_LIMIT
        if hard == resource.RLIM_INFINITY
        else min(_LIFTED_TASK_LIMIT, hard)
    )
    return patch.object(shell_service_static_helpers, "_MAX_SUBPROCESS_COUNT", value)


async def _run(
    argv: list[str],
    *,
    timeout_sec: int,
    kill_policy: str,
    kill_grace_sec: float,
    max_output_bytes: int,
) -> ShellProcessResult:
    """Run one call through the runner with the environment the child needs to find a binary."""
    with _lifted_task_limit():
        return await _make_runner().run_subprocess(
            argv,
            None,
            {"PATH": os.environ["PATH"]},
            timeout_sec,
            kill_policy,
            kill_grace_sec,
            max_output_bytes,
        )


# ── kill path: the configured policy selects the signal, and a grace period escalates ──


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
        # is the mapping's decision, so this asserts the observed signal only. The shell
        # replaces itself with `dd` (`exec`), so the signal kills the runner's own child on
        # every shell; a shell that forks `dd` would report the death as exit status 128 + 25.
        # The process limit is lifted too: `exec` avoids the fork, but a `dd` built on a
        # runtime that starts a thread (the one on the CI runner) is refused that thread by
        # the 64-task limit and aborts with SIGABRT before it writes anything.
        with tempfile.TemporaryDirectory() as workdir:
            with (
                patch.object(shell_service_static_helpers, "_MAX_WRITTEN_FILE_MB", 1),
                _lifted_task_limit(),
            ):
                record = await _make_runner().run_subprocess(
                    ["sh", "-c", "exec dd if=/dev/zero of=f.bin bs=1024 count=2000"],
                    workdir,
                    {"PATH": os.environ["PATH"]},
                    30,
                    "sigkill_only",
                    1.0,
                    1024,
                )
            # The record is the message so a failure shows the return code, the signal, and the
            # stderr of the call, which the comparison of the two strings alone does not.
            assert record.termination_kind == "resource_limit_kill", record
            assert record.signal_number == signal.SIGXFSZ, record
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
        with _lifted_task_limit():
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


# ── build_argv (the contract argument vector) ──────────────────────────────────

# The child the cases pass through the runner, so the assertion compares only the argument block
# the contract declares and never the command itself.
AUTHORIZED_CHILD = ["ls", "-la"]
AUTHORIZED_CWD = "authorized-cwd"


def _contract_runner() -> SubprocessRunner:
    """A runner on the backend the contract names, so `build_argv` returns the contract's set."""
    return SubprocessRunner(
        sandbox_backend=contract.SANDBOX_BINARY,
        max_memory_mb=256,
        exec_uid=None,
        exec_gid=None,
    )


def _argument_block(vector: list[str]) -> set[str]:
    """The arguments between the binary and the separator, read through the contract's separator."""
    return set(vector[1 : vector.index(contract.ARG_SEPARATOR)])


class TestContractArgumentVector:
    """The vector the runner builds is the set the contract declares, in full."""

    def test_argument_block_equals_the_declared_set(self) -> None:
        """The full set, so a dropped or substituted argument fails here.

        The assertion reads the contract through `build_child_args` and the separator it declares, so
        it restates no argument list; the comparison is the set, not an order, because order is not
        part of the contract requirement. No argument can be added here either, so a case cannot be
        made to pass by choosing a mechanism the contract does not declare (`UNK-06`).
        """
        vector = _contract_runner().build_argv(AUTHORIZED_CHILD, AUTHORIZED_CWD)

        assert vector[0] == contract.SANDBOX_BINARY
        assert _argument_block(vector) == set(contract.CONTRACT_ARGS) | set(
            contract.CWD_ARGS
        )

    @pytest.mark.parametrize("argument", sorted(contract.CONTRACT_ARGS))
    def test_each_declared_argument_is_present_in_the_vector(
        self, argument: str
    ) -> None:
        """One case per declared argument, so a drop is a named finding."""
        vector = _contract_runner().build_argv(AUTHORIZED_CHILD, AUTHORIZED_CWD)

        assert argument in vector

    def test_the_child_command_survives_the_argument_block(self) -> None:
        """The working-directory rule cannot swallow the command it runs.

        The command is what the isolation applies to, so the vector carries it after the separator as
        the caller named it; an argument that consumed the command would fail here rather than pass.
        """
        vector = _contract_runner().build_argv(AUTHORIZED_CHILD, AUTHORIZED_CWD)
        separator = vector.index(contract.ARG_SEPARATOR)

        assert vector[separator + 1 :] == AUTHORIZED_CHILD
        assert AUTHORIZED_CHILD[0] not in _argument_block(vector)

    def test_no_argument_hides_or_locks_the_authorized_working_directory(self) -> None:
        """The contract states the directory as writable, so the vector keeps it.

        The case asserts only what the contract states, because the enforcement mechanism for the
        working-directory rule is unconfirmed (`UNK-06`, which depends on `UNK-04`); it does not
        assert a mechanism the host cannot run.
        """
        vector = _contract_runner().build_argv(AUTHORIZED_CHILD, AUTHORIZED_CWD)

        for argument in _argument_block(vector):
            assert not argument.startswith("--read-only")
        assert "authorized_cwd_writable" in contract.REQUIRED_ISOLATION_ELEMENTS
