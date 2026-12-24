"""scripts/agent/tool_audit.py

Structured audit writers for tool approval and execution events.

Isolated here to keep audit concerns separate from execution logic. No record shape is
defined in this module: each writer supplies the event-specific fields of the contract
shape from `audit_store.events` (REQ-005) and appends through the client resolved from the
service slot (Plan row 8). The builder and the value mapping below are the single place an
Agent emitter gets its event from, so the other Agent emitters use them too.

Threading posture (flowrev001): the append exchange runs on one dedicated single-worker
executor, so appends submitted in order arrive at the Writer in that order and the event
loop never runs an append. `append_event` is for callers on worker threads;
`append_event_async` is for callers on the event loop. Only the executing thread changes.
Never submit a whole writer to the append worker: it would wait on itself.

Failure behavior (REQ-002, AC-2, ADR-018 INV-04): a writer never skips. A skipped emission
is indistinguishable from success, so the unavailable state is raised as the typed
`AuditUnavailableError`. The one approved exception (owner decision of 2026-12-04, option C)
is the READ `tool_exec` path: a READ tool is not an audit-required operation, so a failure
there is counted and reported, never a denial.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
import uuid
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Literal

from audit_store.client import AuditUnavailableError
from audit_store.events import (
    AuditEvent,
    carry_value,
)
from audit_store.events import (
    detail_value as contract_detail_value,
)
from shared.error_codes import derive_audit_outcome
from shared.execution_snapshot import build_execution_snapshot, snapshot_json
from shared.json_utils import dumps as _json_dumps
from shared.write_outcome import WriteOutcome

from agent.tool_enums import ApprovalDecisionType, RiskLevel
from agent.tool_policy import (
    classify_operation_type,
    find_runtime_tool,
    is_side_effecting,
)
from agent.tool_preparation import _canonical_args_hash
from agent.tool_result_formatter import mask_args

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)

AUDIT_ARGS_PREVIEW_MAX_CHARS = 1500

_ERROR_TYPE_DENIED = "denied"

# Approval decision to contract outcome (owner decision of 2026-12-04): `decision` stays as
# an allow-listed detail key, and the closed vocabulary carries the same meaning in
# `outcome`. `dry_run` is allowed: the gate allowed the call and did not run it, and the
# contract requires a vocabulary member, so an empty outcome is not available.
_DECISION_OUTCOMES: dict[str, str] = {
    ApprovalDecisionType.AUTO: "allowed",
    ApprovalDecisionType.APPROVED: "allowed",
    ApprovalDecisionType.DRY_RUN: "allowed",
    ApprovalDecisionType.DENIED: "rejected",
    ApprovalDecisionType.PLAN_BLOCKED: "rejected",
}

# The approval path also passes denial reasons as free-text decisions
# (`denied_gitops_push_blocked`, `denied_dry_run_error`, `denied_preview_failed`, and the
# policy preflight's `audit_decision`). The closed vocabulary carries them as `rejected`;
# the reason text stays in the `decision` detail key.
_DENIED_DECISION_PREFIX = "denied"

# Counted failures on the approved best-effort path (option C): the count is the reconciliation
# point with the counted-failure policy recorded for the MCP writers, and the warning is the
# report. The Agent runs one loop, so no lock is needed around the count.
_audit_failure_count = 0


def audit_failure_count() -> int:
    """Number of counted audit failures on the best-effort path."""
    return _audit_failure_count


def count_and_report(reason: str, tool: str, writer: str = "") -> None:
    """Count a best-effort failure and report it, so a skip is never read as success (option C).

    One report line per failure: the count is the reconciliation point with the counted-failure
    sources on the MCP side, and this warning is the report. The line names the writer and the
    tool only, never argument values.
    """
    global _audit_failure_count
    _audit_failure_count += 1
    if writer:
        logger.warning(
            "audit failure counted: %s (writer=%s, tool=%s)", reason, writer, tool
        )
    else:
        logger.warning("audit failure counted: %s (tool=%s)", reason, tool)


def decision_outcome(decision: ApprovalDecisionType | str) -> str:
    """The contract outcome for an approval decision, in the closed vocabulary."""
    value = str(decision)
    if value in _DECISION_OUTCOMES:
        return _DECISION_OUTCOMES[value]
    if value.startswith(_DENIED_DECISION_PREFIX):
        return "rejected"
    return "allowed"


def detail_value(value: object) -> str:
    """A details_json value as a string; a boolean keeps the JSON-literal spelling.

    `details_json` is `dict[str, str]`, so a structured value is carried as canonical JSON and
    an absent value as the empty string. A path-like or URL-like string value enters as sha256
    hex, so the contract's REQ-009 reject cannot fire on an emitter-supplied value. The
    normalization itself is the contract's, so no emitter has its own copy (Plan row 22).
    """
    return contract_detail_value(value)


def preview_fields(masked: Mapping[str, object]) -> dict[str, str]:
    """The contract preview fields: original length, content hash, truncation flag.

    The preview content itself does not travel; the masked content is what the hash covers, so
    redaction stays intact.
    """
    serialized = _json_dumps(masked)
    return {
        "args_preview_length": str(len(serialized)),
        "args_preview_hash": hashlib.sha256(serialized.encode("utf-8")).hexdigest(),
        "args_preview_truncated": detail_value(
            len(serialized) > AUDIT_ARGS_PREVIEW_MAX_CHARS
        ),
    }


def scope_value(scope: Mapping[str, str]) -> str:
    """`resource_scope` as one string value: canonical JSON of the scope mapping (owner decision)."""
    return _json_dumps({key: carry_value(value) for key, value in scope.items()})


def context_fields(ctx: AgentContext) -> dict[str, str]:
    """The context fields every Agent event carries; `task_id` is the workflow task."""
    return {
        "session_id": str(ctx.session.session_id) if ctx.session.session_id else "",
        "turn_id": ctx.turn.current_turn_id or "",
        "workflow_id": ctx.workflow.workflow_id or "",
        "task_id": ctx.workflow.current_task_id or "",
    }


def build_event(
    ctx: AgentContext,
    event_type: str,
    outcome: str,
    details: Mapping[str, object],
    *,
    tool_name: str = "",
    error_code: str = "",
    request_id: str = "",
    idempotency_key: str = "",
    args: Mapping[str, object] | None = None,
    write_outcome: WriteOutcome | Literal[""] = "",
    source: str = "agent",
    context: Mapping[str, str] | None = None,
) -> AuditEvent:
    """Build the contract event from the fields this writer owns; the client stamps identity.

    The context fields come from the service state, and a caller-supplied override (a caller
    that names the session, workflow, or task the record belongs to) replaces the context
    value for that field only.
    """
    fields = dict(context_fields(ctx))
    fields.update({key: value for key, value in (context or {}).items() if value})
    return AuditEvent(
        event_id=str(uuid.uuid4()),
        event_type=event_type,
        occurred_at=time.time(),
        source=source,
        tool_name=tool_name,
        outcome=outcome,
        error_code=error_code,
        write_outcome=write_outcome,
        request_id=request_id,
        idempotency_key_hash=(
            hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
            if idempotency_key
            else ""
        ),
        args_hash=(_canonical_args_hash(args) if args is not None else ""),
        session_id=fields["session_id"],
        turn_id=fields["turn_id"],
        workflow_id=fields["workflow_id"],
        task_id=fields["task_id"],
        details_json={key: detail_value(value) for key, value in details.items()},
    )


_APPEND_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="audit-append")


def append_executor() -> ThreadPoolExecutor:
    """The dedicated append worker, for turn-path call sites in other Agent modules.

    Submitting through this accessor keeps every turn-path write on the same single worker,
    so submission order is arrival order. Callers must await the result, never run a writer
    inside the worker itself.
    """
    return _APPEND_EXECUTOR


def _append_core(ctx: AgentContext, event: AuditEvent, mandatory: bool) -> None:
    """The blocking client exchange, executed on the dedicated append worker.

    It never submits to the executor itself: only the outer entries do, so a core run on the
    worker cannot wait on itself.
    """
    client = ctx.services_required.audit_client
    if client is None:
        # A missing client is the unavailable state, not a silent skip (Plan row 15).
        reason = "no audit client on the service slot"
        if mandatory:
            raise AuditUnavailableError(
                f"append_event refused for tool '{event.tool_name}' "
                f"(REQ-007 fail-closed): {reason}"
            )
        count_and_report(reason, event.tool_name)
        return
    try:
        client.append(event)
    except AuditUnavailableError:
        if mandatory:
            raise AuditUnavailableError(
                f"append_event refused for tool '{event.tool_name}' "
                f"(REQ-007 fail-closed): {event.event_type}"
            ) from None
        count_and_report("audit client unavailable", event.tool_name)


def append_event(
    ctx: AgentContext, event: AuditEvent, *, mandatory: bool = True
) -> None:
    """Append one event through the client resolved from the service slot (Plan row 8).

    `mandatory` is the fail-closed path: an unavailable client raises the typed refusal. Only
    the approved exception (option C) passes mandatory=False, where the failure is counted and
    reported instead of denying the operation. The exchange runs on the dedicated append worker
    and the caller waits for its result, so the typed failures surface at the same call site.
    """
    _APPEND_EXECUTOR.submit(_append_core, ctx, event, mandatory).result()


async def append_event_async(
    ctx: AgentContext, event: AuditEvent, *, mandatory: bool = True
) -> None:
    """Append one event from the event loop, with the failure semantics of `append_event`.

    The submitted append is shielded: a cancellation of the caller never drops a queued
    record. A failure that arrives after the cancellation has no caller left, so it is
    counted and reported.
    """
    append = asyncio.get_running_loop().run_in_executor(
        _APPEND_EXECUTOR, _append_core, ctx, event, mandatory
    )

    def _report_late_failure(done: asyncio.Future[None]) -> None:
        error = done.exception()
        if error is not None:
            count_and_report(str(error), event.tool_name)

    try:
        await asyncio.shield(append)
    except asyncio.CancelledError:
        append.add_done_callback(_report_late_failure)
        raise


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
    unknown tool name or an absent registry yields an empty scope: there is no
    configuration source to fall back to.
    """
    declared: Mapping[str, str] = {}
    if tool_name is not None:
        tool = find_runtime_tool(ctx.services_required.runtime_tools, tool_name)
        if tool is not None:
            declared = tool.resource_scope_keys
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


