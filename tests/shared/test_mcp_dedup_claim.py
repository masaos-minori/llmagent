"""tests/shared/test_mcp_dedup_claim.py

Same-named companion module for scripts/shared/mcp_dedup_claim.py (testgap001
REQ-002): it imports the claim module's public API through the DedupStore handle
and pins the acquisition, contention, and failure semantics the ledger contract
states: one typed acquisition that reads, classifies, and insert-or-denies in a
single transaction (REQ-002); no retry on lease expiry alone and recovery of an
`interrupted row only with the caller's permission (REQ-003, REQ-004); completed
replay only when the stored result is whole and the snapshot matches;
owner-conditional lease renewal that raises `DedupLeaseConflict` on a zero-row
update (REQ-002).

Contract basis: docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md records the
ledger row semantics these pins copy; every pinned assertion cites the
requirement number of that contract family.

All SQLite access is on tmp_path files; /opt/llm/db/ is never touched.
"""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Iterator

import pytest
from shared.mcp_dedup import DedupStore
from shared.mcp_dedup_claim import DedupClaim
from shared.mcp_dedup_rows import AcquisitionResult, DedupLeaseConflict

pytestmark = pytest.mark.contract

_KEY = "claim-key-1"
_TOOL = "demo_tool"
_ARGS_HASH = "a" * 64
# snapshots_equal requires every COMPONENT_KEYS entry on both sides.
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
    """A real store on a fresh tmp_path directory, closed after the test."""
    db_dir = tmp_path / "store"
    db_dir.mkdir()
    st = DedupStore(str(db_dir / "dedup.sqlite"), lease_seconds=1, max_attempts=3)
    yield st
    st.close()


def _acquire(
    st: DedupStore,
    key: str = _KEY,
    *,
    owner: str = "owner-1",
    args_hash: str = _ARGS_HASH,
    snapshot: dict[str, str] | None = None,
    allow_recovery: bool = True,
    now_epoch: float | None = None,
) -> AcquisitionResult:
    return st.try_acquire_execution(
        key,
        _TOOL,
        args_hash,
        dict(snapshot or _SNAPSHOT),
        owner,
        now_epoch=now_epoch,
        allow_interrupted_recovery=allow_recovery,
    )


def _history(st: DedupStore, key: str = _KEY) -> list[tuple[str, str | None]]:
    rows = st._conn.execute(
        "SELECT outcome, detail FROM call_attempt_history WHERE key = ?"
        " ORDER BY attempt_number",
        (key,),
    ).fetchall()
    return [(rec["outcome"], rec["detail"]) for rec in rows]


class TestModuleSurface:
    """The claim module's public constructs."""

    def test_dedup_claim_is_the_base_class_of_the_store(self) -> None:
        assert issubclass(DedupStore, DedupClaim)

    def test_acquisition_result_vocabulary_shape(self, store) -> None:
        acq = _acquire(store)
        assert isinstance(acq, AcquisitionResult)
        assert acq.status == "acquired"
        assert acq.key == _KEY
        assert acq.tool_name == _TOOL
        assert acq.args_hash == _ARGS_HASH
        assert acq.owner_id == "owner-1"  # set only for `acquired` (REQ-002)
        assert acq.attempt_number == 1
        assert acq.lease_expires_epoch is not None
        assert dict(acq.snapshot) == _SNAPSHOT
        assert acq.result is None  # replay payload only for `replay_completed`


class TestFreshAcquisition:
    """REQ-002: the first attempt of a key inserts a pending row."""

    def test_insert_claim_records_row_and_history(self, store) -> None:
        acq = _acquire(store)
        assert acq.status == "acquired"
        row = store.get_execution(_KEY)
        assert row is not None
        assert row.status == "pending"
        assert row.attempt_number == 1
        assert row.owner_id == "owner-1"
        assert _history(store) == [("attempt", None)]

    def test_second_call_with_same_key_contends_in_progress(self, store) -> None:
        _acquire(store, owner="owner-1")
        acq = _acquire(store, owner="owner-2")
        assert acq.status == "in_progress"
        assert acq.owner_id == "owner-1"  # stored row's owner, not the caller
        assert acq.lease_expires_epoch is None  # only `acquired` carries a lease

    def test_tool_or_args_change_refuses_contract_mismatch(self, store) -> None:
        _acquire(store)
        acq = _acquire(store, owner="owner-2", args_hash="b" * 64)
        assert acq.status == "contract_mismatch"
        assert store.get_execution(_KEY).args_hash == _ARGS_HASH  # row unchanged


