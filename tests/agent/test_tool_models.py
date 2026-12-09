"""tests/agent/test_tool_models.py

Characterization tests for agent/tool_models.py DTOs.

GuardDecision.blocks was previously untested (GuardDecision itself has no
production callers) — added to lock behavior before simplifying its body.

The shape assertions that named the local `ToolExecEvent` copy are moved to the
contract shape (Plan `auditsql003` row 7, companion test scope): `write_outcome` is
event data, not result text, and that meaning is unchanged by the rename.

The code-carrier case (Plan `shellmcp002` rows 13 and 27) is added here because this file
owns the DTO contract tests: `error_type` is a registry code, and the assertion is paired
with `tests/agent/test_tool_audit.py:735-744`.
"""

from __future__ import annotations

from typing import Literal

import pytest
from agent.tool_enums import GuardDecisionType
from agent.tool_models import GuardDecision
from audit_store.events import AuditEvent
from shared.error_codes import derive_audit_outcome
from shared.transport_dto import ToolCallResult
from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome

pytestmark = pytest.mark.characterization


def _event(write_outcome: WriteOutcome | Literal[""] = "") -> AuditEvent:
    """A minimal execution event; the field under test is the only difference."""
    return AuditEvent(
        event_type="tool_exec",
        task_id="task-1",
        tool_name="delete_file",
        outcome="ok",
        request_id="req-1",
        details_json={"operation_type": "delete", "resource_scope": "{}"},
        write_outcome=write_outcome,
    )


class TestWriteOutcomeField:
    """filemcp003 REQ-007 / AC-2: the outcome is event data, not result text."""

    def test_field_defaults_to_no_classified_outcome(self) -> None:
        assert _event().write_outcome == ""

    def test_field_carries_the_outcome(self) -> None:
        assert _event(write_outcome=APPLIED_AUDIT_FAILED).write_outcome == (
            APPLIED_AUDIT_FAILED
        )

    def test_result_text_is_not_used_for_the_outcome(self) -> None:
        # error_code stays independent of the outcome: an audit failure after an
        # applied delete is recorded with the outcome, not as an error event.
        evt = _event(write_outcome=APPLIED_AUDIT_FAILED)
        assert evt.outcome == "ok"
        assert evt.error_code == ""


class TestErrorTypeIsTheCodeCarrier:
    """shellmcp002 REQ-010 / AC-4, AC-5: the carrier is a vocabulary code, not display text."""

    @pytest.mark.contract
    def test_a_reported_code_is_carried_unchanged(self) -> None:
        result = ToolCallResult.from_transport(
            output="refused before the process spawned",
            is_error=True,
            error_type="denied",
        )
        assert result.error_type == "denied"

    @pytest.mark.contract
    def test_no_reported_code_keeps_the_transport_fallback(self) -> None:
        # The fallback class is a vocabulary member, so the field stays conformant
        # when the server reports nothing.
        result = ToolCallResult.from_transport(output="failed", is_error=True)
        assert result.error_type == "tool"

    @pytest.mark.contract
    def test_no_code_on_a_success_path_stays_empty(self) -> None:
        result = ToolCallResult.from_transport(output="ok", is_error=False)
        assert result.error_type == ""

    @pytest.mark.contract
    def test_a_value_outside_the_vocabulary_is_refused_without_echoing_it(self) -> None:
        raw = "raw exception text with a user path"
        with pytest.raises(ValueError) as exc:
            ToolCallResult.from_transport(
                output="failed", is_error=True, error_type=raw
            )
        assert raw not in str(exc.value)

    @pytest.mark.contract
    def test_the_record_outcome_is_derived_from_the_carried_code(self) -> None:
        # Paired with tests/agent/test_tool_audit.py:735-744: the same code drives the
        # record's error_code and its outcome, so the DTO must carry it unchanged.
        result = ToolCallResult.from_transport(
            output="completed with a non-zero exit",
            is_error=False,
            error_type="nonzero_exit",
        )
        assert (
            derive_audit_outcome(result.error_type, failed=result.is_error) == "error"
        )


class TestGuardDecisionBlocks:
    def test_pass_does_not_block(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.PASS)
        assert decision.blocks is False

    def test_non_pass_blocks(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.CYCLE)
        assert decision.blocks is True
