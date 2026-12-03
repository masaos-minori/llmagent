"""scripts/agent/tool_audit.py

Structured audit-log writers for tool approval and execution events.

Isolated here to keep audit concerns separate from execution logic.
"""

from __future__ import annotations

import dataclasses
import logging
import time
from collections.abc import Mapping
from typing import TYPE_CHECKING, Literal

from shared.execution_snapshot import build_execution_snapshot, snapshot_json
from shared.json_utils import dumps as _json_dumps
from shared.write_outcome import WriteOutcome

from agent.shared.models import ToolApprovalEvent, ToolExecEvent
from agent.tool_enums import ApprovalDecisionType, OperationType, RiskLevel
from agent.tool_exceptions import AuditUnavailableError
from agent.tool_policy import classify_operation_type
from agent.tool_result_formatter import mask_args

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)

AUDIT_ARGS_PREVIEW_MAX_CHARS = 1500

_ERROR_TYPE_DENIED = "denied"

# Operation types whose tool_exec audit record is mandatory (mcpdl001 REQ-007):
# mirrors the ALL_SIDE_EFFECTING_TOOLS classification in agent.tool_policy.
_MANDATORY_AUDIT_OP_TYPES: frozenset[OperationType] = frozenset(
    {
        OperationType.WRITE,
        OperationType.DELETE,
        OperationType.EXECUTE,
        OperationType.API_WRITE,
    }
)


def _bounded_preview(masked: dict) -> dict:
    """Bound the serialized args preview; oversized payloads become an envelope."""
    serialized = _json_dumps(masked)
    if len(serialized) <= AUDIT_ARGS_PREVIEW_MAX_CHARS:
        return masked
    return {
        "preview": serialized[:AUDIT_ARGS_PREVIEW_MAX_CHARS],
        "truncated": True,
    }


def _extract_resource_scope(
    ctx: AgentContext,
    masked: dict,
    tool_name: str | None = None,
) -> dict[str, str]:
    """Pull resource keys from masked args for audit events.

    The key set and its handling come from the registered tool's declared
    `resource_scope_keys` mapping alone (agentcfg003 REQ-004/REQ-008, REQ-011:
    no configuration-map source). A `path`-kind list value is recorded as its
    non-empty elements joined with ';'; `branch`- and `repo`-kind values are
    recorded as plain strings; `non_escalating` keys are never written. An
    unknown tool name (KeyError) or an absent registry yields an empty scope:
    there is no configuration source to fall back to.
    """
    declared: Mapping[str, str] = {}
    runtime_tools = ctx.services_required.runtime_tools
    if tool_name is not None and runtime_tools is not None:
        try:
            declared = runtime_tools.get(tool_name).resource_scope_keys
        except KeyError:
            declared = {}
    scope: dict[str, str] = {}
    for key, value in masked.items():
        kind = declared.get(key)
        if kind is None or kind == "non_escalating":
            continue
        if kind == "path" and isinstance(value, list):
            entries = [str(item) for item in value if str(item)]
            if entries:
                scope[key] = ";".join(entries)
        else:
            scope[key] = str(value)
    return scope


def _workflow_id_or_skip(ctx: AgentContext, writer: str, tool: str) -> str | None:
    """Return the workflow id, or None after logging a skip warning.

    assertaudit001: a missing workflow_id must not raise — these writers can run
    after tool side effects, so an exception here would abort post-execution.
    The warning names the writer and the tool only, never argument values.
    """
    workflow_id = ctx.workflow.workflow_id
    if not workflow_id:
        logger.warning(
            "%s skipped: called outside workflow context (tool=%s)",
            writer,
            tool,
        )
        return None
    return workflow_id


