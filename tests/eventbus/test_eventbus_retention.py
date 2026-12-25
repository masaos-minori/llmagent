"""tests/eventbus/test_eventbus_retention.py — Retention engine tests.

Covers ADR-006 Decision Details 18 to 20 and INV-19, INV-21, INV-22 for
`scripts/eventbus/retention.py`: the purge-blocker set (no age criterion), the
one-transaction purge unit with rollback, the participant registry, the
replay-floor advancement, the `retention_enabled` flag, and the dedicated
maintenance task.

Timestamps are driven through an injected ISO-8601 clock (`run_retention_cycle`
takes the clock as a callable), so every persisted timestamp a test compares is
EventBus-generated. `events.published_at` is publisher-supplied and is never a
retention input; the age tests below assert that.
"""

from __future__ import annotations

import asyncio
import sqlite3
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import (
    eventbus_auth_headers,
    eventbus_test_tokens,
    make_eventbus_client,
)

_SCHEMA_PATH = Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"

# Blockers from ADR-006 Decision Detail 19 / Plan AC-2.
BLOCKERS = (
    "unacked_participant",
    "outbox_pending",
    "outbox_failed",
    "legal_hold",
    "requeue_lineage",
)


def _fixed_clock(value: str = "2026-11-29T00:00:00Z") -> Callable[[], str]:
    """Return a constant ISO-8601 clock for `run_retention_cycle(clock=...)`."""
    return lambda: value


@pytest.fixture()
def db(tmp_path: Path) -> Any:
    """Open a fresh EventBus database built from `scripts/eventbus/schema.sql`."""
    from eventbus.db_conn import open_db

    conn = open_db(str(tmp_path / "retention.sqlite"))
    yield conn
    conn.close()


def _insert_event(
    conn: sqlite3.Connection,
    event_id: str,
    *,
    topic: str = "t",
    published_at: str = "2026-01-01T00:00:00Z",
    dlq_at: str | None = None,
    redelivered_from: str | None = None,
) -> int:
    """Insert one Event and return its assigned seq."""
    cur = conn.execute(
        "INSERT INTO events (event_id, topic, payload, producer, published_at, "
        "dlq_at, redelivered_from) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            event_id,
            topic,
            '{"k": 1}',
            "producer-A",
            published_at,
            dlq_at,
            redelivered_from,
        ),
    )
    conn.commit()
    lastrowid = cur.lastrowid
    assert lastrowid is not None  # events.seq is INTEGER PRIMARY KEY AUTOINCREMENT
    return int(lastrowid)


def _participant(
    conn: sqlite3.Connection, consumer_id: str, status: str = "active"
) -> None:
    """Insert a retention_participants row."""
    conn.execute(
        "INSERT INTO retention_participants (consumer_id, status, registered_at, updated_at) "
        "VALUES (?, ?, ?, ?)",
        (consumer_id, status, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.commit()


def _registry_row(conn: sqlite3.Connection, consumer_id: str) -> tuple[Any, ...] | None:
    """Read the persisted participant fields for one consumer."""
    row = conn.execute(
        "SELECT status, registered_at, updated_at FROM retention_participants "
        "WHERE consumer_id = ?",
        (consumer_id,),
    ).fetchone()
    return None if row is None else tuple(row)


def _delivery(
    conn: sqlite3.Connection, consumer_id: str, event_id: str, acked: int
) -> None:
    """Insert a consumer_delivery row with the given ACK state."""
    conn.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked) VALUES (?, ?, ?)",
        (consumer_id, event_id, acked),
    )
    conn.commit()


def _offset(conn: sqlite3.Connection, consumer_id: str, offset: int) -> None:
    """Insert a consumer_offsets row."""
    conn.execute(
        "INSERT INTO consumer_offsets (consumer_id, offset) VALUES (?, ?)",
        (consumer_id, offset),
    )
    conn.commit()


def _outbox(conn: sqlite3.Connection, event_id: str, status: str = "pending") -> None:
    """Insert a dlq_outbox row for the Event."""
    conn.execute(
        "INSERT INTO dlq_outbox (event_id, requested_at, status) VALUES (?, ?, ?)",
        (event_id, "2026-01-01T00:00:00Z", status),
    )
    conn.commit()