def _workflow_id_or_count(
    ctx: AgentContext, writer: str, tool: str, *, counted: bool
) -> str | None:
    """Return the workflow id, or None after counting and reporting the failure.

    assertaudit001: a missing workflow_id must not raise on the best-effort path — these
    writers can run after tool side effects, so an exception there would abort
    post-execution; the failure is counted and reported instead (option C). A mandatory
    caller passes `counted=False` and raises, so the count never records a refusal that
    the caller already sees. One report line per failure.
    """
    workflow_id = ctx.workflow.workflow_id
    if not workflow_id:
        if counted:
            count_and_report("called outside workflow context", tool, writer)
        return None
    return workflow_id


def _audit_required(ctx: AgentContext, tool_name: str, denied: bool) -> bool:
    """True when a record belongs to a side-effecting, non-denied operation.

    ADR-018 Decision Detail 7: only an audit-required operation is refused when its record
    cannot be written. A read-only or denied call, and every lifecycle record, is best-effort
    (counted and reported, never a denial). `audit_tool_exec` and `audit_approval` share this
    one rule so the approval and the execution record of a call never disagree. UNKNOWN (an
    unclassifiable tool with no registry) counts as side-effecting, fail closed.
    """
    return not denied and is_side_effecting(
        tool_name, ctx.services_required.runtime_tools
    )


