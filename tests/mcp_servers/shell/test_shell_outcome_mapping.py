"""tests/mcp_servers/shell/test_shell_outcome_mapping.py
Contract tests for the single process-result mapping table: one case per terminal result the
runner records, the conservative rule as a positive and a negative case, the audit-outcome rule
read from `scripts/shared/error_codes.py`, the resource-limit attribution, and the leak check
that proves nothing remains after one timeout call.

Requirement source: REQ-002, REQ-003, REQ-006, REQ-011, REQ-015, from
plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md.
"""

from __future__ import annotations

import asyncio
import os
import resource
import signal
from collections.abc import Sequence
from contextlib import AbstractContextManager
from unittest.mock import patch

import pytest
from mcp_servers.shell import shell_outcome_mapping as mapping
from mcp_servers.shell import shell_service_static_helpers, subprocess_runner
from mcp_servers.shell.shell_error_codes import AUDIT_UNAVAILABLE
from mcp_servers.shell.shell_models import (
    ShellKillStep,
    ShellProcessResult,
    ShellTerminationKind,
)
from shared import error_codes, write_outcome

pytestmark = pytest.mark.contract


def _record(
    *,
    termination_kind: ShellTerminationKind,
    spawned: bool = True,
    code: str | None = None,
    returncode: int | None = 0,
    signal_number: int | None = None,
    kill_steps: Sequence[ShellKillStep] = (),
) -> ShellProcessResult:
    """Build the typed process record the mapping reads, with evidence only."""
    return ShellProcessResult(
        termination_kind=termination_kind,
        returncode=returncode,
        signal_number=signal_number,
        kill_steps=tuple(kill_steps),
        stdout=b"",
        stderr=b"",
        truncated=False,
        spawned=spawned,
        code=code,
    )


def _make_runner() -> subprocess_runner.SubprocessRunner:
    return subprocess_runner.SubprocessRunner(
        sandbox_backend="none",
        max_memory_mb=256,
        exec_uid=None,
        exec_gid=None,
    )


# The runner applies the production process limit (64) to the child, and the limit counts
# every task of the user the child runs as. This test runs it as the test user, so a host
# where that user already runs many tasks makes the child fail to fork. The call that starts
# a real child lifts the limit to a value that holds on any host, never above the host's own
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


def _open_fd_count() -> int:
    return len(os.listdir(f"/proc/{os.getpid()}/fd"))


class TestMappingTable:
    """One case per terminal result the table names (REQ-006, AC-1, AC-8)."""

    @pytest.mark.parametrize(
        ("termination_kind", "expected_outcome", "expected_code"),
        [
            ("confirmed_exit", write_outcome.APPLIED, mapping.NO_FAILURE_CODE),
            ("nonzero_exit", write_outcome.PARTIALLY_APPLIED, "nonzero_exit"),
            ("signal_exit", write_outcome.PARTIALLY_APPLIED, "unexpected_error"),
            ("timeout", write_outcome.PARTIALLY_APPLIED, "timeout"),
            (
                "resource_limit_kill",
                write_outcome.PARTIALLY_APPLIED,
                "resource_limit_exceeded",
            ),
            ("spawn_failed", write_outcome.CONFIRMED_NOT_APPLIED, "spawn_failed"),
            (
                "unconfirmed_exit",
                write_outcome.TERMINATION_UNCONFIRMED,
                "termination_unconfirmed",
            ),
        ],
    )
    def test_a_terminal_result_returns_the_table_row(
        self,
        termination_kind: ShellTerminationKind,
        expected_outcome: str,
        expected_code: str,
    ) -> None:
        assert mapping.TERMINATION_RESULT[termination_kind] == (
            expected_outcome,
            expected_code,
        )
        mapped = mapping.map_process_result(_record(termination_kind=termination_kind))
        assert mapped.write_outcome == expected_outcome
        assert mapped.code == expected_code
        assert mapped.audit_outcome == error_codes.derive_audit_outcome(
            expected_code, failed=termination_kind in mapping.FAILED_TERMINATION_KINDS
        )

    def test_the_caller_recorded_code_is_read_before_the_table(self) -> None:
        # A failure decided after the process ended is not in the evidence table, so the code the
        # caller recorded at the decision point is what the mapping reports.
        mapped = mapping.map_process_result(
            _record(termination_kind="confirmed_exit", code="audit_persist_failed")
        )
        assert mapped.code == "audit_persist_failed"
        assert mapped.write_outcome == mapping.CODE_OUTCOME["audit_persist_failed"]
        assert mapped.write_outcome == write_outcome.APPLIED_AUDIT_FAILED
        assert mapped.audit_outcome == error_codes.AUDIT_OUTCOME_ERROR

    def test_the_refusal_code_resolves_through_the_table(self) -> None:
        # REQ-006, AC-8: the call boundary records the refusal after the process ended, so the
        # table entry decides the outcome for it. The `confirmed_exit` kind row would report
        # `applied`, so this case is the entry winning over the fallback.
        mapped = mapping.map_process_result(
            _record(termination_kind="confirmed_exit", code=AUDIT_UNAVAILABLE)
        )
        assert mapped.code == AUDIT_UNAVAILABLE
        assert mapped.write_outcome == mapping.CODE_OUTCOME[AUDIT_UNAVAILABLE]
        assert mapped.write_outcome == write_outcome.APPLIED_AUDIT_FAILED

    def test_the_code_a_caller_records_outside_the_table_falls_back_to_the_kind(
        self,
    ) -> None:
        mapped = mapping.map_process_result(
            _record(termination_kind="timeout", code="timeout")
        )
        assert mapped.code == "timeout"
        assert mapped.write_outcome == write_outcome.PARTIALLY_APPLIED


