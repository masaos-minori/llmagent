"""tests/mcp_servers/test_dedup_gate.py

Same-named companion module for scripts/mcp_servers/dedup_gate.py (testgap001
REQ-001): it imports the gate module directly and pins its public boundary — the
typed acquisition branch mapping in `_dedup_decision`, the refusal constructors,
the overlay-cache bookkeeping, the owner nonce, and the lease heartbeat — so a
rename or a local behavior change is caught at the module itself, not only
through `tests/mcp_servers/test_mcp_dispatch.py`.

Contract basis (docs/22_mcp/mcp_03_01_dispatch-and-routing.md, outcome-based
routing): a recorded outcome that is a member of NO_AUTO_RETRY_OUTCOMES is
refused for every retry class and routed to reconciliation without mutating the
stored row (REQ-003, REQ-012); terminal evidence is refused in every retry class
(replay_unavailable); a live owner lease refuses concurrent acquisition
(in_progress). The pinned branches cite those requirement numbers.

All store access is on tmp_path SQLite files; /opt/llm/db/ is never touched.
"""

from __future__ import annotations

import asyncio
import dataclasses
import sqlite3
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from mcp_servers.dedup_gate import (
    _IDEMPOTENCY_CACHE_MAX_ENTRIES,
    _IDEMPOTENCY_CACHE_TTL_SECONDS,
    _OWNED_STATES,
    WRITE_OUTCOME_MEMBERS,
    DispatchResult,
    _CacheEntry,
    _dedup_decision,
    _duplicate_cache,
    _idem_evict,
    _idem_now,
    _idem_store,
    _in_progress_refusal,
    _LeaseHeartbeat,
    _new_owner_id,
    _no_auto_retry_refusal,
    _persisted_outcome,
    _refusal_interrupted,
    _reused_key_refusal,
    _terminal_refusal,
)
from shared.mcp_dedup import DedupStore, DedupStoreConfig

_KEY = "gate-key-1"
_TOOL = "demo_tool"
_ARGS_HASH = "a" * 64
# snapshots_equal requires every COMPONENT_KEYS entry on both sides, so the
# pinned replay case carries a full execution snapshot.
_SNAPSHOT = {
    "deployed_rev": "r1",
    "git_sha": "s1",
    "config_hash": "c1",
    "schema_versions": "v1",
    "dedup": "d1",
    "mdq_schema": "m1",
}


@pytest.fixture
def store(tmp_path) -> Iterator[DedupStore]:
    """A real gate-visible store on a fresh tmp_path directory, closed after the test."""
    db_dir = tmp_path / "store"
    db_dir.mkdir()
    st = DedupStore(str(db_dir / "dedup.sqlite"), lease_seconds=1, max_attempts=3)
    yield st
    st.close()


def _acquire(st: DedupStore, key: str = _KEY, *, owner: str = "owner-1") -> str:
    return st.try_acquire_execution(key, _TOOL, _ARGS_HASH, _SNAPSHOT, owner).status


def _decision(
    st: DedupStore,
    *,
    key: str = _KEY,
    owner: str = "owner-1",
    retryable: bool,
    args_hash: str = _ARGS_HASH,
    snapshot: dict[str, str] | None = None,
):
    config = DedupStoreConfig(db_path=str(st.db_path))
    return _dedup_decision(
        st,
        config,
        key,
        _TOOL,
        args_hash,
        dict(snapshot or _SNAPSHOT),
        owner,
        retryable=retryable,
    )


class TestDispatchResult:
    """The public result record and its `outcome` property."""

    def test_defaults_are_a_non_error_open_record(self) -> None:
        res = DispatchResult(output="ok", is_error=False)
        assert res.output == "ok"
        assert res.error_type is None
        assert res.dedup_state == ""
        assert res.execution_mode == ""
        assert res.side_effect_applied is False
        assert res.write_outcome == ""
        assert res.outcome == "ok"

    def test_error_flag_flips_outcome(self) -> None:
        res = DispatchResult(output="bad", is_error=True, error_type="dispatch_error")
        assert res.outcome == "error"

    def test_record_is_frozen(self) -> None:
        res = DispatchResult(output="ok", is_error=False)
        with pytest.raises(dataclasses.FrozenInstanceError):
            res.is_error = True  # type: ignore[misc]  # — the assignment is the frozen-DTO behavior under test


