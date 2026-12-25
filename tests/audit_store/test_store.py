"""
tests/audit_store/test_store.py
Unit tests for audit_store/store.py (implementation procedure 5).

Covers: durability pragmas applied; authorizer denies UPDATE on audit_events,
DELETE, and DDL; duplicate event_id and stream-sequence conflict rejected;
insert and stream-head update atomic; committed events visible after reopen;
hash chain recomputable from stored rows, including a stored `previous_hash`
resolved from the stream head (AC-4, AC-5, AC-6); the shipped connection policy:
cross-thread-capable connection used sequentially under the instance operation
lock (auditrev001).
"""

from __future__ import annotations

import dataclasses
import sqlite3
import threading
import time

import pytest
from audit_store import events as events_mod
from audit_store import store as mod

STREAM = "instance-a"
# The injected slow operation: long enough to observe overlap or serialization.
SLOW_SEC = 0.1


def _event(**overrides: object) -> events_mod.AuditEvent:
    """Build a minimal valid event with the given fields overridden."""
    base: dict[str, object] = {
        "event_id": "0198f3a6-0000-7000-8000-000000000001",
        "event_type": "turn_start",
        "outcome": "ok",
        "service": "agent",
        "service_instance_id": STREAM,
        "stream_id": STREAM,
    }
    base.update(overrides)
    return events_mod.AuditEvent(**base)  # type: ignore[arg-type] — dict unpacking


def _stored_row(conn: sqlite3.Connection, event_id: str) -> dict[str, object]:
    """Read a committed row as a dict keyed by column name."""
    row = conn.execute(
        "SELECT * FROM audit_events WHERE event_id = ?", (event_id,)
    ).fetchone()
    assert row is not None
    # Column order is the contract field order (asserted by the pinned test).
    return dict(zip((f.name for f in dataclasses.fields(events_mod.AuditEvent)), row))