class TestConservativeRule:
    """A run that spawned is never proof that nothing applied (REQ-006, AC-3)."""

    def test_a_completed_nonzero_exit_after_spawn_is_partially_applied(self) -> None:
        mapped = mapping.map_process_result(
            _record(termination_kind="nonzero_exit", returncode=1)
        )
        assert mapped.write_outcome == write_outcome.PARTIALLY_APPLIED
        assert mapped.write_outcome != write_outcome.CONFIRMED_NOT_APPLIED

    def test_confirmed_not_applied_is_decided_only_for_a_failure_proven_before_spawn(
        self,
    ) -> None:
        mapped = mapping.map_process_result(
            _record(termination_kind="spawn_failed", spawned=False, returncode=None)
        )
        assert mapped.write_outcome == write_outcome.CONFIRMED_NOT_APPLIED
        assert mapped.side_effect_applied is False

    def test_side_effect_applied_is_spawn_evidence_not_the_fact_that_the_call_returned(
        self,
    ) -> None:
        applied = mapping.map_process_result(_record(termination_kind="confirmed_exit"))
        assert applied.side_effect_applied is True
        partial = mapping.map_process_result(_record(termination_kind="timeout"))
        assert partial.side_effect_applied is True
        # An unconfirmed termination is not evidence the write landed.
        unconfirmed = mapping.map_process_result(
            _record(termination_kind="unconfirmed_exit")
        )
        assert unconfirmed.write_outcome == write_outcome.TERMINATION_UNCONFIRMED
        assert unconfirmed.side_effect_applied is False
        # An outcome that is not in the evidence set reports false even when the process spawned.
        audit_failed = mapping.map_process_result(
            _record(termination_kind="confirmed_exit", code="audit_persist_failed")
        )
        assert audit_failed.side_effect_applied is True
        assert (
            write_outcome.TERMINATION_UNCONFIRMED
            not in mapping.APPLIED_EVIDENCE_OUTCOMES
        )
        assert (
            write_outcome.CONFIRMED_NOT_APPLIED not in mapping.APPLIED_EVIDENCE_OUTCOMES
        )
        assert audit_failed.side_effect_applied == (
            audit_failed.write_outcome in mapping.APPLIED_EVIDENCE_OUTCOMES
        )


