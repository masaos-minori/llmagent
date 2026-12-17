"""
tests/audit_store/test_retention.py
Unit tests for audit_store/retention.py (implementation procedure 9).

Covers: prefix-only deletion from the anchor, the first-match stop at a protected row, the
batch bound counted across the run, holds with `all` and `stream:<stream_id>`, an intent with no
completion, `outcome_unknown`, the anchor and counters written in one transaction, the append
order after commit, the emitted event's detail keys, and the hold write path: create, the
duplicate refusal, release, and the release letting the next run delete, and the run
restricted to the one stream the request names (REQ-003, REQ-008; AC-3, AC-4).

The module hands the event to the caller's append callable; the identity fields are stamped by
the runtime path, not by this module, so the callable here records what it receives instead of
inserting a row. The retained assertions therefore read only the rows the purge left behind.
"""

from __future__ import annotations

import time

import pytest
from audit_store import retention as mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore

STREAM = "instance-a"
NOW = time.time()
OLD = NOW - 400 * 86400.0
CUTOFF_DAYS = 365
BATCH_ROWS = 1000

PLACEHOLDER_HASH = "0" * 64
_PINNED_STAMP = "2026-12-07T00:00:00Z"
EMITTED: list[AuditEvent] = []


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events between tests so each run reports only its own batch."""
    EMITTED.clear()


def _record(event: AuditEvent) -> str:
    """Stand in for the runtime append path: record the event, return its hash."""
    EMITTED.append(event)
    return PLACEHOLDER_HASH


def _event(
    event_seq: int,
    *,
    stream_id: str = STREAM,
    event_type: str = "tool_exec",
    outcome: str = "ok",
    write_outcome: str = "",
    occurred_at: float = OLD,
    idempotency_key_hash: str = "",
    operation_id: str = "",
) -> AuditEvent:
    """Build a minimal valid event with the given fields."""
    return AuditEvent(
        event_id=f"{stream_id}-{event_seq}",
        event_type=event_type,
        occurred_at=occurred_at,
        service="agent",
        service_instance_id=stream_id,
        stream_id=stream_id,
        event_seq=event_seq,
        source="test",
        actor_type="service",
        actor_id_hash="a" * 64,
        outcome=outcome,
        write_outcome=write_outcome,
        idempotency_key_hash=idempotency_key_hash,
        operation_id=operation_id,
    )


def _append(store: store_mod.AuditStore, event: AuditEvent) -> str:
    """Append one row and return its stored record_hash."""
    return store.append(event)


def _anchor(maintenance: MaintenanceStore, stream_id: str) -> tuple[int, str] | None:
    """Read one stream's anchor row."""
    row = maintenance.connection.execute(
        "SELECT anchor_seq, anchor_record_hash FROM audit_retention_anchors WHERE stream_id = ?",
        (stream_id,),
    ).fetchone()
    return None if row is None else (int(row[0]), str(row[1]))


def _state(maintenance: MaintenanceStore) -> tuple[int, int, int]:
    """Read the cumulative counters."""
    row = maintenance.connection.execute(
        "SELECT rows_deleted, rows_blocked, batches_failed FROM audit_retention_state WHERE id = 1"
    ).fetchone()
    assert row is not None
    return (int(row[0]), int(row[1]), int(row[2]))


def _retained(maintenance: MaintenanceStore, stream_id: str) -> list[int]:
    """Event sequences still present for one stream."""
    rows = maintenance.connection.execute(
        "SELECT event_seq FROM audit_events WHERE stream_id = ? ORDER BY event_seq",
        (stream_id,),
    ).fetchall()
    return [int(row[0]) for row in rows]