def _legal_hold(conn: sqlite3.Connection, value: int) -> None:
    """Set the persisted legal-hold flag on the single retention_state row."""
    conn.execute(
        "INSERT INTO retention_state (id, legal_hold) VALUES (1, ?) "
        "ON CONFLICT(id) DO UPDATE SET legal_hold = excluded.legal_hold",
        (value,),
    )
    conn.commit()


def _row_counts(conn: sqlite3.Connection, event_id: str) -> dict[str, int]:
    """Count the rows the purge unit owns for one Event."""
    counts: dict[str, int] = {}
    for table in ("events", "consumer_delivery", "dlq_outbox"):
        counts[table] = int(
            conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE event_id = ?",  # nosec B608 — fixed table names, value parameterized
                (event_id,),
            ).fetchone()[0]
        )
    return counts


def _apply_blocker(conn: sqlite3.Connection, blocker: str, event_id: str) -> None:
    """Put one Event into the state the named blocker describes."""
    if blocker == "unacked_participant":
        _participant(conn, "consumer-A", "active")
        _delivery(conn, "consumer-A", event_id, 0)
    elif blocker == "outbox_pending":
        _outbox(conn, event_id, "pending")
    elif blocker == "outbox_failed":
        _outbox(conn, event_id, "failed")
    elif blocker == "legal_hold":
        _legal_hold(conn, 1)
    elif blocker == "requeue_lineage":
        conn.execute(
            "UPDATE events SET dlq_at = ? WHERE event_id = ?",
            ("2026-02-01T00:00:00Z", event_id),
        )
        _outbox(conn, event_id, "pending")
    else:  # pragma: no cover — parametrization guard
        raise AssertionError(f"unknown blocker: {blocker}")


def _clear_blocker(conn: sqlite3.Connection, blocker: str, event_id: str) -> None:
    """Resolve the named blocker, leaving the Event otherwise unchanged.

    A terminal outbox row (`done`) is the cleared form of the DLQ blockers: the
    lineage check is judged from `dlq_at` plus the outbox status (AAL-042), and
    `dlq_at` itself is left in place to show it is not the blocker.
    """
    if blocker == "unacked_participant":
        conn.execute(
            "UPDATE consumer_delivery SET acked = 1 WHERE event_id = ?", (event_id,)
        )
    elif blocker in ("outbox_pending", "outbox_failed", "requeue_lineage"):
        conn.execute(
            "UPDATE dlq_outbox SET status = 'done' WHERE event_id = ?", (event_id,)
        )
    elif blocker == "legal_hold":
        _legal_hold(conn, 0)
    conn.commit()


