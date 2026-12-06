"""tests/agent/test_tool_models.py

Characterization tests for agent/tool_models.py DTOs.

GuardDecision.blocks was previously untested (GuardDecision itself has no
production callers) — added to lock behavior before simplifying its body.

The shape assertions that named the local `ToolExecEvent` copy are moved to the
contract shape (Plan `auditsql003` row 7, companion test scope): `write_outcome` is
event data, not result text, and that meaning is unchanged by the rename.
"""

from __future__ import annotations

from typing import Literal

from agent.tool_enums import GuardDecisionType
from agent.tool_models import GuardDecision
from audit_store.events import AuditEvent
from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome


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


class TestGuardDecisionBlocks:
    def test_pass_does_not_block(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.PASS)
        assert decision.blocks is False

    def test_non_pass_blocks(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.CYCLE)
        assert decision.blocks is True