class TestPendingClassification:
    """REQ-003: an expired pending row classifies without mutation."""

    def test_expired_lease_maps_to_reconciliation_required(self, store) -> None:
        _acquire(store)
        time.sleep(1.1)
        acq = _acquire(store)
        assert acq.status == "reconciliation_required"
        row = store.get_execution(_KEY)
        assert row.status == "pending"  # classification never mutates (AC-3)
        assert row.attempt_number == 1
        assert _history(store) == [("attempt", None)]  # no history entry added

    def test_attempt_cap_maps_to_outcome_unknown(self, store) -> None:
        store._max_attempts = 1
        _acquire(store)
        time.sleep(1.1)
        acq = _acquire(store)
        assert acq.status == "outcome_unknown"  # a NO_AUTO_RETRY state-shaped member
        assert acq.attempt_number == 1


class TestInterruptedRecovery:
    """REQ-004: recovery of an interrupted row needs the caller's permission."""

    def test_allowed_recovery_reopens_for_the_next_attempt(self, store) -> None:
        _acquire(store)
        store.mark_interrupted(_KEY, "owner-1")
        acq = _acquire(store, allow_recovery=True)
        assert acq.status == "acquired"
        assert acq.attempt_number == 2
        row = store.get_execution(_KEY)
        assert row.status == "pending"
        assert row.attempt_number == 2
        assert row.snapshot == _SNAPSHOT  # terminal snapshot left untouched (REQ-004)
        assert _history(store) == [
            ("attempt", None),
            ("interrupted", None),  # written by the owner's mark_interrupted
            ("attempt", "post-recovery"),
        ]

    def test_refused_recovery_mutates_nothing(self, store) -> None:
        _acquire(store)
        store.mark_interrupted(_KEY, "owner-1")
        acq = _acquire(store, allow_recovery=False)
        assert acq.status == "reconciliation_required"
        row = store.get_execution(_KEY)
        assert (
            row.status == "interrupted"
        )  # recovery adds no mutation, no history (AC-3)
        assert row.attempt_number == 1
        assert _history(store) == [("attempt", None), ("interrupted", None)]

    def test_interrupted_at_attempt_cap_maps_to_outcome_unknown(self, store) -> None:
        store._max_attempts = 1
        _acquire(store)
        store.mark_interrupted(_KEY, "owner-1")
        acq = _acquire(store, allow_recovery=True)
        assert acq.status == "outcome_unknown"


class TestCompletedReplay:
    """Completed rows replay only when whole and current; otherwise terminal."""

    def test_whole_result_with_matching_snapshot_replays(self, store) -> None:
        _acquire(store)
        store.record_completed(_KEY, _SNAPSHOT, {"ok": True}, "owner-1")
        acq = _acquire(store, owner="owner-2")
        assert acq.status == "replay_completed"
        assert acq.result == {"ok": True}  # stored payload carried (D-5 vocabulary)
        assert acq.owner_id is None
        assert acq.lease_expires_epoch is None

    def test_snapshot_mismatch_refuses_terminal_replay(self, store) -> None:
        _acquire(store)
        store.record_completed(_KEY, _SNAPSHOT, {"ok": True}, "owner-1")
        other = dict(_SNAPSHOT, git_sha="s2")
        acq = _acquire(store, snapshot=other)
        assert acq.status == "replay_unavailable"

    def test_truncated_result_refuses_terminal_replay(self, store) -> None:
        _acquire(store)
        store.record_completed(_KEY, _SNAPSHOT, "done", "owner-1")
        store._conn.execute(
            "UPDATE dedup_call_state SET result_json=? WHERE key=?",
            ('{"truncated": true, "preview": "done"}', _KEY),
        )
        acq = _acquire(store)
        assert acq.status == "replay_unavailable"