class TestPragmas:
    def test_durability_pragmas_are_applied(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            assert store._conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
            assert store._conn.execute("PRAGMA synchronous").fetchone()[0] == 2
            assert store._conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            assert (
                store._conn.execute("PRAGMA busy_timeout").fetchone()[0]
                == mod.BUSY_TIMEOUT_MS
            )
        finally:
            store.close()


# Every action code and every table argument the authorizer can be asked about. The expected
# sets are the runtime decisions pinned before the codes were named from `sqlite3`; SQLite
# action codes are stable, so the numbers here are the C API values.
_ALL_CODES = range(34)
_TABLE_ARGUMENTS = (
    None,
    "audit_events",
    "audit_stream_heads",
    "audit_retention_state",
    "audit_retention_anchors",
    "audit_legal_holds",
    "store_meta",
    "BEGIN",
    "COMMIT",
    "ROLLBACK",
    "unrelated",
)


class TestRuntimeDecisionTable:
    @pytest.mark.parametrize("table", _TABLE_ARGUMENTS)
    def test_every_action_code_keeps_its_decision(self, table: str | None) -> None:
        if table in ("BEGIN", "COMMIT", "ROLLBACK"):
            allowed = set(_ALL_CODES) - set(range(1, 17)) - {26}
        elif table == "audit_stream_heads":
            allowed = {18, 19, 20, 21, 22, 23, 31}
        elif table == "audit_events":
            allowed = {18, 19, 20, 21, 31}
        else:
            allowed = {19, 20, 21, 31}
        decisions = {
            code: mod._authorizer(code, table, None, None, None) for code in _ALL_CODES
        }
        assert decisions == {
            code: sqlite3.SQLITE_OK if code in allowed else sqlite3.SQLITE_DENY
            for code in _ALL_CODES
        }


class TestAuthorizer:
    def test_update_on_audit_events_is_denied(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                store._conn.execute(
                    "UPDATE audit_events SET outcome = 'error' WHERE event_id = 'x'"
                )
        finally:
            store.close()

    def test_delete_and_ddl_are_denied(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            for statement in (
                "DELETE FROM audit_events WHERE event_id = 'x'",
                "DROP TABLE audit_events",
                "CREATE TABLE unauthorized (id INTEGER PRIMARY KEY)",
            ):
                with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                    store._conn.execute(statement)
        finally:
            store.close()

    def test_insert_on_other_tables_is_denied(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                store._conn.execute("INSERT INTO store_meta (id) VALUES (2)")
        finally:
            store.close()


class TestAppend:
    def test_insert_statement_columns_match_the_contract_fields(self) -> None:
        # The literal column list is the contract field list; the placeholder
        # count must stay in step with it.
        names = mod._INSERT_AUDIT_EVENT.split("(")[1].split(")")[0]
        columns = [name.strip() for name in names.split(",")]
        assert columns == [f.name for f in dataclasses.fields(events_mod.AuditEvent)]
        assert mod._INSERT_AUDIT_EVENT.count("?") == len(columns)

    def test_append_stamps_sequence_and_head(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            record_hash = store.append(_event())
            row = _stored_row(store._conn, "0198f3a6-0000-7000-8000-000000000001")
            assert row["event_seq"] == 1
            assert row["record_hash"] == record_hash
            head = store._conn.execute(
                "SELECT last_event_seq, last_record_hash FROM audit_stream_heads"
            ).fetchone()
            assert head == (1, record_hash)
        finally:
            store.close()

    def test_sequence_advances_per_stream(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            first_hash = store.append(_event(event_id="e1"))
            second = _event(event_id="e2", previous_hash=first_hash)
            second_hash = store.append(second)
            row = _stored_row(store._conn, "e2")
            assert row["event_seq"] == 2
            assert row["previous_hash"] == first_hash
            assert row["record_hash"] == second_hash
            # The chain is recomputable from the stored row with the fixed
            # canonical serialization.
            recomputed = mod.recompute_from_stored_row(row, first_hash)
            assert row["record_hash"] == recomputed
        finally:
            store.close()

    def test_previous_hash_is_the_resolved_pointer(self, tmp_path) -> None:
        """An append that carries no pointer stores the pointer the store resolved from the head."""
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            first_hash = store.append(_event(event_id="e1"))
            second_hash = store.append(_event(event_id="e2"))
            row = _stored_row(store._conn, "e2")
            # The stored column is the hash input, so the walk can prove the row from the pointer.
            assert row["previous_hash"] == first_hash
            assert row["record_hash"] == second_hash
            assert mod.recompute_from_stored_row(row, first_hash) == second_hash
        finally:
            store.close()

    def test_duplicate_event_id_is_rejected(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            store.append(_event(event_id="e1"))
            with pytest.raises(mod.AuditStoreError, match="duplicate event_id"):
                store.append(_event(event_id="e1"))
            # The head was not advanced by the rejected append.
            head = store._conn.execute(
                "SELECT last_event_seq FROM audit_stream_heads"
            ).fetchone()
            assert head[0] == 1
        finally:
            store.close()

    def test_duplicate_with_identical_content_returns_the_stored_hash(
        self, tmp_path
    ) -> None:
        # A reused event_id with identical contract content is a resend: the
        # stored hash is returned with no second row and no head change
        # (REQ-002, AC-2).
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            first_hash = store.append(_event(event_id="e1"))
            with pytest.raises(mod.AuditPersistedDuplicateError) as exc_info:
                store.append(_event(event_id="e1"))
            assert exc_info.value.record_hash == first_hash
            assert (
                store._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
                == 1
            )
            head = store._conn.execute(
                "SELECT last_event_seq FROM audit_stream_heads"
            ).fetchone()
            assert head[0] == 1
        finally:
            store.close()

    def test_duplicate_with_different_content_is_refused(self, tmp_path) -> None:
        # A reused event_id with different content is a defect, not a resend.
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            store.append(_event(event_id="e1"))
            with pytest.raises(mod.AuditStoreError, match="duplicate event_id"):
                store.append(_event(event_id="e1", outcome="error"))
            assert (
                store._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
                == 1
            )
        finally:
            store.close()

    def test_store_stamped_fields_do_not_make_a_content_difference(
        self, tmp_path
    ) -> None:
        # recorded_at, event_seq, previous_hash and record_hash are excluded
        # from the content comparison (REQ-002).
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            first_hash = store.append(_event(event_id="e1"))
            with pytest.raises(mod.AuditPersistedDuplicateError) as exc_info:
                store.append(_event(event_id="e1", recorded_at=123.5))
            assert exc_info.value.record_hash == first_hash
        finally:
            store.close()

    def test_stream_sequence_conflict_is_rejected(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            store.append(_event(event_id="e1"))
            with pytest.raises(mod.AuditStoreError, match="stream-sequence conflict"):
                store.append(_event(event_id="e2", event_seq=5))
            assert (
                store._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
                == 1
            )
        finally:
            store.close()

    def test_event_failing_validation_is_rejected(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            with pytest.raises(ValueError, match="event_type"):
                store.append(_event(event_type="unseen_event"))
            assert (
                store._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
                == 0
            )
            assert (
                store._conn.execute(
                    "SELECT COUNT(*) FROM audit_stream_heads"
                ).fetchone()[0]
                == 0
            )
        finally:
            store.close()

    def test_insert_and_head_update_are_atomic(self, tmp_path) -> None:
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            # Force failure after the row insert, before the head update: the
            # transaction must roll back so the head is never ahead of the row.
            original_execute = store._execute

            def boom(sql: str, params: tuple[object, ...] = ()) -> sqlite3.Cursor:
                if sql.startswith("INSERT INTO audit_stream_heads"):
                    raise RuntimeError("forced failure after insert")
                return original_execute(sql, params)

            store._execute = boom  # type: ignore[method-assign] — failure stub
            try:
                with pytest.raises(RuntimeError, match="forced failure"):
                    store.append(_event(event_id="e1"))
            finally:
                store._execute = original_execute  # type: ignore[method-assign] — restore
            assert (
                store._conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
                == 0
            )
            assert (
                store._conn.execute(
                    "SELECT COUNT(*) FROM audit_stream_heads"
                ).fetchone()[0]
                == 0
            )
        finally:
            store.close()

    def test_committed_events_survive_reopen_without_clean_close(
        self, tmp_path
    ) -> None:
        path = str(tmp_path / "audit.sqlite")
        store = mod.AuditStore(path)
        store.append(_event(event_id="e1"))
        # No clean close: the connection is abandoned while open.

        store2 = mod.AuditStore(path)
        try:
            row = _stored_row(store2._conn, "e1")
            assert row["event_seq"] == 1
            head = store2._conn.execute(
                "SELECT last_event_seq FROM audit_stream_heads"
            ).fetchone()
            assert head[0] == 1
        finally:
            store2.close()

    def test_connection_is_cross_thread_serialized(self, tmp_path, monkeypatch) -> None:
        """The shipped connection policy (auditrev001): cross-thread, serialized.

        Red baseline before `store.py` landed (procedure row 02): the connection refused
        cross-thread use, so the pins below record the shipped mechanism by behavior — appends
        from helper threads succeed, one private per-instance operation lock exists, and two
        simultaneous appends produce non-overlapping connection intervals.
        """
        store = mod.AuditStore(str(tmp_path / "audit.sqlite"))
        try:
            lock = getattr(store, "_op_lock", None)
            assert isinstance(lock, type(threading.Lock()))
            # `sqlite3.Connection` exposes no `check_same_thread` attribute at runtime, so the
            # cross-thread posture is pinned by behavior: in the red baseline the first append
            # from another thread raised `ProgrammingError`; here the appends below must succeed.

            intervals: list[tuple[str, float, float]] = []
            original_execute = store._execute

            def recorded_execute(
                sql: str, params: tuple[object, ...] = ()
            ) -> sqlite3.Cursor:
                started = time.perf_counter()
                time.sleep(SLOW_SEC)
                result = original_execute(sql, params)
                intervals.append(
                    (threading.current_thread().name, started, time.perf_counter())
                )
                return result

            monkeypatch.setattr(store, "_execute", recorded_execute)

            barrier = threading.Barrier(2)
            errors: list[Exception] = []

            def append_via_thread(event: events_mod.AuditEvent) -> None:
                try:
                    barrier.wait(timeout=5.0)
                    store.append(event)
                except Exception as exc:  # noqa: BLE001 — capturing thread failures for the assertion below, not swallowing
                    errors.append(exc)

            threads = [
                threading.Thread(
                    target=append_via_thread, args=(_event(event_id=f"e{i}"),)
                )
                for i in (1, 2)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=10.0)

            assert not errors
            # Five `_execute` statements per append transaction (BEGIN, head SELECT, INSERT,
            # head upsert, COMMIT): the recorded windows must not overlap at all, and both
            # threads must have completed their transaction, so serialization — not failure or
            # a skipped call — is the observed outcome.
            assert len(intervals) == 10
            ordered = sorted(intervals, key=lambda row: row[1])
            for prev, nxt in zip(ordered, ordered[1:]):
                assert nxt[1] >= prev[2]
            threads_seen = {name for name, _, _ in intervals}
            assert len(threads_seen) == 2
            counts = {
                name: sum(1 for n, _, _ in intervals if n == name)
                for name in threads_seen
            }
            assert all(count == 5 for count in counts.values())
        finally:
            store.close()