class TestOverlayCache:
    """The degraded-mode overlay cache constants and bookkeeping."""

    def test_cache_constants(self) -> None:
        assert _IDEMPOTENCY_CACHE_TTL_SECONDS == 3600.0
        assert _IDEMPOTENCY_CACHE_MAX_ENTRIES == 1024

    def test_store_then_hit_carries_result_and_expiry(self) -> None:
        now = 1000.0
        result = DispatchResult(output="served", is_error=False)
        _idem_store("k1", _TOOL, _ARGS_HASH, result, now)
        entry = _duplicate_cache["k1"]
        assert isinstance(entry, _CacheEntry)
        assert entry.tool_name == _TOOL
        assert entry.args_hash == _ARGS_HASH
        assert entry.result is result
        assert entry.expires_at == now + _IDEMPOTENCY_CACHE_TTL_SECONDS
        _duplicate_cache.pop("k1")

    def test_evict_drops_expired_and_evicts_oldest_past_max(self) -> None:
        _duplicate_cache.clear()
        _idem_store("old", _TOOL, _ARGS_HASH, DispatchResult("x", False), 10.0)
        expired_now = 10.0 + _IDEMPOTENCY_CACHE_TTL_SECONDS + 1.0
        _idem_evict(expired_now)
        assert "old" not in _duplicate_cache
        # Measured bound: `_idem_store` evicts before inserting, so under
        # continuous stores at a live timestamp the cache holds MAX+1 entries
        # and the oldest is dropped FIFO — the declared MAX is an eviction
        # trigger, not an inclusive ceiling.
        future = expired_now + 1.0
        for i in range(_IDEMPOTENCY_CACHE_MAX_ENTRIES + 1):
            _idem_store(f"k{i}", _TOOL, _ARGS_HASH, DispatchResult("x", False), future)
        assert len(_duplicate_cache) == _IDEMPOTENCY_CACHE_MAX_ENTRIES + 1
        assert "k0" in _duplicate_cache
        _idem_store("k1025", _TOOL, _ARGS_HASH, DispatchResult("x", False), future)
        assert len(_duplicate_cache) == _IDEMPOTENCY_CACHE_MAX_ENTRIES + 1
        assert "k0" not in _duplicate_cache
        assert next(iter(_duplicate_cache)) == "k1"
        _duplicate_cache.clear()

    def test_idem_now_is_monotonic_clock(self) -> None:
        assert _idem_now() == pytest.approx(time.monotonic(), abs=1.0)


class TestOwnerNonce:
    """Per-call owner nonce shape (REQ: every lease write is owner-scoped)."""

    def test_owner_id_is_32_lowercase_hex_and_unique(self) -> None:
        first = _new_owner_id()
        second = _new_owner_id()
        assert len(first) == 32
        assert all(c in "0123456789abcdef" for c in first)
        assert first != second