class TestRetentionEligibility:
    """Each approved blocker keeps an Event retained, and each clears (INV-19)."""

    @pytest.mark.parametrize("blocker", BLOCKERS)
    def test_blocker_blocks_purge(self, db: sqlite3.Connection, blocker: str) -> None:
        from eventbus import retention

        event_id = "evt-blocked"
        _insert_event(db, event_id)
        _apply_blocker(db, blocker, event_id)

        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "no_eligible_event", "purged_seq": None}
        assert _row_counts(db, event_id) == {
            "events": 1,
            "consumer_delivery": 1 if blocker == "unacked_participant" else 0,
            "dlq_outbox": 1
            if blocker in ("outbox_pending", "outbox_failed", "requeue_lineage")
            else 0,
        }
        state = retention.get_retention_state(db)
        assert state["last_retention_result"] == "no_eligible_event"
        assert state["last_retention_at"] == "2026-11-29T00:00:00Z"
        assert state["earliest_available_seq"] == 0

    @pytest.mark.parametrize("blocker", BLOCKERS)
    def test_cleared_blocker_allows_purge(
        self, db: sqlite3.Connection, blocker: str
    ) -> None:
        from eventbus import retention

        event_id = "evt-cleared"
        seq = _insert_event(db, event_id)
        _apply_blocker(db, blocker, event_id)
        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == (
            "no_eligible_event"
        )

        _clear_blocker(db, blocker, event_id)
        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "ok", "purged_seq": seq}
        assert _row_counts(db, event_id) == {
            "events": 0,
            "consumer_delivery": 0,
            "dlq_outbox": 0,
        }
        assert retention.get_earliest_available_seq(db) == seq + 1

    def test_offset_alone_is_not_acknowledgement_evidence(
        self, db: sqlite3.Connection
    ) -> None:
        """A stored offset past an Event does not clear it without an acked row."""
        from eventbus import retention

        event_id = "evt-offset-only"
        _insert_event(db, event_id)
        _participant(db, "consumer-A", "active")
        _offset(db, "consumer-A", 999)

        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == (
            "no_eligible_event"
        )
        assert _row_counts(db, event_id)["events"] == 1

    def test_eligibility_is_oldest_first_by_seq(self, db: sqlite3.Connection) -> None:
        from eventbus import retention

        first = _insert_event(db, "evt-1")
        _insert_event(db, "evt-2")

        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "ok", "purged_seq": first}
        assert _row_counts(db, "evt-2")["events"] == 1

    def test_event_is_purgeable_with_no_registered_participant(
        self, db: sqlite3.Connection
    ) -> None:
        """ADR-006 Decision Detail 19: with no registered retention participant nothing blocks a
        purge, so an Event is purge-eligible once no other blocker applies."""
        from eventbus import retention

        seq = _insert_event(db, "evt-solo")
        participants = db.execute(
            "SELECT COUNT(*) FROM retention_participants"
        ).fetchone()[0]
        assert participants == 0

        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "ok", "purged_seq": seq}
        assert _row_counts(db, "evt-solo")["events"] == 0


