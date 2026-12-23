"""
tests/audit_store/test_integrity.py
Unit tests for audit_store/integrity.py (implementation procedure 10).

Covers: an intact chain reports nothing, a gap is detected from an anchor, a modified stored
value is a hash mismatch, the entry point is compared with the anchor hash, a stream with no
anchor starts at sequence 1, head consistency, `protected_gap` for a gap inside a held stream,
the bounded variant raising the typed error, and that the module issues only `SELECT`
statements (REQ-004, AC-4).

The chain is built through `AuditStore.append` and each event carries the `previous_hash` the
walk reads, the hash of the row before it. Tampering is done on a separate plain connection
because the maintenance connection has no write capability on `audit_events`. A gap finding names
the sequence the missing row should have had.
"""

from __future__ import annotations

import ast
import dataclasses
import sqlite3
import time
from pathlib import Path

import pytest
from audit_store import integrity as mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore

STREAM = "instance-a"
NOW = time.time()
HASH = "a" * 64


def _event(
    event_seq: int, previous_hash: str, *, stream_id: str = STREAM
) -> AuditEvent:
    """Build a minimal valid event carrying the hash of the row before it."""
    return AuditEvent(
        event_id=f"{stream_id}-{event_seq}",
        event_type="tool_exec",
        occurred_at=NOW,
        service="agent",
        service_instance_id=stream_id,
        stream_id=stream_id,
        event_seq=event_seq,
        source="test",
        actor_type="service",
        actor_id_hash=HASH,
        outcome="ok",
        previous_hash=previous_hash,
    )


def _open(db_path: str) -> tuple[store_mod.AuditStore, MaintenanceStore]:
    """Open the runtime connection that stamps the chain and the maintenance connection."""
    return store_mod.AuditStore(db_path), MaintenanceStore(db_path)


def _build_chain(
    runtime: store_mod.AuditStore, sequences: range, stream_id: str = STREAM
) -> None:
    """Append rows whose `previous_hash` is the hash of the row before, the pointer the walk reads."""
    pointer = ""
    for seq in sequences:
        pointer = runtime.append(_event(seq, pointer, stream_id=stream_id))


def _hash_of(
    maintenance: MaintenanceStore, event_seq: int, stream_id: str = STREAM
) -> str:
    """Read a stored row's record_hash."""
    row = maintenance.connection.execute(
        "SELECT record_hash FROM audit_events WHERE stream_id = ? AND event_seq = ?",
        (stream_id, event_seq),
    ).fetchone()
    assert row is not None
    return str(row[0])


def _set_anchor(
    maintenance: MaintenanceStore, stream_id: str, event_seq: int, record_hash: str
) -> None:
    """Write the anchor row for one stream."""
    maintenance.connection.execute(
        "INSERT INTO audit_retention_anchors (stream_id, anchor_seq, anchor_record_hash) "
        "VALUES (?, ?, ?)",
        (stream_id, event_seq, record_hash),
    )
    maintenance.connection.commit()


def _findings(maintenance: MaintenanceStore, stream_id: str) -> list[mod.Finding]:
    """Verify one stream."""
    return mod.verify_stream(maintenance.connection, stream_id)


