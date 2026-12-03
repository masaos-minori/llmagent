"""tests/agent/test_tool_models.py

Characterization tests for agent/tool_models.py DTOs.

GuardDecision.blocks was previously untested (GuardDecision itself has no
production callers) — added to lock behavior before simplifying its body.

The ToolExecEvent class is covered for the filemcp003 `write_outcome` field
(companion test of the `scripts/agent/shared/models.py` target row).
"""

from __future__ import annotations

from typing import Literal

from agent.shared.models import ToolExecEvent
from agent.tool_enums import GuardDecisionType
from agent.tool_models import GuardDecision
from shared.write_outcome import APPLIED_AUDIT_FAILED, WriteOutcome


def _event(write_outcome: WriteOutcome | Literal[""] = "") -> ToolExecEvent:
    """A minimal ToolExecEvent; the field under test is the only difference."""
    return ToolExecEvent(
        event="tool_exec",
        task_id="task-1",
        tool="delete_file",
        operation_type="delete",
        resource_scope={},
        mcp_request_id="req-1",
        is_error=False,
        args_preview={},
        ts=0.0,
        write_outcome=write_outcome,
    )


class TestToolExecEventWriteOutcome:
    """filemcp003 REQ-007 / AC-2: the outcome is event data, not result text."""

    def test_field_defaults_to_no_classified_outcome(self) -> None:
        assert _event().write_outcome == ""

    def test_field_carries_the_outcome(self) -> None:
        assert _event(write_outcome=APPLIED_AUDIT_FAILED).write_outcome == (
            APPLIED_AUDIT_FAILED
        )

    def test_result_text_is_not_used_for_the_outcome(self) -> None:
        # error_type stays independent of the outcome: an audit failure after an
        # applied delete is recorded with the outcome, not as an error event.
        evt = _event(write_outcome=APPLIED_AUDIT_FAILED)
        assert evt.is_error is False
        assert evt.error_type == ""


class TestGuardDecisionBlocks:
    def test_pass_does_not_block(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.PASS)
        assert decision.blocks is False

    def test_non_pass_blocks(self) -> None:
        decision = GuardDecision(type=GuardDecisionType.CYCLE)
        assert decision.blocks is True