class TestNoAgeCriterion:
    """Age never gates eligibility: only the blocker set does (INV-19, UNK-04)."""

    def test_eligibility_query_never_reads_published_at(self) -> None:
        from eventbus import retention

        assert "published_at" not in retention._ELIGIBLE_EVENT_SQL
        assert "published_at" not in retention._BLOCKED_COUNT_SQL

    def test_publisher_timestamp_does_not_choose_the_candidate(
        self, db: sqlite3.Connection
    ) -> None:
        """The newest-published Event is purged first: selection follows `seq`."""
        from eventbus import retention

        newest = _insert_event(
            db, "evt-newest-published", published_at="2099-01-01T00:00:00Z"
        )
        _insert_event(db, "evt-oldest-published", published_at="1970-01-01T00:00:00Z")

        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "ok", "purged_seq": newest}
        assert _row_counts(db, "evt-oldest-published")["events"] == 1

    def test_age_alone_never_purges_a_blocked_event(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import retention

        event_id = "evt-ancient-blocked"
        _insert_event(db, event_id, published_at="1970-01-01T00:00:00Z")
        _participant(db, "consumer-A", "active")
        _delivery(db, "consumer-A", event_id, 0)

        for _ in range(3):
            assert retention.run_retention_cycle(db, clock=_fixed_clock())[
                "status"
            ] == ("no_eligible_event")
        assert _row_counts(db, event_id)["events"] == 1


class TestPurgeUnit:
    """One Event and its dependent rows leave in one transaction (INV-21)."""

    def test_purge_removes_the_whole_unit(self, db: sqlite3.Connection) -> None:
        from eventbus import retention

        event_id = "evt-unit"
        seq = _insert_event(db, event_id)
        _insert_event(db, "evt-other")
        _participant(db, "consumer-A", "active")
        _delivery(db, "consumer-A", event_id, 1)
        _participant(db, "consumer-B", "active")
        _delivery(db, "consumer-B", event_id, 1)
        _outbox(db, event_id, "done")
        _offset(db, "consumer-A", seq)

        result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "ok", "purged_seq": seq}
        assert _row_counts(db, event_id) == {
            "events": 0,
            "consumer_delivery": 0,
            "dlq_outbox": 0,
        }
        assert _row_counts(db, "evt-other")["events"] == 1
        # Purge never changes a consumer offset.
        offset = db.execute(
            "SELECT offset FROM consumer_offsets WHERE consumer_id = ?", ("consumer-A",)
        ).fetchone()
        assert int(offset["offset"]) == seq

    def test_terminal_dlq_state_leaves_with_the_purge_unit(
        self, db: sqlite3.Connection
    ) -> None:
        """A `done` outbox row is not a blocker and is deleted with its Event."""
        from eventbus import retention

        event_id = "evt-dlq-done"
        seq = _insert_event(db, event_id, dlq_at="2026-02-01T00:00:00Z")
        _outbox(db, event_id, "done")

        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": seq,
        }
        assert _row_counts(db, event_id) == {
            "events": 0,
            "consumer_delivery": 0,
            "dlq_outbox": 0,
        }

    def test_floor_advances_only_past_contiguously_purged_seq(
        self, db: sqlite3.Connection
    ) -> None:
        """A gap below the floor keeps the floor below the gap (INV-20)."""
        from eventbus import retention

        first = _insert_event(db, "evt-1")
        blocked = _insert_event(db, "evt-2")
        _outbox(db, "evt-2", "pending")
        later = _insert_event(db, "evt-3")

        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": first,
        }
        assert retention.get_earliest_available_seq(db) == first + 1

        # evt-2 is held, but evt-3 is eligible: purging it must not claim that
        # evt-2 is gone, so the floor stays below the gap.
        assert blocked > 0 and later > blocked
        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": later,
        }
        assert _row_counts(db, "evt-3")["events"] == 0
        assert retention.get_earliest_available_seq(db) == first + 1

        # Only evt-2 remains and it is still held.
        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == (
            "no_eligible_event"
        )
        assert retention.get_earliest_available_seq(db) == first + 1

        db.execute("UPDATE dlq_outbox SET status = 'done' WHERE event_id = 'evt-2'")
        db.commit()
        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": blocked,
        }
        assert retention.get_earliest_available_seq(db) == blocked + 1

    def test_cycle_records_result_and_time(self, db: sqlite3.Connection) -> None:
        from eventbus import retention

        _insert_event(db, "evt-recorded")
        retention.run_retention_cycle(db, clock=_fixed_clock("2026-11-29T05:00:00Z"))

        state = retention.get_retention_state(db)
        assert state["last_retention_result"] == "ok"
        assert state["last_retention_at"] == "2026-11-29T05:00:00Z"

    def test_rollback_keeps_every_row_of_the_unit(self, db: sqlite3.Connection) -> None:
        """A failure inside the purge transaction leaves the unit intact."""
        from eventbus import retention

        event_id = "evt-rollback"
        _insert_event(db, event_id)
        _participant(db, "consumer-A", "active")
        _delivery(db, "consumer-A", event_id, 1)
        _outbox(db, event_id, "done")
        db.execute(
            "CREATE TRIGGER block_event_delete BEFORE DELETE ON events "
            "BEGIN SELECT RAISE(ABORT, 'test-blocked delete'); END"
        )
        db.commit()

        result = retention.run_retention_cycle(
            db, clock=_fixed_clock("2026-11-29T06:00:00Z")
        )

        assert result == {"status": "failed", "purged_seq": None}
        assert _row_counts(db, event_id) == {
            "events": 1,
            "consumer_delivery": 1,
            "dlq_outbox": 1,
        }
        state = retention.get_retention_state(db)
        assert state["last_retention_result"] == "failed"
        assert state["last_retention_at"] == "2026-11-29T06:00:00Z"
        assert state["earliest_available_seq"] == 0

        db.execute("DROP TRIGGER block_event_delete")
        db.commit()
        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == "ok"


