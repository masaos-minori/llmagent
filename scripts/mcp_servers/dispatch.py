"""scripts/mcp_servers/dispatch.py

Tool dispatch helpers extracted from mcp/server.py, so MCP servers can import
dispatch_tool without pulling in the full MCPServer base class.

This is the call boundary where an audit record is created for every server, so it is
also the point where the audit client is read (REQ-001, REQ-002, REQ-009). The client is
bound once per process through `configure_audit_client()`; this module builds no record
and appends nothing, it only reports the unavailable state for a side-effecting call
before the handler runs. Read-only calls need no record, so they execute without a client.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
import sqlite3
from collections.abc import Awaitable, Callable, Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Literal

from audit_store.client import AuditClient, AuditUnavailableError
from shared.error_codes import EXCEPTION_CODE_FIELD, code_for_reason_code
from shared.execution_snapshot import build_execution_snapshot
from shared.mcp_dedup import (
    DedupLeaseConflict,
    DedupStore,
    DedupStoreConfig,
    DedupStoreError,
    open_dedup_store,
)
from shared.mcp_health_contract import (
    derive_readiness,
    prerequisite_result,
)
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)
from shared.tool_constants import ALL_SIDE_EFFECTING_TOOLS
from shared.tool_metadata import retry_policy_is_retryable
from shared.write_outcome import WriteOutcome

from mcp_servers.dedup_gate import (
    _IDEMPOTENCY_CACHE_MAX_ENTRIES as _IDEMPOTENCY_CACHE_MAX_ENTRIES,
)
from mcp_servers.dedup_gate import (
    _IDEMPOTENCY_CACHE_TTL_SECONDS as _IDEMPOTENCY_CACHE_TTL_SECONDS,
)
from mcp_servers.dedup_gate import (
    _OWNED_STATES,
    DispatchResult,
    _dedup_decision,
    _duplicate_cache,
    _idem_now,
    _idem_store,
    _LeaseHeartbeat,
    _new_owner_id,
)
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.models import CallToolResponse, ToolArgs

__all__ = [
    "DispatchResult",
    "HandlerExecutionResult",
    "HandlerOutcome",
    "HandlerResult",
    "audit_client",
    "audit_client_available",
    "configure_audit_client",
    "configure_dedup",
    "configure_tool_retry_policies",
    "dedup_store_and_config",
    "dispatch_tool",
]

logger = logging.getLogger(__name__)

# Handler return contract (filemcp003 REQ-004, extended by shellmcp002 REQ-004): a handler
# returns plain text, a text-plus-outcome pair, or the named typed result that carries the code
# and the execution evidence it decided. Plain text and the pair carry neither, so every
# existing handler stays valid.
HandlerOutcome = WriteOutcome | Literal[""]


@dataclass(frozen=True)
class HandlerExecutionResult:
    """Named handler result: the values the handler decided for one call (REQ-004).

    `text` is the display text, `outcome` is the classified write outcome, `code` is a member
    of the closed vocabulary in `scripts/shared/error_codes.py`, and `side_effect_applied` is
    execution evidence recorded by the handler, not the tool entry's side-effect flag (REQ-008).
    The dispatcher transports these values unchanged; it decides none of them.
    """

    text: str
    outcome: HandlerOutcome = ""
    code: str = ""
    side_effect_applied: bool = False


HandlerResult = str | tuple[str, HandlerOutcome] | HandlerExecutionResult

# The durable-dedup decision machinery (DispatchResult, the overlay
# cache, the owner nonce, the acquisition-branch mapping, the owned-state set)
# lives in mcp_servers.dedup_gate and is re-exported here: every consumer keeps
# importing it from mcp_servers.dispatch, and the re-exported `_duplicate_cache`
# is the same object the gate module reads and writes.

# Canonical side-effect membership (ADR-004, sideeffect001): the single source
# in shared.tool_constants, shared with the HTTP fail-closed gate, the
# tool_policy static classification, and the server.py REQ-004 boundary.
_write_tools = ALL_SIDE_EFFECTING_TOOLS


def _normalize_args_hash(args: ToolArgs) -> str:
    """Deterministic hash of arguments so logically identical arguments match
    regardless of insertion order."""
    serialized = json.dumps(args, sort_keys=True, default=str)
    return sha256(serialized.encode("utf-8")).hexdigest()


def _is_side_effecting(tool_name: str) -> bool:
    """Check if a tool name belongs to the write/dangerous/exec sets."""
    return tool_name in _write_tools


# --- Audit client at the call boundary -----------------------------
#
# Inject-only process-wide client, the same bootstrap-seam shape as `configure_dedup()`:
# the server bootstrap binds the one client built for its own server key, so the boundary
# reads caller identity once per process instead of re-deriving it per server (REQ-009).
# The boundary creates no record here — a consumer appends through the client — so this
# module holds no record shape and no vocabulary of its own.
#
# An unbound slot is the unavailable state, not an opt-out: a side-effecting call is
# refused with the typed failure state before the handler runs (REQ-002, AC-2, INV-04).
# Read tools are not audit-required, so a read-only call executes without a client.

_audit_client: AuditClient | None = None


def configure_audit_client(client: AuditClient | None) -> None:
    """Bind the process audit client to the call boundary (bootstrap seam, REQ-001).

    Passing `None` puts the boundary in the unavailable state explicitly: that is the state
    a process with no Writer connection has, not a way to skip the audit requirement.
    """
    global _audit_client
    _audit_client = client


def audit_client() -> AuditClient | None:
    """The client bound to the boundary, or `None` when nothing is bound."""
    return _audit_client


def _gate_prerequisite(name: str, proven: bool) -> SecurityCheckResult:
    """The prerequisite result for one gate observation, in the shape the derivation reads.

    Decision recorded 2026-12-10 (plan row 13): the boundary reads no per-server module, so the
    two names it can decide are `dedup_readiness` and `audit_writer_readiness`, each from the state
    the existing boundary observed. The result carries a closed-vocabulary code only: an unproven
    name is `capability_unavailable`, a proven one is `ok`. The registry codes the typed refusal
    reports (`dedup_store_error`, `database_unavailable`, `dependency_unreachable`) are not members
    of `SECURITY_REASON_CODES`, so they stay on the refusal path and never enter the derivation
    (AC-12); the reported value is `code_for_reason_code()` resolving the derivation's code, which
    is the mechanism this module already uses (`_failed_row_code`).
    """
    status = SecurityCheckStatus.OK if proven else SecurityCheckStatus.FAILED
    code = REASON_OK if proven else REASON_CAPABILITY_UNAVAILABLE
    return prerequisite_result(name, status, code)


def audit_client_available() -> bool:
    """Whether a new side-effecting call can append: a bound client that accepts new work.

    The decision is the client's, so the gate reports the capacity state as the client decided
    it (REQ-004); an unbound process still reports false (INV-04). The readiness decision for the
    name is the derivation's (AC-6), read through `proven()`.
    """
    client = _audit_client
    readiness = derive_readiness(
        {
            "audit_writer_readiness": _gate_prerequisite(
                "audit_writer_readiness",
                client is not None and client.accepts_new_operations(),
            )
        }
    )
    return readiness.proven("audit_writer_readiness")


# --- Durable dedup store -------------------------------------------
#
# Inject-only process-wide store: the server bootstrap calls configure_dedup()
# with its own `[dedup]` table before serving (REQ-001); never configured ->
# `not_configured` start state and the in-process overlay. A store refusal
# (lost / replaced / legacy_or_unverified / schema_mismatch / identity_mismatch)
# is captured as a typed start state for the audit.

_dedup_store: DedupStore | None = None
_dedup_config: DedupStoreConfig | None = None
_dedup_disabled = False
_dedup_start_state: str | None = None
_purge_done = False
_tool_retry_policies: dict[str, str] = {}


def configure_dedup(store_config: DedupStoreConfig) -> None:
    """Open the shared store once from the injected config (bootstrap seam).

    `DedupStoreError` start states propagate: a process whose validated
    `[dedup]` values disagree with the store must not start (REQ-007).
    """
    global _dedup_store, _dedup_config, _dedup_disabled, _dedup_start_state
    _dedup_store = open_dedup_store(store_config)
    _dedup_config = store_config
    _dedup_disabled = False
    _dedup_start_state = None


def configure_tool_retry_policies(entries: Iterable[Mapping[str, Any]]) -> None:
    """Inject this process's declared retry_policy metadata (bootstrap seam).

    Declared `retry_policy` is the retry authority (REQ-005); tools absent
    from the map stay non-retryable (fail-safe, no fallback constant). Entries
    without a name or retry_policy are skipped (non-production tool tables
    only; production validation rejects them).
    """
    global _tool_retry_policies
    _tool_retry_policies = {
        str(entry["name"]): str(entry["retry_policy"])
        for entry in entries
        if entry.get("name") and entry.get("retry_policy")
    }


def _retryable(name: str) -> bool:
    """Declared-policy lookup; a tool with no policy entry is non-retryable."""
    return retry_policy_is_retryable(_tool_retry_policies.get(name))


def _dedup_context() -> tuple[DedupStore | None, DedupStoreConfig | None]:
    """Return the (store, config) pair, or (None, None) when durable dedup is disabled.

    Consumers: the dispatch path and the purge cycle, which need the audit start-state recording.
    """
    global _dedup_disabled, _dedup_start_state
    if _dedup_store is not None and _dedup_config is not None:
        return _dedup_store, _dedup_config
    if _dedup_disabled:
        return None, None
    _dedup_disabled = True
    _dedup_start_state = "not_configured"
    logger.warning(
        "durable dedup store not configured: configure_dedup() was never called; "
        "overlay-only fallback"
    )
    return None, None


def dedup_store_and_config() -> tuple[DedupStore | None, DedupStoreConfig | None]:
    """Return the (store, config) pair for read-only consumers, touching no dispatcher state.

    Used by `health_response.dedup_health_details` to publish the `/health` dedup block under
    D-6. Unlike `_dedup_context()` — the dispatch path's read seam, which records the
    "not_configured" audit start state and warns when nothing is configured — this accessor never
    initializes, mutates, or logs.
    """
    return _dedup_store, _dedup_config


def _purge_once(store: DedupStore, config: DedupStoreConfig) -> None:
    """Run the retention sweep at most once per process."""
    global _purge_done
    if _purge_done:
        return
    _purge_done = True
    try:
        store.purge_expired(config.retention_days)
    except (sqlite3.Error, OSError) as exc:
        logger.warning("dedup retention sweep failed: %s", exc)


def _store_op(store: DedupStore, op: Callable[[], Any], label: str) -> bool:
    """Run one store mutation; a failed write degrades to the overlay, never blocks.

    A ``DedupLeaseConflict`` (zero-row owner-conditional update) means this
    call no longer owns the row: it is surfaced as a warning and the
    dispatcher never re-dispatches on it.
    """
    try:
        op()
        return True
    except DedupLeaseConflict as exc:
        logger.warning("dedup lease conflict (%s): %s", label, exc)
        return False
    except (sqlite3.Error, OSError) as exc:
        logger.warning("dedup store write failed (%s): %s", label, exc)
        return False


def _overlay_lookup(
    key: str,
    name: str,
    args_hash: str,
) -> DispatchResult | None:
    """Degraded-mode overlay read: a live hit, a reuse rejection, or ``None``.

    Without a durable store the overlay is the only record, so the reused-key
    rejection lives here on that path; on the durable path the same rejection
    comes from the acquisition's ``contract_mismatch`` (REQ-001, REQ-007).
    """
    entry = _duplicate_cache.get(key)
    if entry is None:
        return None
    if entry.tool_name == name and entry.args_hash == args_hash:
        if entry.expires_at > _idem_now():
            logger.info(
                "Duplicate tool call detected: %s (key=%s)",
                name,
                key,
            )
            return entry.result
        # Expired: drop it; the degraded decision below reports it.
        _duplicate_cache.pop(key, None)
        return None
    # same key reused with different content -> reject.
    logger.warning(
        "Idempotency key reused with different content: key=%s tool=%s",
        key,
        name,
    )
    return DispatchResult(
        output=(
            f"Idempotency key {key!r} reused with different content for tool {name!r}"
        ),
        is_error=True,
        error_type="idempotency_key_reused",
    )


async def _dispatch_with_heartbeat(
    handler: Callable[[ToolArgs], Awaitable[HandlerResult]],
    args: ToolArgs,
    heartbeat: _LeaseHeartbeat | None,
) -> HandlerResult:
    """Run the handler under the lease heartbeat, then stop it.

    The heartbeat is stopped before this call returns or raises, so no renewal
    transaction races the dispatcher's owner-conditional finalization.
    """
    if heartbeat is None:
        return await handler(args)
    heartbeat.start()
    try:
        return await handler(args)
    finally:
        await heartbeat.stop()


def _normalize_handler_result(
    result: HandlerResult, *, evidence_default: bool
) -> HandlerExecutionResult:
    """Normalize a handler return value to the typed result (REQ-004).

    Plain text and the pair form carry no code and no execution evidence, so they take the
    tool entry's side-effect flag as the evidence value; a handler that records evidence
    returns the typed form, and its value is used unchanged (REQ-008).
    """
    if isinstance(result, HandlerExecutionResult):
        return result
    if isinstance(result, str):
        return HandlerExecutionResult(text=result, side_effect_applied=evidence_default)
    return HandlerExecutionResult(
        text=result[0], outcome=result[1], side_effect_applied=evidence_default
    )


def _failed_row_code(exc: BaseException) -> str:
    """Return the value the failed ledger row records for a handler exception (REQ-012).

    A code the exception carries is resolved through the shared reason-code table, the only place
    that maps a reason code to a vocabulary code, so the dispatcher reads no per-server module and
    the `agent-mcp-config-models` contract stays kept (owner decision on 2026-12-08). An exception
    that carries no code keeps the exception class name, since nothing can be resolved from it,
    and a code the table does not name resolves to the vocabulary's unclassified code.
    """
    code: str | None = getattr(exc, EXCEPTION_CODE_FIELD, None)
    if code is None:
        return type(exc).__name__
    return code_for_reason_code(code)


def _to_call_tool_response(r: DispatchResult) -> CallToolResponse:
    """Convert a DispatchResult into a CallToolResponse."""
    return CallToolResponse(
        result=r.output,
        is_error=r.is_error,
        dedup_state=r.dedup_state,
        execution_mode=r.execution_mode,
        side_effect_applied=r.side_effect_applied,
        write_outcome=r.write_outcome,
        error_type=r.error_type or "",
    )


@dataclass(frozen=True)
class _DedupDecision:
    """Outcome of the single pre-dispatch dedup decision for one call."""

    early: DispatchResult | None
    dedup_state: str
    store: DedupStore | None = None
    owner: str | None = None
    snapshot: dict[str, str] | None = None


_NO_DEDUP = _DedupDecision(None, "")


def _degraded_decision(key: str, name: str, args_hash: str) -> _DedupDecision:
    """Degraded (storeless) decision: the overlay is the only record, and the
    audited asymmetry decides the rest (REQ-007).

    Non-retryable tools fail closed; retryable tools proceed with the audited
    ``store_error`` marker. The typed start state is captured in
    ``_dedup_start_state`` by ``_dedup_context()``. No injected policy entry ->
    non-retryable (fail closed, no fallback constant).

    The gate decision is the derivation's for `dedup_readiness` (AC-6), read through `proven()`;
    the outcome mapping stays as the frozen shellmcp002 Plan defines it, so the refusal shape is
    unchanged and the reported code stays the registry's.
    """
    overlay = _overlay_lookup(key, name, args_hash)
    if overlay is not None:
        return _DedupDecision(overlay, "")
    readiness = derive_readiness(
        {"dedup_readiness": _gate_prerequisite("dedup_readiness", False)}
    )
    if not readiness.proven("dedup_readiness") and not _retryable(name):
        logger.warning(
            "Durable dedup unavailable (start state=%s); call to tool %r refused "
            "(non-retryable)",
            _dedup_start_state or "disabled",
            name,
        )
        return _DedupDecision(
            DispatchResult(
                output=(f"Dedup store unavailable; call to tool {name!r} refused"),
                is_error=True,
                error_type="dedup_store_error",
                dedup_state="store_error",
            ),
            "store_error",
        )
    return _DedupDecision(None, "store_error")


def _acquire_dedup(key: str, name: str, args_hash: str) -> _DedupDecision:
    """Run the one dedup decision a keyed side-effecting call is allowed (REQ-001).

    With a durable store this is the single ``try_acquire_execution`` call through
    ``_dedup_decision``; without one it is the degraded overlay decision. A store
    failure never blocks silently: retryable tools dispatch with the audited
    ``store_error`` marker, non-retryable tools fail closed (Plan Risks).
    """
    store, config = _dedup_context()
    if store is None or config is None:
        return _degraded_decision(key, name, args_hash)
    _purge_once(store, config)
    snapshot = build_execution_snapshot()
    candidate_owner = _new_owner_id()
    retryable = _retryable(name)
    try:
        early, dedup_state = _dedup_decision(
            store,
            config,
            key,
            name,
            args_hash,
            snapshot,
            candidate_owner,
            retryable=retryable,
        )
    except (sqlite3.Error, OSError, DedupStoreError) as exc:
        logger.warning("dedup acquisition failed: %s", exc)
        early = None
        dedup_state = "store_error"
        if not retryable:
            early = DispatchResult(
                output=(f"Dedup store unavailable; call to tool {name!r} refused"),
                is_error=True,
                error_type="dedup_store_error",
                dedup_state="store_error",
            )
    if early is not None:
        return _DedupDecision(early, dedup_state)
    # Only a fresh acquisition or a recovery reacquisition is owner-scoped; the
    # dispatcher finalizes the row it owns and nothing else.
    owner = candidate_owner if dedup_state in _OWNED_STATES else None
    return _DedupDecision(None, dedup_state, store, owner, snapshot)


def _finalize_dedup(
    store: DedupStore | None,
    key: str,
    owner: str | None,
    snapshot: dict[str, str] | None,
    heartbeat: _LeaseHeartbeat | None,
    result: str,
    dedup_state: str,
    outcome: str,
) -> str:
    """Close the ledger row this call owns after the handler returned.

    Returns the dedup_state to report: a lost lease (renewal failed during the
    handler, or a finalization write that matched zero rows) is surfaced as
    ``lease_conflict`` and never re-dispatches the handler (AC-4).

    `outcome` is the terminal write outcome the handler classified, so the persisted row
    and the response report the same value (REQ-012).
    """
    if store is None or owner is None or snapshot is None:
        return dedup_state
    if heartbeat is not None and heartbeat.renewal_lost:
        return "lease_conflict"
    if not _store_op(
        store,
        lambda: store.record_completed(key, snapshot, result, owner, outcome=outcome),
        "record-completed",
    ):
        return "lease_conflict"
    return dedup_state


async def dispatch_tool(
    table: Mapping[str, Callable[[ToolArgs], Awaitable[HandlerResult]]],
    name: str,
    args: ToolArgs,
    context: ExecutionContext | None = None,
) -> DispatchResult:
    """Route a tool call through a dispatch table.

    Returns a DispatchResult with output text and is_error flag.
    Raises for non-ValueError handler exceptions (caller is responsible for
    transport-level handling), and raises `AuditUnavailableError` for a side-effecting
    call when the boundary has no client bound or the bound client cannot be reached
    (AC-2). ValueError from handlers is converted to an error
    result (user-input/validation errors). Unknown tool and empty name return
    error results without raising.

    The execution context carries the logical-call identity; a call with no
    context is built for a programmatic caller. Every side-effecting call needs
    a key: a keyless side-effecting call is refused before the handler runs,
    while a read-only call executes without one.

    The mode on the context decides what the handler call means. A preview runs
    the handler and reports the mode without touching the ledger, the heartbeat,
    or the overlay cache, so a later real execution with the same key is not
    blocked. An applied side-effecting call is deduplicated through the one
    acquisition decision: a matching prior call is served, a reused key with
    different content is rejected, and the branch taken is reported in
    dedup_state. The owner lease is renewed while the handler runs, and a lease
    lost during dispatch is reported as lease_conflict without re-dispatching
    the handler. The in-process overlay cache is read and written only on the
    degraded path where no durable store is available.

    execution_mode reports what actually happened: ``preview`` for a preview,
    ``applied`` when the handler ran, and ``no_op`` for every outcome where the
    handler did not run (replay, dedup refusal, key rejection, unknown tool).
    side_effect_applied is True only for an applied success on a side-effecting
    tool.

    A handler returns text, or a text-plus-outcome pair when it classifies a
    write outcome (filemcp003 REQ-004). The pair is normalized here so the
    outcome reaches DispatchResult and the control-response mapping, while the
    durable row records the text only.
    """
    if not isinstance(name, str) or not name.strip():
        logger.warning("dispatch_tool called with empty tool name")
        return DispatchResult(
            output="Tool name must be a non-empty string",
            is_error=True,
            error_type="invalid_tool_name",
            execution_mode="no_op",
        )

    handler = table.get(name)
    if handler is None:
        logger.warning("Unknown tool requested: %s", name)
        return DispatchResult(
            output=f"Unknown tool: {name}",
            is_error=True,
            error_type="unknown_tool",
            execution_mode="no_op",
        )

    if context is None:
        context = ExecutionContext.for_programmatic_call(name, args)

    side_effecting = _is_side_effecting(name)
    key = context.idempotency_key
    if side_effecting and not key:
        logger.warning(
            "Idempotency key required for side-effecting tool: %s",
            name,
        )
        return DispatchResult(
            output=f"Idempotency key required for tool {name!r}",
            is_error=True,
            error_type="idempotency_key_required",
            execution_mode="no_op",
        )

    # Fail closed at the boundary: an audit-required call cannot run when the bound
    # client cannot append. The typed failure state is reported to the caller instead of
    # a log line, and the handler never runs (REQ-002, AC-2, INV-04). A read-only call is
    # not audit-required, so it is not refused here.
    if side_effecting and not audit_client_available():
        raise AuditUnavailableError(
            f"audit client unavailable for side-effecting tool {name!r}; "
            "the call is refused before the handler runs"
        )

    # A preview never acquires: no lease, no heartbeat, no finalization, no
    # overlay write, so the ledger stays empty and the same key can still run
    # the tool for real afterwards.
    if context.execution_mode == "preview":
        try:
            result = await handler(args)
        except ValueError as e:
            logger.warning("Tool '%s' validation error: %s", name, e)
            return DispatchResult(
                output=f"Validation error: {e}",
                is_error=True,
                error_type="validation_error",
                execution_mode="preview",
            )
        typed = _normalize_handler_result(result, evidence_default=False)
        return DispatchResult(
            output=typed.text,
            is_error=False,
            error_type=typed.code or None,
            execution_mode="preview",
            side_effect_applied=False,
            write_outcome=typed.outcome,
        )

    # Duplicate-check for side-effecting tools. With a durable store the one
    # acquisition is the only decision point and the in-process overlay is
    # neither read nor written; the overlay serves the degraded (storeless) path
    # only.
    args_hash = _normalize_args_hash(args) if side_effecting else ""
    decision = _acquire_dedup(key, name, args_hash) if side_effecting else _NO_DEDUP
    if decision.early is not None:
        return dataclasses.replace(
            decision.early, execution_mode="no_op", side_effect_applied=False
        )
    store = decision.store
    owner = decision.owner
    snapshot_at_start = decision.snapshot
    dedup_state = decision.dedup_state

    heartbeat = (
        _LeaseHeartbeat(store, key, owner)
        if store is not None and owner is not None
        else None
    )
    try:
        handler_result = await _dispatch_with_heartbeat(handler, args, heartbeat)
    except asyncio.CancelledError:
        # Owner-side voluntary interruption signal (dispatcher cancel path):
        # the owned pending row becomes 'interrupted' for the reconciliation
        # path before the cancellation propagates.
        if store is not None and owner is not None:
            _store_op(
                store,
                lambda: store.mark_interrupted(key, owner),
                "mark-interrupted",
            )
        raise
    except ValueError as e:
        logger.warning("Tool '%s' validation error: %s", name, e)
        # error results are never cached, but the durable row must not
        # stay pending: the owner finalizes pending -> failed.
        if store is not None and owner is not None:
            _store_op(
                store,
                lambda: store.record_failed(key, "validation_error", owner),
                "record-failed",
            )
        return DispatchResult(
            output=f"Validation error: {e}",
            is_error=True,
            error_type="validation_error",
            dedup_state=dedup_state,
            execution_mode="applied",
        )
    except Exception as exc:  # noqa: BLE001 -- re-raised unchanged; the only added
        # behavior is closing the durable pending row (pending -> failed) before the
        # exception propagates to the transport-level handler.
        error_class = _failed_row_code(exc)
        if store is not None and owner is not None:
            _store_op(
                store,
                lambda: store.record_failed(key, error_class, owner),
                "record-failed",
            )
        raise
    # All other exceptions (CancelledError aside, RuntimeError, IOError,
    # HTTPException, etc.) propagate to caller.

    # Only the text is recorded in the durable row and the overlay key check; the outcome
    # travels on the constructed result and on the finalize, so normalization does not
    # change the dedup decision (REQ-012).
    typed = _normalize_handler_result(handler_result, evidence_default=side_effecting)
    dedup_state = _finalize_dedup(
        store,
        key,
        owner,
        snapshot_at_start,
        heartbeat,
        typed.text,
        dedup_state,
        typed.outcome,
    )
    dispatched_result = DispatchResult(
        output=typed.text,
        is_error=False,
        error_type=typed.code or None,
        dedup_state=dedup_state,
        execution_mode="applied",
        side_effect_applied=typed.side_effect_applied,
        write_outcome=typed.outcome,
    )
    # Cache only real, successful results, and only on the degraded path: on the
    # durable path the store is the record and a replay is served from it, so
    # the overlay stays empty.
    if side_effecting and store is None:
        _idem_store(key, name, args_hash, dispatched_result, _idem_now())
    return dispatched_result