async def audit_approval(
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
    """Append a tool_approval event through the client.

    The record is mandatory when it belongs to a side-effecting, non-denied operation (the
    same rule as `audit_tool_exec`): an unreachable Writer then refuses the call. For a
    read-only or denied call it is best-effort, counted and reported instead of raised
    (maintainer decision of 2026-12-24).

    ``request_id``, ``preview_source`` and ``fallback_reason`` record approval
    provenance; the operator's answer text has no parameter and is never logged.

    ``idempotency_key`` carries the logical call id (mcpdl001 REQ-008, AC-2):
    the same value the transport sends as X-Idempotency-Key and the state
    store keys on. The record carries it as `idempotency_key_hash`.
    """
    workflow_id = _workflow_id_or_count(ctx, "audit_approval", tool_name, counted=True)
    if workflow_id is None:
        return
    masked = mask_args(args, ctx.cfg.tool.masked_fields)
    details = {
        "operation_type": str(
            classify_operation_type(tool_name, ctx.services_required.runtime_tools)
        ),
        "resource_scope": scope_value(_extract_resource_scope(ctx, masked, tool_name)),
        "risk": str(risk),
        "decision": str(decision),
        "preview_source": preview_source,
        "fallback_reason": fallback_reason,
        **preview_fields(masked),
    }
    await append_event_async(
        ctx,
        build_event(
            ctx,
            "tool_approval",
            decision_outcome(decision),
            details,
            tool_name=tool_name,
            request_id=request_id,
            idempotency_key=idempotency_key,
            args=args,
        ),
        mandatory=_audit_required(
            ctx, tool_name, decision_outcome(decision) == "rejected"
        ),
    )


def audit_workflow_start(
    ctx: AgentContext,
    task_id: str,
    workflow_version: str,
    workflow_id: str = "",
    session_id: str = "",
) -> None:
    """Append a workflow_start event through the client (best-effort, counted on refusal)."""
    append_event(
        ctx,
        build_event(
            ctx,
            "workflow_start",
            "ok",
            {"workflow_version": workflow_version},
            context={
                "task_id": task_id,
                "workflow_id": workflow_id,
                "session_id": session_id,
            },
        ),
        mandatory=False,
    )


async def audit_stage_completed(
    ctx: AgentContext,
    task_id: str,
    stage_id: str,
    elapsed_ms: float,
    workflow_id: str = "",
    session_id: str = "",
) -> None:
    """Append a stage_completed event through the client (best-effort, counted on refusal).

    A refusal is counted and reported, never raised, so an unreachable Writer cannot make the
    execute stage fail and be retried by the workflow engine.
    """
    await append_event_async(
        ctx,
        build_event(
            ctx,
            "stage_completed",
            "ok",
            {"stage_id": stage_id, "elapsed_ms": elapsed_ms},
            context={
                "task_id": task_id,
                "workflow_id": workflow_id,
                "session_id": session_id,
            },
        ),
        mandatory=False,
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
    """Append a tool_exec event through the client.

    Every record carries ``execution_snapshot_json`` (canonical JSON of the
    deployment fingerprint captured at call time, toolexec001);
    ``dedup_state`` is carried only when non-empty (dispatcher dedup outcome, empty for
    non-dispatch-originated or freshly executed calls).

    ``write_outcome`` is an event field (filemcp003 REQ-007), not a payload-only
    addition: it is the closed enum value, and the empty value means no outcome was
    classified (AC-4).

    ``task_linkage`` is populated from the workflow context
    (``ctx.workflow.current_task_id``) when the caller supplies an empty value; the
    record carries it as `task_id`, and `turn_id` is always the turn id (mcpai007
    REQ-004, REQ-007). ``mcp_request_id`` is carried as `request_id` and `error_type` as
    `error_code`. `outcome` is the value the shared derivation rule produces from the reported
    code (REQ-011, plan shellmcp002 row 15); ``is_error`` is that rule's `failed` input, which the
    rule reads only when the caller reports no code.

    ``idempotency_key`` carries the logical call id (mcpdl001 REQ-008). For
    side-effecting calls the record is mandatory (REQ-007, AC-5): a missing call
    identity, logical call id, or workflow id raises `AuditUnavailableError` instead of
    skipping, and the caller must treat it as a denial. A READ tool is not an
    audit-required operation (owner decision of 2026-12-04, option C), so the
    non-mandatory path counts and reports its failure instead of denying.
    """
    op_type = classify_operation_type(tool_name, ctx.services_required.runtime_tools)
    # Side-effect classification follows the shared predicate is_side_effecting()
    # in agent.tool_policy: anything but READ is mandatory, and UNKNOWN (an
    # unclassifiable tool with no registry) is mandatory too, fail closed.
    mandatory = _audit_required(ctx, tool_name, error_type == _ERROR_TYPE_DENIED)

    if not mcp_request_id and not source and error_type != _ERROR_TYPE_DENIED:
        if mandatory:
            raise AuditUnavailableError(
                f"audit_tool_exec refused: no mcp_request_id or source for "
                f"side-effecting tool '{tool_name}' (REQ-007 fail-closed)"
            )
        count_and_report("no mcp_request_id or source", tool_name)
        return
    if mandatory and not idempotency_key:
        raise AuditUnavailableError(
            f"audit_tool_exec refused: missing logical call id for "
            f"side-effecting tool '{tool_name}' (REQ-008)"
        )
    workflow_id = _workflow_id_or_count(
        ctx, "audit_tool_exec", tool_name, counted=not mandatory
    )
    if workflow_id is None:
        if mandatory:
            raise AuditUnavailableError(
                f"audit_tool_exec refused: called outside workflow context "
                f"for side-effecting tool '{tool_name}' (REQ-007 fail-closed)"
            )
        return
    masked = mask_args(args, ctx.cfg.tool.masked_fields)
    details: dict[str, object] = {
        "operation_type": str(op_type),
        "resource_scope": scope_value(_extract_resource_scope(ctx, masked, tool_name)),
        **preview_fields(masked),
    }
    if artifact_uri:
        details["artifact_uri"] = artifact_uri
    if dedup_state:
        details["dedup_state"] = dedup_state
    details["execution_snapshot_json"] = snapshot_json(build_execution_snapshot())

    append_event(
        ctx,
        build_event(
            ctx,
            "tool_exec",
            # The outcome is derived from the reported code, not from the wire flag (REQ-011).
            # `is_error` is passed as the rule's `failed` keyword, which the rule reads only when
            # no code is reported, so a consumer that reports nothing keeps its current behavior.
            derive_audit_outcome(error_type, failed=is_error),
            details,
            tool_name=tool_name,
            error_code=error_type,
            request_id=mcp_request_id,
            idempotency_key=idempotency_key,
            args=args,
            write_outcome=write_outcome,
            source=source or "agent",
            context={"task_id": task_linkage},
        ),
        mandatory=mandatory,
    )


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
    """Append a round-wide execution event through the client (best-effort, counted on refusal)."""
    details: dict[str, object] = {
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
    append_event(ctx, build_event(ctx, "round_exec", "ok", details), mandatory=False)