class TestAuditOutcomeDerivation:
    """The rule is read from the shared module, from the code alone (REQ-011, AC-3)."""

    def test_a_pre_spawn_refusal_code_derives_rejected(self) -> None:
        assert (
            error_codes.derive_audit_outcome("cwd_not_allowed")
            == error_codes.AUDIT_OUTCOME_REJECTED
        )
        mapped = mapping.map_process_result(_record(termination_kind="confirmed_exit"))
        assert mapped.audit_outcome == error_codes.AUDIT_OUTCOME_OK

    def test_a_post_spawn_failure_code_derives_error(self) -> None:
        for code in sorted(error_codes.POST_SPAWN_FAILURE_CODES):
            assert (
                error_codes.derive_audit_outcome(code)
                == error_codes.AUDIT_OUTCOME_ERROR
            ), code

    def test_a_completed_call_derives_ok(self) -> None:
        mapped = mapping.map_process_result(_record(termination_kind="confirmed_exit"))
        assert mapped.audit_outcome == error_codes.AUDIT_OUTCOME_OK
        assert mapped.code == mapping.NO_FAILURE_CODE

    def test_the_rule_reads_the_code_not_the_wire_flag(self) -> None:
        # `scripts/agent/tool_audit.py` derives the outcome from `is_error`; the rule this row owns
        # derives it from the code, so a refusal whose call reported no error still reads rejected.
        assert error_codes.derive_audit_outcome("command_not_allowed") == (
            error_codes.AUDIT_OUTCOME_REJECTED
        )
        assert error_codes.derive_audit_outcome("unexpected_error", failed=True) == (
            error_codes.AUDIT_OUTCOME_ERROR
        )
        assert error_codes.derive_audit_outcome("") == error_codes.AUDIT_OUTCOME_OK


class TestResourceLimitAttribution:
    """Attribution stays in the mapping: only the two limit signals name the code (UNK-01)."""

    def test_the_attributable_signals_map_to_the_resource_limit_code(self) -> None:
        for sig in (signal.SIGXCPU, signal.SIGXFSZ):
            assert sig in subprocess_runner.RESOURCE_LIMIT_SIGNALS
            mapped = mapping.map_process_result(
                _record(
                    termination_kind="resource_limit_kill",
                    signal_number=sig,
                    returncode=None,
                )
            )
            assert mapped.code == "resource_limit_exceeded"
            assert mapped.write_outcome == write_outcome.PARTIALLY_APPLIED

    def test_an_unattributable_death_reports_signal_exit_with_the_unclassified_code(
        self,
    ) -> None:
        # `RLIMIT_AS` delivers no dedicated signal, so the runner records the observed signal and
        # the mapping decides, which is why no new code name exists (REQ-009's set is unchanged).
        mapped = mapping.map_process_result(
            _record(
                termination_kind="signal_exit",
                signal_number=signal.SIGUSR1,
                returncode=None,
            )
        )
        assert mapped.code == "unexpected_error"
        assert mapped.write_outcome == write_outcome.PARTIALLY_APPLIED
        assert mapped.audit_outcome == error_codes.AUDIT_OUTCOME_ERROR


class TestLeakCheck:
    """One timeout call leaves no process, pipe, or task behind (REQ-003, AC-7)."""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_no_process_pipe_or_task_remains_after_one_call(self) -> None:
        runner = _make_runner()
        fd_count_before = _open_fd_count()
        # The child prints its own pid before the deadline, so the partial output the record
        # carries identifies the process the call must have released.
        with _lifted_task_limit():
            record = await runner.run_subprocess(
                ["sh", "-c", "echo $$; sleep 30"],
                cwd=None,
                env={},
                timeout_sec=1,
                kill_policy="sigkill_only",
                kill_grace_sec=0.1,
                max_output_bytes=1024,
            )
        assert record.spawned is True
        assert record.termination_kind == "timeout"
        pid = int(record.stdout.decode().strip())
        # Yield once so the loop finishes closing the pipe transports.
        await asyncio.sleep(0.1)

        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            pass
        else:
            pytest.fail(f"child process {pid} still exists")

        assert _open_fd_count() == fd_count_before
        pending = [
            task for task in asyncio.all_tasks() if task is not asyncio.current_task()
        ]
        assert not pending