class TestFailedRow:
    """A failed row is terminal evidence, never re-attempted through the store."""

    def test_failed_row_refuses_replay_with_stored_error_class(self, store) -> None:
        _acquire(store)
        store.record_failed(_KEY, "handler_failed", "owner-1")
        acq = _acquire(store)
        assert acq.status == "replay_unavailable"
        assert acq.attempt_number == 1
        row = store.get_execution(_KEY)
        assert row.status == "failed"
        assert row.result_code == "handler_failed"  # error class, not an outcome


class TestLeaseRenewal:
    """REQ-002: renewal is owner-conditional and conflicts on zero-row updates."""

    def test_renew_lease_extends_the_live_owner_lease(self, store) -> None:
        acq = _acquire(store)
        new_expiry = store.renew_lease(_KEY, "owner-1")
        assert new_expiry > acq.lease_expires_epoch
        row = store.get_execution(_KEY)
        assert row.lease_expires_epoch == new_expiry

    def test_wrong_owner_raises_lease_conflict(self, store) -> None:
        _acquire(store, owner="owner-1")
        with pytest.raises(DedupLeaseConflict):
            store.renew_lease(_KEY, "owner-2")

    def test_expired_lease_raises_lease_conflict(self, store) -> None:
        _acquire(store)
        time.sleep(1.1)
        with pytest.raises(DedupLeaseConflict):
            store.renew_lease(_KEY, "owner-1")

    def test_finished_row_raises_lease_conflict(self, store) -> None:
        _acquire(store)
        store.record_completed(_KEY, _SNAPSHOT, "done", "owner-1")
        with pytest.raises(DedupLeaseConflict):
            store.renew_lease(_KEY, "owner-1")


class TestTransactionFailure:
    """The single-transaction contract: a failed acquisition rolls back cleanly."""

    def test_locked_error_rolls_back_and_raises(self, store, monkeypatch) -> None:
        def _boom(*args, **kwargs):
            raise sqlite3.OperationalError("forced failure inside acquisition")

        monkeypatch.setattr(store, "_acquire_locked", _boom)
        with pytest.raises(sqlite3.OperationalError):
            _acquire(store)
        assert store.get_execution(_KEY) is None  # the INSERT rolled back

    def test_write_txn_error_rolls_back_and_reraises(self, store, monkeypatch) -> None:
        # `_write_txn` (the heartbeat renew path): a statement failure rolls the
        # BEGIN IMMEDIATE transaction back and re-raises unchanged. The real
        # sqlite3.Connection cannot be patched per-method, so the store handle's
        # connection attribute is replaced with a recording stand-in.
        class _RecordingConn:
            def __init__(self) -> None:
                self.calls: list[str] = []

            def execute(self, sql: str, params: tuple[object, ...] = ()):
                self.calls.append(sql)
                if sql.startswith("UPDATE"):
                    raise sqlite3.OperationalError("forced failure inside renewal txn")

                class _Row:
                    rowcount = 1

                return _Row()

            def commit(self) -> None:
                self.calls.append("COMMIT")

            def rollback(self) -> None:
                self.calls.append("ROLLBACK")

            def close(self) -> None:
                real_conn.close()

        real_conn = store._conn
        conn = _RecordingConn()
        monkeypatch.setattr(store, "_conn", conn)
        with pytest.raises(sqlite3.OperationalError):
            store.renew_lease(_KEY, "owner-1")
        assert conn.calls[0] == "BEGIN IMMEDIATE"
        assert conn.calls[1].startswith(
            "UPDATE dedup_call_state SET lease_expires_epoch"
        )
        assert conn.calls[-1] == "ROLLBACK"
        assert "COMMIT" not in conn.calls