def audit_approval(
    ctx: AgentContext,
    tool_name: str,
    risk: RiskLevel | str,
    args: dict,
    decision: ApprovalDecisionType | str,
    idempotency_key: str = "",
    *,
    request_id: str = "",
    preview_source: str = "",
    fallback_reason: str = "",
) -> None:
    """Write a structured tool_approval event to the audit log.

    ``request_id``, ``preview_source`` and ``fallback_reason`` record approval
    provenance; the operator's answer text has no parameter and is never logged.

    ``idempotency_key`` carries the logical call id (mcpdl001 REQ-008, AC-2):
    the same value the transport sends as X-Idempotency-Key and the state
    store keys on.
    """
    if ctx.services_required.audit_logger is None:
        return
    workflow_id = _workflow_id_or_skip(ctx, "audit_approval", tool_name)
    if workflow_id is None:
        return
    masked = mask_args(args, ctx.cfg.tool.masked_fields)
    resource_scope = _extract_resource_scope(ctx, masked, tool_name)
    evt = ToolApprovalEvent(
        event="tool_approval",
        task_id=ctx.turn.current_turn_id or "",
        tool=tool_name,
        operation_type=classify_operation_type(
            tool_name, ctx.services_required.runtime_tools
        ),
        resource_scope=resource_scope,
        risk=str(risk),
        decision=str(decision),
        args_preview=_bounded_preview(masked),
        ts=time.time(),
        workflow_id=workflow_id,
        session_id=str(ctx.session.session_id) if ctx.session.session_id else "",
        idempotency_key=idempotency_key,
        task_linkage=ctx.workflow.current_task_id or "",
        request_id=request_id,
        preview_source=preview_source,
        fallback_reason=fallback_reason,
        turn_id=ctx.turn.current_turn_id or "",
    )
    ctx.services_required.audit_logger.info(_json_dumps(dataclasses.asdict(evt)))


def audit_workflow_start(
    ctx: AgentContext,
    task_id: str,
    workflow_version: str,
    workflow_id: str = "",
    session_id: str = "",
) -> None:
    """Write workflow_start event to audit log."""
    if ctx.services_required.audit_logger is None:
        return
    ctx.services_required.audit_logger.info(
        _json_dumps(
            {
                "event": "workflow_start",
                "task_id": task_id,
                "workflow_id": workflow_id,
                "session_id": session_id,
                "workflow_version": workflow_version,
                "ts": time.time(),
            }
        )
    )


def audit_stage_completed(
    ctx: AgentContext,
    task_id: str,
    stage_id: str,
    elapsed_ms: float,
    workflow_id: str = "",
    session_id: str = "",
) -> None:
    """Write stage_completed event to audit log."""
    if ctx.services_required.audit_logger is None:
        return
    ctx.services_required.audit_logger.info(
        _json_dumps(
            {
                "event": "stage_completed",
                "task_id": task_id,
                "workflow_id": workflow_id,
                "session_id": session_id,
                "stage_id": stage_id,
                "elapsed_ms": elapsed_ms,
                "ts": time.time(),
            }
        )
    )