class TestIntactChain:
    def test_an_intact_chain_reports_nothing(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 4))
            assert mod.verify_all(maintenance.connection) == []
            mod.verify_recent(maintenance.connection, startup_depth=10)
        finally:
            runtime.close()
            maintenance.close()

    def test_verification_starts_after_the_anchor(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 6))
            # The anchor is the last row a purge deleted: the walk starts after it and the rows
            # before it are not expected to be verifiable.
            _set_anchor(maintenance, STREAM, 3, _hash_of(maintenance, 3))
            assert _findings(maintenance, STREAM) == []
        finally:
            runtime.close()
            maintenance.close()

    def test_a_stream_without_an_anchor_starts_at_sequence_one(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 3))
            assert _findings(maintenance, STREAM) == []
            # An anchor naming the first row keeps the same entry point as the empty start.
            _set_anchor(maintenance, STREAM, 1, _hash_of(maintenance, 1))
            assert _findings(maintenance, STREAM) == []
        finally:
            runtime.close()
            maintenance.close()

    def test_no_finding_when_nothing_is_retained_after_the_anchor(
        self, tmp_path
    ) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 2))
            _set_anchor(maintenance, STREAM, 1, _hash_of(maintenance, 1))
            maintenance.connection.execute(
                "DELETE FROM audit_events WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 1),
            )
            assert mod.verify_all(maintenance.connection) == []
        finally:
            runtime.close()
            maintenance.close()

    def test_every_stream_with_retained_rows_is_walked(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            for stream in ("s1", "s2"):
                _build_chain(runtime, range(1, 3), stream_id=stream)
            tamper.execute(
                "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                ("s2", 2),
            )
            tamper.commit()
            # One run reports every stream; only the modified one reports a finding.
            assert mod.verify_all(maintenance.connection) == [
                mod.Finding("s2", 2, mod.REASON_HASH_MISMATCH)
            ]
            # The maintenance connection has no write capability on audit_events.
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                maintenance.connection.execute(
                    "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                    ("s2", 2),
                )
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()


class TestFindings:
    def test_a_gap_after_the_anchor_is_a_finding(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 6))
            _set_anchor(maintenance, STREAM, 1, _hash_of(maintenance, 1))
            # Deletion is the maintenance connection's capability, so the gap is made here.
            maintenance.connection.execute(
                "DELETE FROM audit_events WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 2),
            )
            # The finding names the missing sequence, not the row after it.
            assert _findings(maintenance, STREAM) == [
                mod.Finding(STREAM, 2, mod.REASON_SEQUENCE_GAP)
            ]
        finally:
            runtime.close()
            maintenance.close()

    def test_a_gap_inside_a_held_stream_is_named_protected_gap(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 5))
            maintenance.connection.execute(
                "INSERT INTO audit_legal_holds (hold_id, created_at, scope) VALUES (?, ?, ?)",
                ("h1", "2026-12-07T00:00:00Z", f"stream:{STREAM}"),
            )
            maintenance.connection.execute(
                "DELETE FROM audit_events WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 2),
            )
            # A hold protects every row in the stream, so a gap inside it cannot be a retention
            # effect: it is named by the protected reason instead of the generic one.
            expected = [mod.Finding(STREAM, 2, mod.REASON_PROTECTED_GAP)]
            assert mod.verify_all(maintenance.connection) == expected
            assert _findings(maintenance, STREAM) == expected
        finally:
            runtime.close()
            maintenance.close()

    def test_the_entry_point_is_compared_with_the_anchor_hash(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 4))
            # An anchor naming a different hash than the entry point the chain carries.
            _set_anchor(maintenance, STREAM, 1, "b" * 64)
            assert _findings(maintenance, STREAM) == [
                mod.Finding(STREAM, 2, mod.REASON_ANCHOR_MISMATCH)
            ]
        finally:
            runtime.close()
            maintenance.close()

    def test_a_modified_stored_value_is_a_hash_mismatch(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 4))
            tamper.execute(
                "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 2),
            )
            tamper.commit()
            assert _findings(maintenance, STREAM) == [
                mod.Finding(STREAM, 2, mod.REASON_HASH_MISMATCH)
            ]
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()

    def test_head_disagreement_is_a_finding(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 2))
            tamper.execute(
                "UPDATE audit_stream_heads SET last_event_seq = 9 WHERE stream_id = ?",
                (STREAM,),
            )
            tamper.commit()
            assert _findings(maintenance, STREAM) == [
                mod.Finding(STREAM, 1, mod.REASON_HEAD_MISMATCH)
            ]
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()

    def test_the_reason_set_is_pinned(self) -> None:
        assert mod.FINDING_REASONS == {
            mod.REASON_ANCHOR_MISMATCH,
            mod.REASON_SEQUENCE_GAP,
            mod.REASON_HASH_MISMATCH,
            mod.REASON_HEAD_MISMATCH,
            mod.REASON_PROTECTED_GAP,
        }


