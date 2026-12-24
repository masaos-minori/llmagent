"""scripts/mcp_servers/dedup_gate.py — durable-dedup gate of the MCP dispatcher.

Split from mcp_servers.dispatch under plan
plans/20261123-130937_mcpai001_atomic-dedup-state-machine.md (REQ-008): the
typed-acquisition branch mapping, the refusal constructors, the degraded-mode
overlay cache, and the owner-nonce helper live here so the dispatcher stays within
the `scripts/` module-size gate (`tools/check_module_size.py`). The module imports only shared/
and the standard library and never imports mcp_servers.dispatch; the dispatcher
re-exports these names and passes its already-resolved retry permission and its
monotonic clock reading as explicit arguments, keeping the gate policy-agnostic
like the store (Plan D-4).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import secrets
import sqlite3
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal, cast, get_args

from shared.mcp_dedup import DedupLeaseConflict, DedupStore, DedupStoreConfig
from shared.write_outcome import NO_AUTO_RETRY_OUTCOMES, WriteOutcome

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DispatchResult:
    """Typed result from dispatch_tool and the server dispatch helpers.

    Error classification taxonomy (when is_error=True):
    - ``validation_error``: input validation failure (ValueError from handler)
    - ``unknown_tool``: tool name not found in dispatch table
    - ``invalid_tool_name``: tool name is empty or not a string
    - ``idempotency_key_reused``: same key reused with different content
    - ``dedup_in_progress``: a live owner lease already holds this key
    - ``dedup_unreplayable``: terminal/uncertain durable outcome refused
      (reconciliation_required, outcome_unknown, replay_unavailable). A member of
      ``NO_AUTO_RETRY_OUTCOMES`` is refused for every retry class and routed to
      reconciliation instead of replay (REQ-003, AC-4). The value the rule reads is the
      row status when it is a state-shaped member, and the outcome the row recorded
      (``result_code``) when the status is only a state name (REQ-012).
    - ``dedup_store_error``: durable dedup store unavailable for a non-retryable tool
    - ``dispatch_error``: generic dispatch failure (no specific category)
    - ``idempotency_key_required``: side-effecting call without an idempotency key

    ``dedup_state`` carries the durable-dedup branch taken: ``""`` (no dedup
    branch), ``duplicate_hit``, ``replayed``, ``store_error``,
    ``in_progress``, ``reconciliation_required``, ``interrupted``,
    ``outcome_unknown``, ``replay_unavailable``, ``lease_conflict``.

    ``execution_mode`` carries what the call actually did: ``preview`` (the
    handler ran as a preview), ``applied`` (the handler ran for real), ``no_op``
    (the handler did not run: replay, refusal, key rejection, unknown tool), or
    ``""`` when no dispatcher outcome was attached. ``side_effect_applied`` is
    True only for an applied success on a side-effecting tool. Both are written
    by the dispatcher, not derived from ``error_type`` or ``dedup_state``.

    ``write_outcome`` carries the closed write-outcome vocabulary
    (``scripts/shared/write_outcome.py``) reported by the handler, ``""`` when
    no outcome was classified. On a served terminal state it carries the outcome the
    ledger row recorded, so the caller sees the recorded value rather than an empty one
    (REQ-012).
    """

    output: str
    is_error: bool
    error_type: str | None = None
    dedup_state: str = ""
    execution_mode: str = ""
    side_effect_applied: bool = False
    write_outcome: WriteOutcome | Literal[""] = ""

    @property
    def outcome(self) -> str:
        """Return 'error' if is_error, otherwise 'ok'."""
        return "error" if self.is_error else "ok"


# --- Idempotency overlay cache ---------------------------------
#
# The caller (Agent) owns key generation: one UUID per logical call, reused
# across retries of that call. A call without a key is never cached and always
# executes. The cache is keyed so that reusing a key with different content is
# rejected rather than served. Every read and write takes the caller's clock
# reading so the dispatcher's `_idem_now` test seam governs both sides.

_IDEMPOTENCY_CACHE_TTL_SECONDS: float = 3600.0
_IDEMPOTENCY_CACHE_MAX_ENTRIES: int = 1024


@dataclass(frozen=True)
class _CacheEntry:
    tool_name: str
    args_hash: str
    result: DispatchResult
    expires_at: float


_duplicate_cache: OrderedDict[str, _CacheEntry] = OrderedDict()


def _idem_now() -> float:
    """Monotonic time source for TTL. Overridable in tests."""
    return time.monotonic()


def _idem_evict(now: float) -> None:
    """Drop expired entries, then evict oldest-first past the max entry count."""
    for key in [k for k, entry in _duplicate_cache.items() if entry.expires_at <= now]:
        _duplicate_cache.pop(key)
    while len(_duplicate_cache) > _IDEMPOTENCY_CACHE_MAX_ENTRIES:
        _duplicate_cache.popitem(last=False)


def _idem_store(
    key: str, name: str, args_hash: str, result: DispatchResult, now: float
) -> None:
    """Store a successful result with TTL bookkeeping and eviction."""
    _idem_evict(now)
    _duplicate_cache[key] = _CacheEntry(
        tool_name=name,
        args_hash=args_hash,
        result=result,
        expires_at=now + _IDEMPOTENCY_CACHE_TTL_SECONDS,
    )


def _new_owner_id() -> str:
    """Per-call owner nonce; scopes every lease/ finalize write to this call."""
    return secrets.token_hex(16)


def _refusal_interrupted(
    store: DedupStore,
    key: str,
    name: str,
) -> tuple[DispatchResult, str]:
    """Refusal for a `reconciliation_required` row the caller may not reopen.

    The acquisition result carries no row status and `lease_expires_epoch` is
    `None` for every refusal, so the status is read once here through the
    public read-only `get_execution()`: an `interrupted` row is a cancelled side
    effect refused for replay (tag `interrupted`), an expired `pending` row
    keeps today's `reconciliation_required` tag. The read mutates nothing, so
    the row and its history stay exactly as stored (AC-3).
    """
    row = store.get_execution(key)
    state = (
        "interrupted"
        if row is not None and row.status == "interrupted"
        else "reconciliation_required"
    )
    logger.warning(
        "Dedup row (%s) needs reconciliation; call to tool %r refused (recovery "
        "outside the declared retry policy): key=%s",
        state,
        name,
        key,
    )
    return (
        DispatchResult(
            output=(
                f"Interrupted call for idempotency key {key!r} needs "
                f"reconciliation before retry for tool {name!r} "
                "(non-retryable)"
            ),
            is_error=True,
            error_type="dedup_unreplayable",
            dedup_state=state,
        ),
        state,
    )


# The vocabulary members a recorded `result_code` can hold as an outcome. `audit_store.events`
# carries the same set (`WRITE_OUTCOME_VALUES`), and this module cannot import that layer, so the
# members are read from the type this module already imports.
WRITE_OUTCOME_MEMBERS: frozenset[str] = frozenset(get_args(WriteOutcome))


def _persisted_outcome(store: DedupStore, key: str) -> WriteOutcome | Literal[""]:
    """Read the outcome the ledger row recorded for one key (`result_code`, REQ-012).

    The acquisition result carries the row status only, and a completed row keeps a state name even
    when it recorded an outcome, so the outcome-shaped members of the no-auto-retry set are visible
    only through this read. A `failed` row records the error class in the same column, so only a
    vocabulary member is reported as an outcome. The read mutates nothing (AC-3).
    """
    row = store.get_execution(key)
    code = row.result_code if row is not None else ""
    if code in WRITE_OUTCOME_MEMBERS:
        return cast(WriteOutcome, code)
    return ""


def _no_auto_retry_refusal(
    store: DedupStore,
    key: str,
    name: str,
    value: str,
    attempt_number: int,
    *,
    attempt_cap: bool,
) -> tuple[DispatchResult, str]:
    """Refusal for a row whose recorded value is a member of the no-auto-retry set (REQ-007, AC-4).

    `value` is the value the rule read: the row status for a state-shaped member, the persisted
    outcome for a completed row that recorded one. `retryable` cannot authorize a replay here, so
    the call is routed to reconciliation and the stored row is not mutated (AC-3). The code is the
    gate's own decision and stays `dedup_unreplayable`, a member of the closed vocabulary in
    `scripts/shared/error_codes.py` (REQ-009).
    """
    logger.warning(
        "Dedup outcome %s is never retried automatically (attempt %d of %d); "
        "call to tool %r refused and routed to reconciliation: key=%s",
        value,
        attempt_number,
        store.max_attempts,
        name,
        key,
    )
    if attempt_cap:
        output = (
            f"Outcome {value} for idempotency key {key!r} (attempt "
            f"cap reached) is never retried automatically; call to tool "
            f"{name!r} refused and needs reconciliation before retry"
        )
    else:
        output = (
            f"Outcome {value} recorded for idempotency key {key!r} is never "
            f"retried automatically; call to tool {name!r} refused and needs "
            f"reconciliation before retry"
        )
    return (
        DispatchResult(
            output=output,
            is_error=True,
            error_type="dedup_unreplayable",
            dedup_state="reconciliation_required",
        ),
        "reconciliation_required",
    )


def _reused_key_refusal(key: str, name: str) -> DispatchResult:
    """Refuse a key reused with different content; durable rows honor the same rule."""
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


def _in_progress_refusal(key: str, name: str) -> DispatchResult:
    """Refuse a call whose key another attempt still holds."""
    logger.warning(
        "Tool call already in progress for idempotency key: key=%s tool=%s",
        key,
        name,
    )
    return DispatchResult(
        output=(
            f"Call for idempotency key {key!r} is already in progress for tool {name!r}"
        ),
        is_error=True,
        error_type="dedup_in_progress",
        dedup_state="in_progress",
    )


def _terminal_refusal(key: str, name: str, attempt_number: int) -> DispatchResult:
    """Refuse replay of terminal evidence.

    The row completed with a snapshot mismatch or a truncated payload, or failed.
    It is refused in every retry class; the force-reset path is gone (mcpdl002 D-5).
    """
    logger.warning(
        "Terminal dedup row refuses replay: key=%s tool=%s attempt=%d",
        key,
        name,
        attempt_number,
    )
    return DispatchResult(
        output=(
            f"Prior call for idempotency key {key!r} is terminal (completed "
            f"with a different execution snapshot, or failed); replay refused "
            f"for tool {name!r}"
        ),
        is_error=True,
        error_type="dedup_unreplayable",
        dedup_state="replay_unavailable",
    )


def _dedup_decision(
    store: DedupStore,
    config: DedupStoreConfig,
    key: str,
    name: str,
    args_hash: str,
    snapshot: dict[str, str],
    owner_id: str,
    *,
    retryable: bool,
) -> tuple[DispatchResult | None, str]:
    """One typed acquisition plus start-state mapping (Plan D-5/D-7).

    Returns ``(early_result, dedup_state)``: a non-None early_result is the
    final DispatchResult (refusal or cached replay); None means "dispatch the
    handler" carrying the reported dedup_state. ``replayed`` marks the
    retryable reconciliation reacquisition; both it and a fresh acquisition are
    owner-scoped (dedup_state in _OWNED_STATES), every other branch is not.
    ``retryable`` is the dispatcher's already-resolved declared policy: the gate
    never reads the tool-policy map (D-4). A persisted outcome that is a member of
    the no-auto-retry set takes precedence over the state transition, so it is read
    after the acquisition and before any replay is served (REQ-012).
    """
    acq = store.try_acquire_execution(
        key,
        name,
        args_hash,
        snapshot,
        owner_id,
        allow_interrupted_recovery=retryable,
    )
    if acq.status == "acquired":
        return None, ""
    if acq.status == "contract_mismatch":
        return _reused_key_refusal(key, name), ""
    persisted = _persisted_outcome(store, key)
    if persisted in NO_AUTO_RETRY_OUTCOMES:
        # REQ-012 precedence: the outcome the row recorded is checked before any state
        # transition can serve a replay, because a completed row keeps a state name and
        # the store alone cannot see the recorded outcome. The row is not mutated (AC-3).
        return _no_auto_retry_refusal(
            store, key, name, persisted, acq.attempt_number, attempt_cap=False
        )
    if acq.status == "replay_completed":
        served = DispatchResult(
            output=str(acq.result),
            is_error=False,
            dedup_state="duplicate_hit",
            write_outcome=persisted,
        )
        logger.info(
            "Duplicate tool call served from durable store: %s (key=%s)", name, key
        )
        return served, "duplicate_hit"
    if acq.status == "in_progress":
        return _in_progress_refusal(key, name), "in_progress"
    if acq.status == "reconciliation_required":
        if retryable:
            # Canonical replay for retryable tools: reconcile the expired lease
            # (pending -> interrupted + history), then one reacquisition.
            store.reconcile_execution(key)
            acq = store.try_acquire_execution(
                key,
                name,
                args_hash,
                snapshot,
                owner_id,
                allow_interrupted_recovery=True,
            )
            if acq.status == "acquired":
                return None, "replayed"
        else:
            return _refusal_interrupted(store, key, name)
    if acq.status in NO_AUTO_RETRY_OUTCOMES:
        # Outcome-based rule (REQ-003, AC-4): a member of the no-auto-retry set
        # is refused for every retry class, so `retryable` cannot authorize a
        # replay here; the call is routed to reconciliation and the stored row
        # is not mutated (AC-3). The value here is the state-shaped member itself.
        return _no_auto_retry_refusal(
            store, key, name, acq.status, acq.attempt_number, attempt_cap=True
        )
    return _terminal_refusal(key, name, acq.attempt_number), "replay_unavailable"


# dedup_state values whose dispatch is owner-scoped (the row was acquired by
# this call's owner_id and must be finalized by it).
_OWNED_STATES: frozenset[str] = frozenset({"", "replayed"})


class _LeaseHeartbeat:
    """Keeps the owner lease alive while the handler runs (Plan D-3, REQ-003).

    An asyncio task renews every ``store.lease_seconds / 2`` through the store's
    owner-conditional ``renew_lease()``: a renewal attempt only succeeds while
    this call still owns the row, so a lost lease surfaces as
    ``DedupLeaseConflict`` instead of silently handing the key to another
    caller. Either renewal failure sets ``renewal_lost`` and stops the loop; the
    dispatcher reads the flag at finalization and never re-dispatches (AC-4).
    Store writes stay inside the event loop, as short ``BEGIN IMMEDIATE``
    transactions under the store's own lock.
    """

    def __init__(self, store: DedupStore, key: str, owner_id: str) -> None:
        self._store = store
        self._key = key
        self._owner_id = owner_id
        self.renewal_lost = False
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        """Schedule the renewal loop. Idempotent."""
        if self._task is not None:
            return
        self._task = asyncio.create_task(self._renew_during_dispatch())

    async def stop(self) -> None:
        """Cancel the loop and await it so no renewal races finalization."""
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _renew_during_dispatch(self) -> None:
        interval = self._store.lease_seconds / 2
        while True:
            await asyncio.sleep(interval)
            try:
                self._store.renew_lease(self._key, self._owner_id)
            except DedupLeaseConflict as exc:
                logger.warning(
                    "dedup lease expired during dispatch (key=%s owner=%s): %s",
                    self._key,
                    self._owner_id,
                    exc,
                )
                self.renewal_lost = True
                return
            except (sqlite3.Error, OSError) as exc:
                logger.warning(
                    "dedup lease renewal failed (key=%s): %s", self._key, exc
                )
                self.renewal_lost = True
                return