def audit_tool_exec(
    ctx: AgentContext,
    tool_name: str,
    args: dict,
    is_error: bool,
    mcp_request_id: str,
    error_type: str = "",
    artifact_uri: str | None = None,
    source: str = "",
    idempotency_key: str = "",
    task_linkage: str = "",
    dedup_state: str = "",
    write_outcome: WriteOutcome | Literal[""] = "",
) -> None:
    """Write a tool_exec event with mcp_request_id to the audit log.

    Every record carries ``execution_snapshot_json`` (canonical JSON of the
    deployment fingerprint captured at call time, toolexec001);
    ``dedup_state`` is serialized only when non-empty (dispatcher dedup outcome, empty for non-dispatch-originated or freshly executed calls).

    ``write_outcome`` is an event field (filemcp003 REQ-007), not a payload-only
    addition: it is serialized with the event, so the record's key set gains it,
    and the empty value means no outcome was classified (AC-4).

    ``task_linkage`` is populated from the workflow context
    (``ctx.workflow.current_task_id``) when the caller supplies an empty value;
    ``turn_id`` is always the turn id (mcpai007 REQ-004).

    ``idempotency_key`` carries the logical call id (mcpdl001 REQ-008). For
    side-effecting calls the audit record is mandatory (REQ-007, AC-5): a
    missing audit logger, call identity, logical call id, or workflow id
    raises AuditUnavailableError instead of skipping, and the caller must
    treat it as a denial. Read-only calls and the denied-event path
    (_ERROR_TYPE_DENIED) keep the silent-skip best-effort behavior.
    """
    op_type = classify_operation_type(tool_name, ctx.services_required.runtime_tools)
    # Side-effect classification follows the ALL_SIDE_EFFECTING_TOOLS semantics
    # of classify_operation_type (static sets + registry is_write). UNKNOWN (an
    # unclassifiable tool with no registry) is NOT treated as side-effecting:
    # dispatch itself rejects unregistered tools, so it stays best-effort here.
    mandatory = (
        op_type in _MANDATORY_AUDIT_OP_TYPES and error_type != _ERROR_TYPE_DENIED
    )

    if ctx.services_required.audit_logger is None:
        if mandatory:
            raise AuditUnavailableError(
                f"audit_tool_exec refused: audit logger unavailable for "
                f"side-effecting tool '{tool_name}' (REQ-007 fail-closed)"
            )
        return
    if not mcp_request_id and not source and error_type != _ERROR_TYPE_DENIED:
        if mandatory:
            raise AuditUnavailableError(
                f"audit_tool_exec refused: no mcp_request_id or source for "
                f"side-effecting tool '{tool_name}' (REQ-007 fail-closed)"
            )
        return
    if mandatory and not idempotency_key:
        raise AuditUnavailableError(
            f"audit_tool_exec refused: missing logical call id for "
            f"side-effecting tool '{tool_name}' (REQ-008)"
        )
    workflow_id = _workflow_id_or_skip(ctx, "audit_tool_exec", tool_name)
    if workflow_id is None:
        if mandatory:
            raise AuditUnavailableError(
                f"audit_tool_exec refused: called outside workflow context "
                f"for side-effecting tool '{tool_name}' (REQ-007 fail-closed)"
            )
        return
    masked = mask_args(args, ctx.cfg.tool.masked_fields)
    resource_scope = _extract_resource_scope(ctx, masked, tool_name)
    evt = ToolExecEvent(
        event="tool_exec",
        task_id=ctx.turn.current_turn_id or "",
        tool=tool_name,
        operation_type=op_type,
        resource_scope=resource_scope,
        mcp_request_id=mcp_request_id,
        is_error=is_error,
        args_preview=_bounded_preview(masked),
        ts=time.time(),
        source=source if source else "agent",
        error_type=error_type,
        write_outcome=write_outcome,
        workflow_id=workflow_id,
        session_id=str(ctx.session.session_id) if ctx.session.session_id else "",
        idempotency_key=idempotency_key,
        task_linkage=task_linkage or (ctx.workflow.current_task_id or ""),
        artifact_uri=artifact_uri,
        turn_id=ctx.turn.current_turn_id or "",
    )
    payload = dataclasses.asdict(evt)
    payload["execution_snapshot_json"] = snapshot_json(build_execution_snapshot())
    if dedup_state:
        payload["dedup_state"] = dedup_state
    ctx.services_required.audit_logger.info(_json_dumps(payload))


def write_round_exec(
    ctx: AgentContext,
    *,
    round_id: str,
    tool_count: int,
    mode: str,
    has_side_effect: bool,
    trigger_tool: str | None,
    elapsed_ms: float,
    affected_tools: list[str] | None = None,
    serial_reason: str | None = None,
    estimated_parallel_ms: float | None = None,
    scheduling_mode: str | None = None,
) -> None:
    """Log a round-wide execution event, capturing serialization impact."""
    if ctx.services_required.audit_logger is None:
        return
    ctx.services_required.audit_logger.info(
        _json_dumps(
            {
                "event": "round_exec",
                "source": "agent",
                "ts": time.time(),
                "round_id": round_id,
                "tool_count": tool_count,
                "mode": mode,
                "has_side_effect": has_side_effect,
                "trigger_tool": trigger_tool,
                "elapsed_ms": round(elapsed_ms, 1),
                "affected_tools": affected_tools or [],
                "serial_reason": serial_reason,
                "estimated_parallel_ms": (
                    round(estimated_parallel_ms, 1)
                    if estimated_parallel_ms is not None
                    else None
                ),
                "scheduling_mode": scheduling_mode,
            }
        )
    )