class TestParticipantRegistry:
    """Registry state drives blocking; registration rides the first ACK (AAL-042)."""

    def test_decommissioned_participant_does_not_block(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import retention

        event_id = "evt-decommissioned"
        seq = _insert_event(db, event_id)
        _participant(db, "consumer-A", "decommissioned")

        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": seq,
        }

    def test_decommissioned_active_pair_blocks_only_the_active_one(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import retention

        event_id = "evt-mixed-registry"
        _insert_event(db, event_id)
        _participant(db, "consumer-gone", "decommissioned")
        _participant(db, "consumer-here", "active")

        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == (
            "no_eligible_event"
        )

    def test_first_successful_ack_registers_an_active_participant(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import delivery_repo

        event_id = "evt-register"
        _insert_event(db, event_id)

        found, newly_acked, _ = delivery_repo.ack_event_for_consumer(
            db, event_id, "consumer-A", "2026-03-01T00:00:00Z"
        )

        assert (found, newly_acked) == (True, True)
        row = db.execute(
            "SELECT status, registered_at, updated_at FROM retention_participants "
            "WHERE consumer_id = ?",
            ("consumer-A",),
        ).fetchone()
        assert row is not None
        assert row["status"] == "active"
        assert row["registered_at"] == "2026-03-01T00:00:00Z"

    def test_reack_does_not_rewrite_registration_or_reactivate(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import delivery_repo

        event_id = "evt-reack"
        _insert_event(db, event_id)
        _insert_event(db, "evt-reack-2")
        delivery_repo.ack_event_for_consumer(
            db, event_id, "consumer-A", "2026-03-01T00:00:00Z"
        )
        db.execute(
            "UPDATE retention_participants SET status = 'decommissioned' WHERE consumer_id = ?",
            ("consumer-A",),
        )
        db.commit()

        delivery_repo.ack_event_for_consumer(
            db, "evt-reack-2", "consumer-A", "2026-04-01T00:00:00Z"
        )

        row = db.execute(
            "SELECT status, registered_at, updated_at FROM retention_participants "
            "WHERE consumer_id = ?",
            ("consumer-A",),
        ).fetchone()
        assert row["status"] == "decommissioned"
        assert row["registered_at"] == "2026-03-01T00:00:00Z"

    def test_rejected_ack_registers_nothing(self, db: sqlite3.Connection) -> None:
        """Unknown and DLQ events write no registry row (registration is per ACK)."""
        from eventbus import delivery_repo

        _insert_event(db, "evt-dlq-ack", dlq_at="2026-02-01T00:00:00Z")

        assert delivery_repo.ack_event_for_consumer(
            db, "evt-missing", "consumer-A", "2026-03-01T00:00:00Z"
        ) == (False, False, None)
        assert delivery_repo.ack_event_for_consumer(
            db, "evt-dlq-ack", "consumer-A", "2026-03-01T00:00:00Z"
        ) == (True, False, None)
        assert (
            db.execute("SELECT COUNT(*) FROM retention_participants").fetchone()[0] == 0
        )


class TestStateReadFailure:
    """A failing state read is a failed cycle, not an exception that ends the task."""

    @pytest.mark.parametrize("floor", [None, 7])
    def test_state_read_error_is_a_failed_cycle(
        self, db: Any, monkeypatch: pytest.MonkeyPatch, floor: int | None
    ) -> None:
        from eventbus import retention

        if floor is not None:
            db.execute(
                "INSERT INTO retention_state (id, earliest_available_seq) VALUES (1, ?)",
                (floor,),
            )
            db.commit()

        def _raise(conn: sqlite3.Connection) -> dict[str, Any]:
            raise sqlite3.OperationalError("database is locked")

        with monkeypatch.context() as patched:
            patched.setattr(retention, "get_retention_state", _raise)
            result = retention.run_retention_cycle(db, clock=_fixed_clock())

        assert result == {"status": "failed", "purged_seq": None}
        state = retention.get_retention_state(db)
        assert state["last_retention_result"] == "failed"
        assert state["earliest_available_seq"] == (floor or 0)


class TestRetentionTask:
    """The dedicated task obeys `retention_enabled` and joins shutdown (INV-22)."""

    def _config(self, tmp_path: Path, *, enabled: bool, interval: float = 0.05) -> Any:
        from eventbus.config import EventBusConfig

        return EventBusConfig(
            port=8015,
            db_path=str(tmp_path / "eventbus.sqlite"),
            storage_dir=str(tmp_path / "storage"),
            deadletter_dir=str(tmp_path / "deadletter"),
            max_retry=3,
            retention_enabled=enabled,
            retention_interval_seconds=interval,
            **eventbus_test_tokens("test-token"),
        )

    def _wire(self, monkeypatch: pytest.MonkeyPatch, cfg: Any) -> Any:
        from eventbus import app as eb_app

        monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
        monkeypatch.setattr(eb_app, "get_schema_path", lambda: _SCHEMA_PATH)
        return eb_app

    @pytest.mark.asyncio
    async def test_retention_task_is_separate_and_stops_with_lifespan(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        eb_app = self._wire(monkeypatch, self._config(tmp_path, enabled=True))

        async with eb_app.lifespan(eb_app.app) as _:
            task = eb_app.app.state.retention_task
            assert task is not None
            assert not task.done()
            assert task is not eb_app.app.state.dlq_task
            assert task is not eb_app.app.state.authz_sweep_task

        assert task.done()

    @pytest.mark.asyncio
    async def test_disabled_flag_runs_no_purge(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        eb_app = self._wire(monkeypatch, self._config(tmp_path, enabled=False))

        async with eb_app.lifespan(eb_app.app):
            db = eb_app.app.state.db
            _insert_event(db, "evt-kept")
            await asyncio.sleep(0.2)
            assert _row_counts(db, "evt-kept")["events"] == 1
            assert db.execute("SELECT COUNT(*) FROM retention_state").fetchone()[0] == 0

    @pytest.mark.asyncio
    async def test_enabled_task_purges_and_advances_the_floor(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from eventbus import retention

        eb_app = self._wire(monkeypatch, self._config(tmp_path, enabled=True))

        async with eb_app.lifespan(eb_app.app):
            db = eb_app.app.state.db
            seq = _insert_event(db, "evt-task-purged")
            for _ in range(100):
                if retention.get_earliest_available_seq(db) >= seq + 1:
                    break
                await asyncio.sleep(0.05)
            assert _row_counts(db, "evt-task-purged")["events"] == 0
            state = retention.get_retention_state(db)
            assert state["earliest_available_seq"] >= seq + 1
            assert state["last_retention_result"] == "ok"

    @pytest.mark.asyncio
    async def test_shutdown_waits_for_an_inflight_cycle(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Shutdown joins the running cycle before closing the connection."""
        from eventbus import retention

        cfg = self._config(tmp_path, enabled=True)
        eb_app = self._wire(monkeypatch, cfg)

        started = threading.Event()
        release = threading.Event()
        real_cycle = retention.run_retention_cycle

        def blocking_cycle(conn: sqlite3.Connection) -> dict[str, Any]:
            started.set()
            release.wait(timeout=5)
            return real_cycle(conn)

        monkeypatch.setattr(retention, "run_retention_cycle", blocking_cycle)

        async with eb_app.lifespan(eb_app.app):
            db = eb_app.app.state.db
            _insert_event(db, "evt-inflight")
            started_now = await asyncio.to_thread(started.wait, 5)
            assert started_now, "retention cycle did not start within the timeout"
            # Exiting here runs the lifespan shutdown while the cycle is in flight.
            release.set()

        assert eb_app.app.state.retention_task.done()
        verify = sqlite3.connect(str(cfg.db_path))
        try:
            count = verify.execute(
                "SELECT COUNT(*) FROM events WHERE event_id = ?", ("evt-inflight",)
            ).fetchone()[0]
        finally:
            verify.close()
        assert count == 0, "the in-flight cycle was cut off instead of joined"


ADMIN_HEADERS = {"Authorization": "Bearer retention-admin-tok"}


@pytest.fixture()
def admin_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """TestClient with a dedicated admin_token, so ADMIN-gating is real.

    Same pattern as `test_admin_topics_authorization.admin_client`: a distinct
    admin_token and a consumer_token no test presents, so a 403 proves the gate.
    """
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8017,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="unused-shared-superuser-tok",
        admin_token="retention-admin-tok",
        consumer_token="retention-consumer-tok",
        consumer_authorization={"consumer-A": ["t"]},
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as client:
        yield client


def _admin_db() -> Any:
    """The lifespan-owned EventBus connection behind the admin client."""
    from eventbus import app as eb_app

    return eb_app.app.state.db


def _decommission(client: TestClient, consumer_id: str, body: Any = None) -> Any:
    return client.post(
        f"/admin/consumers/{consumer_id}/decommission",
        json=body if body is not None else {},
        headers=ADMIN_HEADERS,
    )


class TestDecommissionEndpoint:
    """POST /admin/consumers/{consumer_id}/decommission (ADR-006 Decision Detail 18)."""

    def test_active_participant_is_decommissioned(
        self, admin_client: TestClient
    ) -> None:
        db = _admin_db()
        _participant(db, "consumer-A", "active")

        resp = _decommission(admin_client, "consumer-A")

        assert resp.status_code == 200
        assert resp.json() == {
            "consumer_id": "consumer-A",
            "status": "decommissioned",
            "changed": True,
        }
        row = db.execute(
            "SELECT status, updated_at FROM retention_participants WHERE consumer_id = ?",
            ("consumer-A",),
        ).fetchone()
        assert row["status"] == "decommissioned"
        assert row["updated_at"]  # EventBus-generated timestamp

    def test_second_call_reports_no_change(self, admin_client: TestClient) -> None:
        db = _admin_db()
        _participant(db, "consumer-A", "active")
        _decommission(admin_client, "consumer-A")

        resp = _decommission(admin_client, "consumer-A")

        assert resp.status_code == 200
        assert resp.json()["changed"] is False

    def test_unknown_consumer_is_404_and_inserts_nothing(
        self, admin_client: TestClient
    ) -> None:
        resp = _decommission(admin_client, "consumer-absent")

        assert resp.status_code == 404
        assert "consumer not found" in resp.json()["detail"]
        count = (
            _admin_db()
            .execute("SELECT COUNT(*) FROM retention_participants")
            .fetchone()[0]
        )
        assert count == 0

    def test_body_with_keys_is_422(self, admin_client: TestClient) -> None:
        db = _admin_db()
        _participant(db, "consumer-A", "active")

        resp = _decommission(admin_client, "consumer-A", {"status": "decommissioned"})

        assert resp.status_code == 422
        assert "unexpected request body keys" in resp.json()["detail"]

    @pytest.mark.parametrize("raw", [b"", b"not json", b"[1]", b'"text"'])
    def test_non_object_body_is_422(self, admin_client: TestClient, raw: bytes) -> None:
        resp = admin_client.post(
            "/admin/consumers/consumer-A/decommission",
            content=raw,
            headers={**ADMIN_HEADERS, "Content-Type": "application/json"},
        )

        assert resp.status_code == 422
        assert "must be a JSON object" in resp.json()["detail"]

    def test_non_admin_token_is_rejected(self, admin_client: TestClient) -> None:
        resp = admin_client.post(
            "/admin/consumers/consumer-A/decommission",
            json={},
            headers={"Authorization": "Bearer retention-consumer-tok"},
        )

        assert resp.status_code == 403


class TestRetainedHistoryBounds:
    """`get_latest_available_seq` is the documented upper bound of the retained
    history."""

    def test_bound_is_the_highest_seq_still_retained(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import retention

        _insert_event(db, "evt-bound-low")
        highest = _insert_event(db, "evt-bound-high")

        assert retention.get_latest_available_seq(db) == highest
        stored = db.execute("SELECT MAX(seq) FROM events").fetchone()[0]
        assert retention.get_latest_available_seq(db) == stored

    def test_empty_store_reports_the_documented_no_purge_state(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import retention

        assert retention.get_latest_available_seq(db) == 0

    def test_bound_moves_only_when_a_purge_removes_the_highest_event(
        self, db: sqlite3.Connection
    ) -> None:
        from eventbus import delivery_repo, retention

        low = _insert_event(db, "evt-bound-low")
        high = _insert_event(db, "evt-bound-high")

        # An ordinary ACK leaves the Event in `events`, so the bound does not move.
        delivery_repo.ack_event_for_consumer(
            db, "evt-bound-high", "consumer-A", "2026-03-01T00:00:00Z"
        )
        assert retention.get_latest_available_seq(db) == high

        # The first cycle purges the eligible Event: `evt-bound-high` is acked,
        # while `evt-bound-low` is held by the participant that first ACK registered.
        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": high,
        }
        assert retention.get_latest_available_seq(db) == low

        # The participant that first ACK registered still holds the remaining Event,
        # so the bound does not move until a purge removes it.
        assert retention.run_retention_cycle(db, clock=_fixed_clock())["status"] == (
            "no_eligible_event"
        )
        assert retention.get_latest_available_seq(db) == low

        # The cycle that removes the last retained Event reports the documented
        # no-purge state.
        delivery_repo.ack_event_for_consumer(
            db, "evt-bound-low", "consumer-A", "2026-03-02T00:00:00Z"
        )
        assert retention.run_retention_cycle(db, clock=_fixed_clock()) == {
            "status": "ok",
            "purged_seq": low,
        }
        assert retention.get_latest_available_seq(db) == 0


class TestParticipantStabilityAcrossLifecycleEvents:
    """A subscriber disconnect and a restart leave `retention_participants`
    unchanged."""

    def test_subscriber_disconnect_leaves_the_registry_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with make_eventbus_client(
            tmp_path, monkeypatch, sse_idle_timeout=1.0
        ) as client:
            db = client.app.state.db
            _participant(db, "consumer-A", "active")
            before = _registry_row(db, "consumer-A")

            resp = client.post(
                "/publish",
                json={
                    "event_id": "3f2b6c9e-1d4a-4b5c-8e6f-7a0b1c2d3e4f",
                    "topic": "t",
                    "payload": {},
                    "producer": "p",
                    "published_at": "2026-01-01T00:00:00Z",
                },
            )
            assert resp.status_code == 200

            # Closing the stream mid-delivery is the client disconnect the route
            # logs; the route never writes the participant registry.
            with client.stream(
                "GET",
                "/subscribe",
                params={"topic": "t", "consumer_id": "consumer-A"},
                headers=eventbus_auth_headers("consumer"),
            ) as stream:
                for line in stream.iter_lines():
                    if line.startswith("id:"):
                        break

            assert _registry_row(db, "consumer-A") == before
            assert (
                db.execute("SELECT COUNT(*) FROM retention_participants").fetchone()[0]
                == 1
            )

    def test_restart_leaves_the_registry_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with make_eventbus_client(tmp_path, monkeypatch) as client:
            db = client.app.state.db
            _participant(db, "consumer-A", "active")
            before = _registry_row(db, "consumer-A")

        # Leaving the context manager is the service stop; re-entering it on the
        # same database is the restart, which recreates app state only.
        with make_eventbus_client(tmp_path, monkeypatch) as client:
            db = client.app.state.db
            assert _registry_row(db, "consumer-A") == before
            assert (
                db.execute("SELECT COUNT(*) FROM retention_participants").fetchone()[0]
                == 1
            )


class TestEventbusCheckConstraints:
    """CHECK constraints of `schema.sql`, pinned with violation attempts.

    Owning layer: the retention and outbox code writes only the documented
    statuses and the singleton row (Python primary); the DDL CHECK is the
    backstop pinned here. The `db` fixture applies the production schema.
    """

    def test_outbox_status_outside_vocabulary_is_refused(self, db: Any) -> None:
        _insert_event(db, "e1")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            _outbox(db, "e1", status="closed")
        _outbox(db, "e1")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            db.execute("UPDATE dlq_outbox SET status = 'closed' WHERE event_id = 'e1'")
        assert db.execute("SELECT status FROM dlq_outbox").fetchone()[0] == "pending"

    def test_participant_status_outside_vocabulary_is_refused(self, db: Any) -> None:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            _participant(db, "c1", status="retired")
        _participant(db, "c1")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            db.execute(
                "UPDATE retention_participants SET status = 'retired'"
                " WHERE consumer_id = 'c1'"
            )
        row = _registry_row(db, "c1")
        assert row is not None
        assert row[0] == "active"

    def test_retention_state_is_a_singleton(self, db: Any) -> None:
        _legal_hold(db, 0)
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            db.execute("INSERT INTO retention_state (id) VALUES (2)")
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            db.execute("UPDATE retention_state SET id = 2 WHERE id = 1")
        assert [r[0] for r in db.execute("SELECT id FROM retention_state")] == [1]