class TestRefusalConstructors:
    """Each refusal constructor pins its code, dedup_state tag, and wording."""

    def test_reused_key_refusal(self) -> None:
        res = _reused_key_refusal(_KEY, _TOOL)
        assert res.is_error is True
        assert res.error_type == "idempotency_key_reused"
        assert res.dedup_state == ""
        assert _KEY in res.output and _TOOL in res.output

    def test_in_progress_refusal(self) -> None:
        res = _in_progress_refusal(_KEY, _TOOL)
        assert res.is_error is True
        assert res.error_type == "dedup_in_progress"
        assert res.dedup_state == "in_progress"

    def test_terminal_refusal(self) -> None:
        res = _terminal_refusal(_KEY, _TOOL, attempt_number=2)
        assert res.is_error is True
        assert res.error_type == "dedup_unreplayable"
        assert res.dedup_state == "replay_unavailable"
        assert "terminal" in res.output

    def test_refusal_interrupted_tags_interrupted_row(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.mark_interrupted(_KEY, "owner-1")
        res, state = _refusal_interrupted(store, _KEY, _TOOL)
        assert state == "interrupted"
        assert res.dedup_state == "interrupted"
        assert res.error_type == "dedup_unreplayable"

    def test_refusal_interrupted_tags_expired_pending_as_reconciliation(
        self, store
    ) -> None:
        assert _acquire(store) == "acquired"
        res, state = _refusal_interrupted(store, _KEY, _TOOL)
        assert state == "reconciliation_required"
        assert res.dedup_state == "reconciliation_required"

    def test_no_auto_retry_refusal_both_output_variants(self, store) -> None:
        res, state = _no_auto_retry_refusal(
            store, _KEY, _TOOL, "outcome_unknown", 2, attempt_cap=True
        )
        assert state == "reconciliation_required"
        assert res.error_type == "dedup_unreplayable"
        assert res.dedup_state == "reconciliation_required"
        assert "attempt cap reached" in res.output
        res2, _ = _no_auto_retry_refusal(
            store, _KEY, _TOOL, "outcome_unknown", 2, attempt_cap=False
        )
        assert "recorded for idempotency key" in res2.output
        assert "attempt cap" not in res2.output


class TestPersistedOutcome:
    """REQ-012: only a vocabulary member in `result_code` reads as an outcome."""

    def test_members_are_exactly_the_closed_write_outcome_set(self) -> None:
        assert WRITE_OUTCOME_MEMBERS == frozenset(
            {
                "applied",
                "applied_audit_failed",
                "confirmed_not_applied",
                "outcome_unknown",
                "partially_applied",
                "termination_unconfirmed",
            }
        )

    def test_completed_row_result_code_is_read(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.record_completed(
            _KEY, _SNAPSHOT, "done", "owner-1", outcome="applied_audit_failed"
        )
        assert _persisted_outcome(store, _KEY) == "applied_audit_failed"

    def test_failed_row_error_class_is_not_an_outcome(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.record_failed(_KEY, "handler_failed", "owner-1")
        assert _persisted_outcome(store, _KEY) == ""

    def test_missing_key_reads_empty(self, store) -> None:
        assert _persisted_outcome(store, "absent-key") == ""


class TestDedupDecisionBranches:
    """One pinned case per start-state branch of `_dedup_decision` (Plan D-5/D-7)."""

    def test_fresh_acquisition_dispatches(self, store) -> None:
        early, state = _decision(store, retryable=False)
        assert early is None
        assert state == ""

    def test_contract_mismatch_refuses_reused_key(self, store) -> None:
        assert _acquire(store) == "acquired"
        early, state = _decision(store, retryable=False, args_hash="b" * 64)
        assert early is not None
        assert early.error_type == "idempotency_key_reused"
        assert state == ""

    def test_completed_whole_snapshot_serves_replay(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.record_completed(_KEY, _SNAPSHOT, "done", "owner-1")
        early, state = _decision(store, retryable=False)
        assert early is not None
        assert early.is_error is False
        assert early.dedup_state == "duplicate_hit"
        assert early.output == "done"
        assert state == "duplicate_hit"

    def test_live_lease_refuses_in_progress(self, store) -> None:
        assert _acquire(store, owner="owner-1") == "acquired"
        early, state = _decision(store, owner="owner-2", retryable=True)
        assert early is not None
        assert early.error_type == "dedup_in_progress"
        assert state == "in_progress"

    def test_persisted_no_auto_retry_outcome_beats_replay(self, store) -> None:
        # REQ-012 precedence: a completed row whose recorded outcome is in the
        # no-auto-retry set is refused instead of served as a duplicate replay.
        assert _acquire(store) == "acquired"
        store.record_completed(
            _KEY, _SNAPSHOT, "done", "owner-1", outcome="partially_applied"
        )
        early, state = _decision(store, retryable=True)
        assert early is not None
        assert early.error_type == "dedup_unreplayable"
        assert early.dedup_state == "reconciliation_required"
        assert state == "reconciliation_required"
        assert "never retried automatically" in early.output

    def test_expired_lease_retryable_reconciles_then_replays(self, store) -> None:
        assert _acquire(store) == "acquired"
        time.sleep(1.1)
        early, state = _decision(store, retryable=True)
        assert early is None
        assert state == "replayed"
        row = store.get_execution(_KEY)
        assert row is not None
        assert row.status == "pending"
        assert row.attempt_number == 2

    def test_expired_lease_not_retryable_refuses(self, store) -> None:
        assert _acquire(store) == "acquired"
        time.sleep(1.1)
        early, state = _decision(store, retryable=False)
        assert early is not None
        assert early.error_type == "dedup_unreplayable"
        assert state == "reconciliation_required"

    def test_state_shaped_outcome_at_attempt_cap_refuses(self, store) -> None:
        # max_attempts=1: an expired pending row classifies as outcome_unknown,
        # a NO_AUTO_RETRY member, refused for every retry class (REQ-003, AC-4).
        cap_dir = Path(store.db_path).parent.parent / "cap"
        cap_dir.mkdir()
        st = DedupStore(str(cap_dir / "cap.sqlite"), lease_seconds=1, max_attempts=1)
        try:
            assert _acquire(st) == "acquired"
            time.sleep(1.1)
            early, state = _decision(st, retryable=True)
            assert early is not None
            assert early.error_type == "dedup_unreplayable"
            assert early.dedup_state == "reconciliation_required"
            assert state == "reconciliation_required"
            assert "attempt cap reached" in early.output
        finally:
            st.close()

    def test_failed_row_refuses_terminal_replay(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.record_failed(_KEY, "handler_failed", "owner-1")
        early, state = _decision(store, retryable=True)
        assert early is not None
        assert early.error_type == "dedup_unreplayable"
        assert early.dedup_state == "replay_unavailable"
        assert state == "replay_unavailable"

    def test_interrupted_row_interrupted_tag_when_not_retryable(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.mark_interrupted(_KEY, "owner-1")
        early, state = _decision(store, retryable=False)
        assert early is not None
        assert early.dedup_state == "interrupted"
        assert state == "interrupted"

    def test_interrupted_row_retryable_reopens_via_acquisition(self, store) -> None:
        # Measured: only an expired `pending` row takes the gate's
        # reconcile-then-reacquire path (`replayed`); a voluntarily interrupted
        # row is reopened by the claim recovery inside the acquisition itself,
        # so the gate maps it to the fresh-acquisition state "".
        assert _acquire(store) == "acquired"
        store.mark_interrupted(_KEY, "owner-1")
        early, state = _decision(store, retryable=True)
        assert early is None
        assert state == ""


class TestOwnedStatesAndHeartbeat:
    """Owner-scope vocabulary and the lease heartbeat conflict path."""

    def test_owned_states_are_fresh_and_replayed(self) -> None:
        assert _OWNED_STATES == frozenset({"", "replayed"})

    async def test_heartbeat_marks_renewal_lost_on_lease_conflict(self, store) -> None:
        assert _acquire(store) == "acquired"
        store.mark_interrupted(_KEY, "owner-1")
        heartbeat = _LeaseHeartbeat(store, _KEY, "owner-1")
        heartbeat.start()
        heartbeat.start()  # idempotent
        # The heartbeat renews every lease_seconds/2; wait past that window so
        # the first renewal attempt runs against the non-owned row.
        await asyncio.sleep(store.lease_seconds)
        await heartbeat.stop()
        assert heartbeat.renewal_lost is True
        await heartbeat.stop()  # stop is idempotent

    async def test_heartbeat_marks_renewal_lost_on_store_error(
        self, store, monkeypatch
    ) -> None:
        # The store-error branch of the renewal loop: a sqlite failure is not
        # retried — it flags the loss and ends the loop (same contract as conflict).
        assert _acquire(store) == "acquired"

        def _broken_renew(key: str, owner_id: str) -> float:
            raise sqlite3.OperationalError("forced disk I/O failure on renewal")

        monkeypatch.setattr(store, "renew_lease", _broken_renew)
        heartbeat = _LeaseHeartbeat(store, _KEY, "owner-1")
        heartbeat.start()
        await asyncio.sleep(store.lease_seconds)
        await heartbeat.stop()
        assert heartbeat.renewal_lost is True
