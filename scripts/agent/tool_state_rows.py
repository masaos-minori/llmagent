"""scripts/agent/tool_state_rows.py — intent record and tool_call_state row lifecycle.

Writer layer for the intent gate and the tool_call_state rows around one
prepared tool call:
  _INTENT_FAILURE_ERROR_CODE / _INTENT_FAILURE_OUTCOME: the closed mapping an intent-phase failure reports
  _commit_intent: the intent append and its acknowledgment gate
  _record_pending_state: the pending row written before dispatch
  _finalize_state: the row transitions in the intent vocabulary

The call sites and the store offload (run_store_call) stay in agent/tool_runner.py.
Dependency direction: tool_state_rows -> tool_call_identity, tool_exceptions,
tool_policy, tool_preparation, tool_result_audit.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from audit_store.client import AuditUnavailableError
from shared.write_outcome import CONFIRMED_NOT_APPLIED

from agent.tool_call_identity import (
    _classify_retry_class,
    _logical_call_id,
)
from agent.tool_exceptions import IntentRecordUnavailableError
from agent.tool_policy import is_side_effecting
from agent.tool_preparation import PreparedToolCall
from agent.tool_result_audit import record_tool_intent

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)

# The closed code an intent-phase failure maps to (owner decision of 2026-12-06): no new code
# is registered in scripts/audit_store/events.py, which is outside the Plan's frozen target
# table, so the failure maps to `database_unavailable`, an existing ERROR_CODES member. Nothing
# dispatched, so the outcome is the not-applied one: a call refused before the side effect
# never applied anything, and it stays retryable because CONFIRMED_NOT_APPLIED is not a
# NO_AUTO_RETRY_OUTCOMES member. The audit record cannot carry either value when the Writer is
# the failure, so the code and the outcome are reported in the tool-error row this path builds.
_INTENT_FAILURE_ERROR_CODE = "database_unavailable"
_INTENT_FAILURE_OUTCOME = CONFIRMED_NOT_APPLIED


def _commit_intent(
    ctx: AgentContext, pc: PreparedToolCall, state_key: str | None
) -> None:
    """Commit the intent event and await the acknowledgment before dispatch (REQ-004, AC-1).

    The append is the acknowledgment: `dispatch_starting` is entered only after it returns.
    A read-only or preview call creates no intent record (REQ-008, AC-7), so this is a no-op
    for it and no client call happens.

    A refused append is the typed client failure state, never a silent skip (INV-04), and is
    reported through the failure state `agent.tool_exceptions` defines for an uncommitted
    audit-required request (REQ-004): the caller denies the call before the side effect, the
    row moves to the terminal non-replayable state, and the closed code plus the not-applied
    outcome are named in the failure so the caller sees the mapping. A timeout before dispatch
    is the same failure state.
    """
    if state_key is None:
        # No intent record: the gate is the side-effecting path only (REQ-008). A preview call
        # reaches here with no row, so it produces no client call at all.
        return None
    if not is_side_effecting(pc.name, ctx.services_required.runtime_tools):
        # A read-only call is not required to write an intent record (REQ-008, AC-7), so this
        # gate makes no client call for it; the completion record stays the only one.
        return None
    try:
        record_tool_intent(ctx, pc.name, pc.args, _logical_call_id(pc))
    except (AuditUnavailableError, TimeoutError) as exc:
        raise IntentRecordUnavailableError(
            f"intent event not acknowledged for side-effecting tool {pc.name!r} "
            f"(error_code={_INTENT_FAILURE_ERROR_CODE}, "
            f"write_outcome={_INTENT_FAILURE_OUTCOME}): {exc}"
        ) from exc


def _record_pending_state(ctx: AgentContext, pc: PreparedToolCall) -> str | None:
    """Write the pending tool_call_state row before dispatch.

    Returns the state key (the logical call id, REQ-003), else None for
    read-only calls on any unwired/failed path.

    Fail-closed for side-effecting calls (REQ-005/REQ-007): a missing logical
    call id, unwired recorder/task, or a recorder write failure raises
    IntentRecordUnavailableError — no dispatch without the durable intent row.
    Read-only calls keep the logged best-effort path.

    A preview call writes no row (REQ-009): the call did not apply a side
    effect, so workflow state must not report it as an applied write. The audit
    record is still emitted by the caller.
    """
    if pc.context.execution_mode == "preview":
        return None
    key = _logical_call_id(pc)
    side_effecting = is_side_effecting(pc.name, ctx.services_required.runtime_tools)
    recorder = ctx.workflow.tool_call_recorder
    task_id = ctx.workflow.current_task_id
    context = pc.context
    if not key or recorder is None or task_id is None:
        if side_effecting:
            raise IntentRecordUnavailableError(
                f"cannot record tool_call_state for side-effecting tool {pc.name!r}: "
                f"{'no logical call id' if not key else 'recorder/task context unwired'}"
            )
        return None
    try:
        # The hash is the preparation-phase value carried on the context; it is not
        # recomputed here, so the stored hash is the one directive matching compares.
        recorder.record_tool_call(
            task_id,
            key,
            pc.name,
            _classify_retry_class(pc.name, ctx.services_required.runtime_tools),
            context.args_hash,
        )
    except Exception as exc:  # noqa: BLE001 — classification decides fail-closed vs best-effort
        if side_effecting:
            raise IntentRecordUnavailableError(
                f"tool_call_state record failed for side-effecting tool {pc.name!r}"
            ) from exc
        logger.warning("tool-call state record failed tool=%r: %s", pc.name, exc)
        return None
    return key


def _finalize_state(
    ctx: AgentContext, state_key: str | None, state: str, tool_name: str = ""
) -> None:
    """Move the tool_call_state row to another state in the intent vocabulary.

    No-op when no pending row was written (state_key None) or the recorder is
    unwired. BaseException paths never reach a terminal transition: the row
    stays at whatever dispatch-stage state it reached.

    Fail-closed for side-effecting calls (REQ-007): a recorder write failure
    raises IntentRecordUnavailableError instead of the old logged warning;
    read-only calls keep the best-effort warning.
    """
    if state_key is None:
        return
    recorder = ctx.workflow.tool_call_recorder
    if recorder is None:
        return
    try:
        recorder.finalize_tool_call(state_key, state)
    except Exception as exc:  # noqa: BLE001 — classification decides fail-closed vs best-effort
        if is_side_effecting(tool_name, ctx.services_required.runtime_tools):
            raise IntentRecordUnavailableError(
                f"tool_call_state {state!r} finalize failed for side-effecting tool {tool_name!r}"
            ) from exc
        logger.warning("tool-call state finalize failed key=%s: %s", state_key, exc)