class TestPrefixRule:
    def test_deletes_only_the_contiguous_prefix_and_records_the_anchor(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        hashes: dict[int, str] = {}
        try:
            for seq in range(1, 6):
                hashes[seq] = _append(runtime, _event(seq))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert [
                (r.stream_id, r.deleted, r.blocked, r.batches) for r in results
            ] == [(STREAM, 5, 0, 1)]
            # The anchor is the last deleted row, with the hash the store assigned it.
            assert _anchor(maintenance, STREAM) == (5, hashes[5])
            assert _retained(maintenance, STREAM) == []
        finally:
            runtime.close()
            maintenance.close()

    def test_a_stream_without_an_anchor_starts_at_sequence_one(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            assert _anchor(maintenance, STREAM) is None
            mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            anchor = _anchor(maintenance, STREAM)
            assert anchor is not None
            assert anchor[0] == 1
        finally:
            runtime.close()
            maintenance.close()

    def test_a_row_inside_the_window_is_not_deleted(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            _append(runtime, _event(2, occurred_at=NOW))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=1,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert results[0].deleted == 1
            assert _retained(maintenance, STREAM) == [2]
        finally:
            runtime.close()
            maintenance.close()


class TestProtectedRows:
    def test_stop_is_first_match_so_an_interior_protected_row_freezes_the_prefix(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for seq in (1, 2):
                _append(runtime, _event(seq))
            _append(runtime, _event(3, outcome="allowed", idempotency_key_hash="k3"))
            _append(runtime, _event(4, idempotency_key_hash="k4"))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            # Row 3 is an intent with no completion, so rows 3 and 4 survive.
            assert results[0].deleted == 2
            assert results[0].blocked == 1
            assert _retained(maintenance, STREAM) == [3, 4]
            anchor = _anchor(maintenance, STREAM)
            assert anchor is not None
            assert anchor[0] == 2
        finally:
            runtime.close()
            maintenance.close()

    def test_an_intent_with_a_completion_in_the_same_stream_is_deleted(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for seq in (1, 2, 3):
                _append(runtime, _event(seq))
            _append(runtime, _event(4, outcome="allowed", idempotency_key_hash="k4"))
            _append(runtime, _event(5, idempotency_key_hash="k4"))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert results[0].deleted == 5
            assert results[0].blocked == 0
        finally:
            runtime.close()
            maintenance.close()

    def test_join_falls_back_to_operation_id_when_the_hash_is_empty(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1, outcome="allowed", operation_id="op-1"))
            _append(runtime, _event(2, outcome="error", operation_id="op-1"))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert results[0].deleted == 2
            assert results[0].blocked == 0
        finally:
            runtime.close()
            maintenance.close()

    def test_an_outcome_unknown_row_stops_the_batch(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            _append(runtime, _event(2, write_outcome="outcome_unknown"))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert results[0].deleted == 1
            assert results[0].blocked == 1
            assert _retained(maintenance, STREAM) == [2]
        finally:
            runtime.close()
            maintenance.close()

    def test_a_hold_with_all_protects_every_stream(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                _append(runtime, _event(1, stream_id=stream))
            maintenance.connection.execute(
                "INSERT INTO audit_legal_holds (hold_id, created_at, scope) VALUES (?, ?, ?)",
                ("h1", "2026-12-07T00:00:00Z", "all"),
            )
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert [(r.stream_id, r.deleted, r.blocked) for r in results] == [
                ("s1", 0, 1),
                ("s2", 0, 1),
            ]
            assert _anchor(maintenance, "s1") is None
        finally:
            runtime.close()
            maintenance.close()

    def test_a_hold_for_one_stream_protects_only_that_stream(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                _append(runtime, _event(1, stream_id=stream))
            maintenance.connection.execute(
                "INSERT INTO audit_legal_holds (hold_id, created_at, scope) VALUES (?, ?, ?)",
                ("h1", "2026-12-07T00:00:00Z", "stream:s1"),
            )
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert [(r.stream_id, r.deleted, r.blocked) for r in results] == [
                ("s1", 0, 1),
                ("s2", 1, 0),
            ]
        finally:
            runtime.close()
            maintenance.close()


class TestBatchBound:
    def test_bound_counts_rows_in_total_across_the_run(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2", "s3"):
                for seq in (1, 2, 3, 4, 5):
                    _append(runtime, _event(seq, stream_id=stream))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=4,
                run_id="run-1",
                now=NOW,
            )
            assert sum(r.deleted for r in results) == 4
            # The bound is reached inside the first stream, so the later streams never run.
            assert [r.stream_id for r in results] == ["s1"]
            assert results[0].deleted == 4
            assert len(_retained(maintenance, "s3")) == 5
        finally:
            runtime.close()
            maintenance.close()

    def test_the_bound_is_counted_across_runs_not_per_stream(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                for seq in (1, 2, 3):
                    _append(runtime, _event(seq, stream_id=stream))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=4,
                run_id="run-1",
                now=NOW,
            )
            # The bound is reached inside the second stream, so the run stops there.
            assert [(r.stream_id, r.deleted) for r in results] == [("s1", 3), ("s2", 1)]
            assert len(EMITTED) == 2
        finally:
            runtime.close()
            maintenance.close()


class TestCountersAndEvent:
    def test_counters_are_written_in_the_same_transaction_as_the_deletes(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                for seq in (1, 2):
                    _append(runtime, _event(seq, stream_id=stream))
            maintenance.connection.execute(
                "INSERT INTO audit_legal_holds (hold_id, created_at, scope) VALUES (?, ?, ?)",
                ("h1", "2026-12-07T00:00:00Z", "stream:s2"),
            )
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert [r.deleted for r in results] == [2, 0]
            assert [r.blocked for r in results] == [0, 1]
            # The counters are the cumulative totals for the run.
            assert _state(maintenance) == (2, 1, 0)
        finally:
            runtime.close()
            maintenance.close()

    def test_counters_accumulate_across_runs(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert _state(maintenance) == (1, 0, 0)
            _append(runtime, _event(2))
            mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-2",
                now=NOW,
            )
            assert _state(maintenance) == (2, 0, 0)
        finally:
            runtime.close()
            maintenance.close()

    def test_emitted_event_uses_the_registered_detail_keys(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert len(EMITTED) == 1
            event = EMITTED[0]
            assert event.event_type == "retention_purged"
            assert event.source == mod.SOURCE
            # The identity fields are the append path's, so the module stamps none of them.
            assert event.stream_id == ""
            assert event.actor_type == ""
            assert set(event.details_json) == {
                "run_id",
                "stream_id",
                "rows_deleted",
                "rows_blocked",
                "batches_run",
            }
            assert event.details_json["stream_id"] == STREAM
            assert event.details_json["rows_deleted"] == "1"
            assert event.details_json["rows_blocked"] == "0"
            assert event.details_json["batches_run"] == "1"
        finally:
            runtime.close()
            maintenance.close()

    def test_event_is_handed_over_after_the_batch_commits(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            hash_of_first = _append(runtime, _event(1))
            seen_state: list[tuple[int, int, int]] = []
            seen_anchor: list[tuple[int, str] | None] = []

            def append(event: AuditEvent) -> str:
                # At hand-over the anchor and the counters are already committed.
                seen_state.append(_state(maintenance))
                seen_anchor.append(_anchor(maintenance, STREAM))
                return _record(event)

            mod.run_purge(
                maintenance.connection,
                append=append,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert seen_state == [(1, 0, 0)]
            assert seen_anchor == [(1, hash_of_first)]
        finally:
            runtime.close()
            maintenance.close()

    def test_transaction_failure_records_batches_failed_and_raises(
        self, tmp_path, monkeypatch
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            # A statement the maintenance authorizer refuses: UPDATE is granted only on the
            # retention tables, so the batch transaction fails and the error is typed.
            monkeypatch.setattr(
                mod,
                "_DELETE_ROW",
                "UPDATE audit_events SET outcome = 'error' WHERE event_id = ?",
            )
            with pytest.raises(mod.RetentionError, match="batch for stream"):
                mod.run_purge(
                    maintenance.connection,
                    append=_record,
                    retention_days=CUTOFF_DAYS,
                    batch_rows=BATCH_ROWS,
                    run_id="run-1",
                    now=NOW,
                )
            assert _state(maintenance) == (0, 0, 1)
            # Nothing was deleted: the deletes and the anchor are all-or-nothing.
            assert _retained(maintenance, STREAM) == [1]
            assert _anchor(maintenance, STREAM) is None
            assert not EMITTED
        finally:
            runtime.close()
            maintenance.close()


def _holds(maintenance: MaintenanceStore) -> list[tuple[str, str, str]]:
    """Hold rows, ordered by identifier."""
    rows = maintenance.connection.execute(
        "SELECT hold_id, created_at, scope FROM audit_legal_holds ORDER BY hold_id"
    ).fetchall()
    return [(str(row[0]), str(row[1]), str(row[2])) for row in rows]


class TestHoldWrite:
    def test_create_hold_records_the_row_the_purge_reads(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            mod.create_hold(
                maintenance.connection,
                hold_id="h1",
                scope=f"stream:{STREAM}",
                created_at="2026-12-07T00:00:00Z",
            )
            assert _holds(maintenance) == [
                ("h1", "2026-12-07T00:00:00Z", f"stream:{STREAM}")
            ]
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert [(r.stream_id, r.deleted, r.blocked) for r in results] == [
                (STREAM, 0, 1)
            ]
            assert _retained(maintenance, STREAM) == [1]
        finally:
            runtime.close()
            maintenance.close()

    def test_the_default_stamp_is_the_shared_iso_format(
        self, tmp_path, monkeypatch
    ) -> None:
        # One pinned clock for the insert and the assertion: two real reads could straddle
        # a second boundary.
        monkeypatch.setattr(mod, "now_iso", lambda: _PINNED_STAMP)
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            mod.create_hold(maintenance.connection, hold_id="h1", scope="all")
            assert _holds(maintenance) == [("h1", _PINNED_STAMP, "all")]
        finally:
            maintenance.close()

    def test_create_hold_refuses_an_existing_identifier(self, tmp_path) -> None:
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            mod.create_hold(
                maintenance.connection,
                hold_id="h1",
                scope="all",
                created_at="2026-12-07T00:00:00Z",
            )
            with pytest.raises(mod.RetentionError, match="hold already exists"):
                mod.create_hold(
                    maintenance.connection,
                    hold_id="h1",
                    scope=f"stream:{STREAM}",
                    created_at="2026-12-07T00:00:01Z",
                )
            # The stored hold is not replaced by the refused request.
            assert _holds(maintenance) == [("h1", "2026-12-07T00:00:00Z", "all")]
        finally:
            maintenance.close()

    def test_release_hold_removes_the_hold_so_the_next_run_deletes(
        self, tmp_path
    ) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            _append(runtime, _event(1))
            mod.create_hold(maintenance.connection, hold_id="h1", scope="all")
            mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
            )
            assert _retained(maintenance, STREAM) == [1]
            assert mod.release_hold(maintenance.connection, hold_id="h1") == 1
            assert _holds(maintenance) == []
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-2",
                now=NOW,
            )
            assert [(r.stream_id, r.deleted, r.blocked) for r in results] == [
                (STREAM, 1, 0)
            ]
            assert _retained(maintenance, STREAM) == []
        finally:
            runtime.close()
            maintenance.close()

    def test_release_hold_reports_zero_for_an_absent_hold(self, tmp_path) -> None:
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            assert mod.release_hold(maintenance.connection, hold_id="h1") == 0
            assert _holds(maintenance) == []
        finally:
            maintenance.close()


class TestStreamRestriction:
    def test_the_run_can_be_restricted_to_one_stream(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                _append(runtime, _event(1, stream_id=stream))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=BATCH_ROWS,
                run_id="run-1",
                now=NOW,
                stream_id="s1",
            )
            assert [(r.stream_id, r.deleted, r.blocked) for r in results] == [
                ("s1", 1, 0)
            ]
            assert _retained(maintenance, "s1") == []
            assert _retained(maintenance, "s2") == [1]
            # Only the covered stream reports a batch event.
            assert [e.details_json["stream_id"] for e in EMITTED] == ["s1"]
        finally:
            runtime.close()
            maintenance.close()

    def test_a_restricted_run_still_uses_the_run_bound(self, tmp_path) -> None:
        runtime = store_mod.AuditStore(str(tmp_path / "audit.sqlite"))
        maintenance = MaintenanceStore(str(tmp_path / "audit.sqlite"))
        try:
            for seq in range(1, 6):
                _append(runtime, _event(seq))
            results = mod.run_purge(
                maintenance.connection,
                append=_record,
                retention_days=CUTOFF_DAYS,
                batch_rows=2,
                run_id="run-1",
                now=NOW,
                stream_id=STREAM,
            )
            assert [(r.stream_id, r.deleted, r.batches) for r in results] == [
                (STREAM, 2, 1)
            ]
            assert _retained(maintenance, STREAM) == [3, 4, 5]
        finally:
            runtime.close()
            maintenance.close()