class TestBoundedVariant:
    def test_the_window_raises_the_typed_error_on_a_broken_step(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 8))
            # The modified row has its predecessor inside the window, so the step is provable.
            tamper.execute(
                "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 6),
            )
            tamper.commit()
            with pytest.raises(mod.IntegrityError) as raised:
                mod.verify_recent(maintenance.connection, startup_depth=3)
            assert raised.value.stream_id == STREAM
            assert raised.value.event_seq == 6
            assert raised.value.reason == mod.REASON_HASH_MISMATCH
            # The same row is inside the wider window, so the depth is what limits the check.
            assert [f.reason for f in mod.verify_all(maintenance.connection)] == [
                mod.REASON_HASH_MISMATCH
            ]
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()

    def test_the_first_row_of_the_window_is_not_provable(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 9))
            tamper.execute(
                "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 6),
            )
            tamper.commit()
            # Depth 3 makes the modified row the oldest inside the window: nothing inside the
            # window proves it, so startup does not refuse. The full walk does.
            mod.verify_recent(maintenance.connection, startup_depth=3)
            assert [f.reason for f in mod.verify_all(maintenance.connection)] == [
                mod.REASON_HASH_MISMATCH
            ]
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()

    def test_the_window_reports_a_gap_inside_it(self, tmp_path) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 6))
            maintenance.connection.execute(
                "DELETE FROM audit_events WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 3),
            )
            with pytest.raises(mod.IntegrityError, match=mod.REASON_SEQUENCE_GAP):
                mod.verify_recent(maintenance.connection, startup_depth=4)
        finally:
            runtime.close()
            maintenance.close()

    def test_startup_depth_smaller_than_the_window_does_not_check_the_broken_row(
        self, tmp_path
    ) -> None:
        runtime, maintenance = _open(str(tmp_path / "audit.sqlite"))
        tamper = sqlite3.connect(str(tmp_path / "audit.sqlite"))
        try:
            _build_chain(runtime, range(1, 8))
            tamper.execute(
                "UPDATE audit_events SET outcome = 'error' WHERE stream_id = ? AND event_seq = ?",
                (STREAM, 4),
            )
            tamper.commit()
            mod.verify_recent(maintenance.connection, startup_depth=2)
        finally:
            tamper.close()
            runtime.close()
            maintenance.close()


class TestReadOnly:
    def _statements(self) -> list[tuple[str, str]]:
        """The module-level statement constants: name and value, as the source writes them."""
        tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
        statements: list[tuple[str, str]] = []
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name) or not target.id.startswith("_SELECT_"):
                continue
            assert isinstance(node.value, ast.Constant), node
            assert isinstance(node.value.value, str), node
            statements.append((target.id, node.value.value))
        assert len(statements) == 6
        return statements

    def test_the_module_issues_no_write_statement(self) -> None:
        """Verification cannot turn a check into a repair (AC-4)."""
        for name, statement in self._statements():
            assert statement.upper().startswith("SELECT"), name

    def test_the_row_statements_select_the_contract_fields(self) -> None:
        """The literal column list is the contract field list, the shape the recomputation needs."""
        checked = 0
        for name, statement in self._statements():
            if name not in ("_SELECT_ROWS", "_SELECT_ROWS_IN_WINDOW"):
                continue
            columns = [
                column.strip()
                for column in statement.split(" FROM ")[0]
                .removeprefix("SELECT")
                .split(",")
            ]
            assert columns == [f.name for f in dataclasses.fields(AuditEvent)], name
            checked += 1
        assert checked == 2
