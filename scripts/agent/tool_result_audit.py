"""scripts/agent/tool_result_audit.py — audit bridge for the tool-result write paths.

The two tool-result write paths, the tool_exec event append through the client and the
transport_failure diagnostic record, live here so the runner keeps only the call wiring.
The bridge has no record shape of its own: it passes the dispatcher dedup state, the
classified write outcome, and the logical call id to the single Agent builder in
`agent.tool_audit`, which appends through the client.

The intent record of one operation and its completion record share the logical call id and
`args_hash` (REQ-006). The two phases are told apart by `outcome`: `allowed` for the intent
record, `ok` for the completion record, the convention the File delete reference
implementation uses. `phase` is not carried here: it is an `mcp_tool_exec` key of the details
allow-list, not a `tool_exec` one (owner decision of 2026-12-06).
"""

from __future__ import annotations

import asyncio
from functools import partial
from typing import TYPE_CHECKING

from shared.execution_snapshot import build_execution_snapshot, snapshot_json
from shared.transport_dto import ToolCallResult
from shared.write_outcome import (
    APPLIED_AUDIT_FAILED,
    OUTCOME_UNKNOWN,
    WriteOutcome,
)

from agent.tool_audit import (
    append_event,
    append_executor,
    audit_tool_exec,
    build_event,
    preview_fields,
)
from agent.tool_policy import classify_operation_type
from agent.tool_result_formatter import mask_args

if TYPE_CHECKING:
    from agent.context import AgentContext

# One length for the CLI display threshold, the tool-result log cap and the audit slice, so
# the three cannot drift apart.
TOOL_RESULT_MAX_CHARS = 500


def record_tool_intent(
    ctx: AgentContext,
    name: str,
    args: dict,
    call_id: str,
) -> None:
    """Append the intent record for one call through the client.

    REQ-004, REQ-006: the event is built through the single Agent builder, as every Agent record
    is: the bridge supplies the event's detail values, not a shape of its own. `outcome` is
    `allowed`, the state the operation was approved into, the convention the File delete reference
    implementation uses, so the intent record and the completion record of one operation join
    on the logical call id and `args_hash` without a `phase` key, which `tool_exec` does not
    allow.

    The append is the acknowledgment: the caller must not enter `dispatch_starting` before it
    returns. A refused append is the typed client failure state, never a silent skip (INV-04),
    and the caller reads it as a denial.
    """
    op_type = classify_operation_type(name, ctx.services_required.runtime_tools)
    masked = mask_args(args, ctx.cfg.tool.masked_fields)
    append_event(
        ctx,
        build_event(
            ctx,
            "tool_exec",
            "allowed",
            {
                "operation_type": str(op_type),
                **preview_fields(masked),
                "execution_snapshot_json": snapshot_json(build_execution_snapshot()),
            },
            tool_name=name,
            idempotency_key=call_id,
            args=args,
        ),
        mandatory=True,
    )


def classify_completion_audit_failure(dispatch_stage: str) -> WriteOutcome:
    """Classify a completion-commit failure by the state reached, not by exception type.

    REQ-005: `response_received` means the side effect landed and only its record is missing, so
    the outcome is the applied-with-failed-audit one. Any dispatch-stage state (`sent`, or nothing
    sent) leaves the effect unconfirmed, so the outcome is the unknown one. Both are members of
    `NO_AUTO_RETRY_OUTCOMES`, so the call is never replayed automatically.
    """
    return APPLIED_AUDIT_FAILED if dispatch_stage == "response" else OUTCOME_UNKNOWN


def record_tool_exec(
    ctx: AgentContext,
    name: str,
    args: dict,
    result: ToolCallResult,
    call_id: str,
) -> None:
    """Write the tool_exec audit line for one executed call.

    ``dedup_state``, ``write_outcome``, and the logical call id ride on the
    result and the preparation-time identity; the writers populate the event ids
    from context. The outcome is not decided here: the writer derives it from the
    code carried by ``error_type`` through the rule in
    scripts/shared/error_codes.py, so ``is_error`` reaches the writer only as that
    rule's failed input, which the rule reads when no code was reported.
    """
    audit_tool_exec(
        ctx,
        name,
        args,
        result.is_error,
        result.request_id,
        result.error_type,
        source=result.source,
        idempotency_key=call_id,
        dedup_state=result.dedup_state,
        write_outcome=result.write_outcome,
    )


async def record_transport_failure(
    ctx: AgentContext,
    name: str,
    result: ToolCallResult,
    call_id: str,
) -> None:
    """Persist a transport-level failure to diagnostics off the loop, when wired.

    The offload submits to the dedicated append worker (flowrev001, AC-4), so this path no
    longer runs on the asyncio default executor; the guard conditions are carried over unchanged
    from the runner (REQ-007);
    the record gains the call identity keys (REQ-005): `task_id` is the workflow
    task and `turn_id` the turn id in both the diagnostic record and the contract
    event, so the two now agree. The former audit shape put the turn id in
    `task_id` (UNK-01 option B); that shape is what this migration removes.
    """
    if (
        not result.is_error
        or result.error_type != "transport"
        or ctx.diagnostics is None
    ):
        return
    await asyncio.get_running_loop().run_in_executor(
        append_executor(),
        partial(
            ctx.diagnostics.save_transport_failure,
            session_id=getattr(ctx.session, "session_id", None),
            tool_name=name,
            server_key=result.server_key or "",
            error_msg=result.output[:TOOL_RESULT_MAX_CHARS],
            call_id=call_id,
            request_id=result.request_id,
            task_id=ctx.workflow.current_task_id or "",
            turn_id=ctx.turn.current_turn_id or "",
        ),
    )
