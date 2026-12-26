"""tests/eventbus/test_eventbus_replay_floor.py — Replay-floor contract tests.

ADR-006 Decision Details 18 to 20, INV-20, and Plan AC-3 for the two consumer
routes: a start position below the persisted `retention_state.earliest_available_seq`
floor is rejected with HTTP 410 and the fixed body
`{"error": "replay_position_expired", "requested_seq": <n>,
"earliest_available_seq": <floor>}`; a position at or above the floor behaves
exactly as before; rejection never writes `consumer_offsets`; and the floor
moves only through a real purge cycle (`run_retention_cycle`), never through a
request.

Boundary semantics locked here (documents 06 and 07):

- `/replay` compares the request cursor: `since_seq < floor` is 410.
- `/subscribe` compares the resolved start position (`since_seq + 1`, the
  stored resume position itself, or `Last-Event-ID + 1`), so a subscription
  whose start position is exactly the floor still delivers the oldest retained
  Event.
- The fallback floor is 0: with no seeded `retention_state` row and retention
  disabled (the default config), both routes behave as they did before the
  floor existed (Plan AC-3 "default floor is 0").

Floors are seeded by writing `retention_state` directly; no floor value is
stubbed (document 10 Method).
"""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import eventbus_auth_headers

_CONSUMER_ID = "consumer-A"
_TOPIC = "test.topic"


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """TestClient over the production lifespan with a short SSE idle timeout."""
    from tests.eventbus.eventbus_helpers import make_eventbus_client

    with make_eventbus_client(
        tmp_path, monkeypatch, sse_idle_timeout=0.5
    ) as test_client:
        yield test_client


def _db() -> Any:
    """The lifespan-owned EventBus connection (same pattern as existing tests)."""
    from eventbus import app as eb_app

    return eb_app.app.state.db


def _publish(client: TestClient) -> int:
    """Publish one Event and return its assigned seq."""
    body = {
        "event_id": str(uuid.uuid4()),
        "topic": _TOPIC,
        "payload": {"x": 1},
        "producer": "p1",
        "published_at": "2026-06-22T12:00:00Z",
    }
    resp = client.post(
        "/publish", json=body, headers=eventbus_auth_headers("publisher")
    )
    assert resp.status_code == 200
    return int(resp.json()["seq"])


def _seed_floor(value: int) -> None:
    """Seed `retention_state.earliest_available_seq` (no stubbing)."""
    db = _db()
    db.execute(
        "INSERT INTO retention_state (id, earliest_available_seq) VALUES (1, ?) "
        "ON CONFLICT(id) DO UPDATE SET earliest_available_seq = excluded.earliest_available_seq",
        (value,),
    )
    db.commit()


def _seed_offset(consumer_id: str, offset: int) -> None:
    """Seed a `consumer_offsets` row for the stored-resume path."""
    db = _db()
    db.execute(
        "INSERT INTO consumer_offsets (consumer_id, offset) VALUES (?, ?) "
        "ON CONFLICT(consumer_id) DO UPDATE SET offset = excluded.offset",
        (consumer_id, offset),
    )
    db.commit()


def _offset_value(consumer_id: str) -> int | None:
    db = _db()
    row = db.execute(
        "SELECT offset FROM consumer_offsets WHERE consumer_id = ?", (consumer_id,)
    ).fetchone()
    return int(row["offset"]) if row else None


def _replay(client: TestClient, since_seq: int) -> Any:
    return client.get(
        f"/replay?since_seq={since_seq}&format=json",
        headers=eventbus_auth_headers("operator"),
    )


def _subscribe(
    client: TestClient,
    *,
    since_seq: int | None = None,
    last_event_id: str | None = None,
) -> Any:
    query = f"/subscribe?consumer_id={_CONSUMER_ID}&topic={_TOPIC}"
    if since_seq is not None:
        query += f"&since_seq={since_seq}"
    headers = dict(eventbus_auth_headers("consumer"))
    if last_event_id is not None:
        headers["Last-Event-ID"] = last_event_id
    return client.get(query, headers=headers, timeout=5.0)


def _assert_expired(resp: Any, requested_seq: int, floor: int) -> None:
    """410 with the fixed AC-3 body and nothing else in it."""
    assert resp.status_code == 410
    assert resp.json() == {
        "error": "replay_position_expired",
        "requested_seq": requested_seq,
        "earliest_available_seq": floor,
    }


class TestDefaultFloor:
    """Floor 0 (no `retention_state` row, retention disabled) changes nothing."""

    def test_replay_default_floor_zero(self, client: TestClient) -> None:
        for _ in range(2):
            _publish(client)

        resp = _replay(client, 0)

        assert resp.status_code == 200
        assert resp.json()["total"] == 2

    def test_subscribe_default_floor_zero(self, client: TestClient) -> None:
        first = _publish(client)

        resp = _subscribe(client, since_seq=0)

        assert resp.status_code == 200
        assert f"id:{first}" in resp.text


class TestReplayFloor:
    """`/replay`: since_seq below the floor is 410; at or above it is unchanged."""

    def test_since_seq_below_floor_returns_410(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)

        _assert_expired(_replay(client, 2), requested_seq=2, floor=3)

    def test_since_seq_at_and_above_floor_unchanged(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)

        at = _replay(client, 3)
        above = _replay(client, 4)

        assert at.status_code == 200
        assert [int(item["seq"]) for item in at.json()["items"]] == [4]
        assert above.status_code == 200
        assert above.json()["items"] == []

    def test_rejection_writes_no_consumer_offsets(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)
        _seed_offset(_CONSUMER_ID, 1)

        _assert_expired(_replay(client, 2), requested_seq=2, floor=3)

        assert _offset_value(_CONSUMER_ID) == 1

    def test_successful_replay_leaves_all_consumer_offsets_unchanged(
        self, client: TestClient
    ) -> None:
        """ADR-006 Replay Contract / INV-20 (REQ-004/AC-4): a successful `/replay` — cursor at the floor and above it — mutates no `consumer_offsets` row, in count or values."""

        def _snapshot() -> list[tuple[str, int]]:
            rows = (
                _db()
                .execute(
                    "SELECT consumer_id, offset FROM consumer_offsets ORDER BY consumer_id"
                )
                .fetchall()
            )
            return [(str(row["consumer_id"]), int(row["offset"])) for row in rows]

        for _ in range(4):
            _publish(client)
        _seed_floor(3)
        _seed_offset(_CONSUMER_ID, 5)
        _seed_offset("consumer-B", 2)  # collateral-write probe: never requested

        before = _snapshot()
        assert before == [("consumer-A", 5), ("consumer-B", 2)]

        at_floor = _replay(client, 3)
        assert at_floor.status_code == 200
        # /replay's since_seq is an exclusive cursor: seq > since_seq
        # (scripts/eventbus/replay_route.py:23-26).
        assert [int(item["seq"]) for item in at_floor.json()["items"]] == [4]
        assert _snapshot() == before

        above_floor = _replay(client, 4)
        assert above_floor.status_code == 200
        assert above_floor.json()["items"] == []
        assert _snapshot() == before


class TestSubscribeFloor:
    """`/subscribe`: every below-floor start-position path is 410 (three paths)."""

    def test_query_since_seq_below_floor(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)

        # start_position = 1 + 1 = 2 < 3.
        _assert_expired(_subscribe(client, since_seq=1), requested_seq=2, floor=3)

    def test_stored_resume_position_below_floor(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)
        _seed_offset(_CONSUMER_ID, 1)

        # No since_seq and no Last-Event-ID: the stored resume position 1 (the
        # lowest unacked seq at or below the offset) is the start position,
        # and 1 < 3.
        _assert_expired(_subscribe(client), requested_seq=1, floor=3)

        # AC-3: a rejected resume leaves the stored offset untouched.
        assert _offset_value(_CONSUMER_ID) == 1

    def test_resume_position_one_is_not_overridden_by_last_event_id(
        self, client: TestClient
    ) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)
        _seed_offset(_CONSUMER_ID, 1)

        # Resume position 1 wins over Last-Event-ID 3 (which would start at 4).
        _assert_expired(_subscribe(client, last_event_id="3"), requested_seq=1, floor=3)

    def test_start_position_reads_hold_the_db_lock(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from eventbus import delivery_repo, subscribe_route
        from eventbus.db_conn import get_db_lock

        held: list[bool] = []
        real_resume = delivery_repo.get_resume_position
        real_floor = subscribe_route.get_earliest_available_seq

        def _resume(conn: Any, consumer_id: str) -> int:
            held.append(get_db_lock().locked())
            return real_resume(conn, consumer_id)

        def _floor(conn: Any) -> int:
            held.append(get_db_lock().locked())
            return real_floor(conn)

        monkeypatch.setattr(delivery_repo, "get_resume_position", _resume)
        monkeypatch.setattr(subscribe_route, "get_earliest_available_seq", _floor)
        _publish(client)
        _seed_floor(3)

        assert _subscribe(client).status_code == 410
        assert held == [True, True]

    def test_last_event_id_below_floor(self, client: TestClient) -> None:
        for _ in range(4):
            _publish(client)
        _seed_floor(3)

        # Last-Event-ID 1 resolves the start position to 2 < 3.
        _assert_expired(_subscribe(client, last_event_id="1"), requested_seq=2, floor=3)

        assert _offset_value(_CONSUMER_ID) is None

    def test_start_position_at_floor_delivers_floor_event(
        self, client: TestClient
    ) -> None:
        _publish(client)  # seq 1: below the seeded floor
        floor_event = _publish(client)  # seq 2: the seeded floor Event itself
        _seed_floor(2)

        # start_position = 1 + 1 = 2 == floor: not expired, and the oldest
        # retained Event (seq 2) is delivered.
        resp = _subscribe(client, since_seq=1)

        assert resp.status_code == 200
        assert f"id:{floor_event}" in resp.text


class TestFloorMovesOnlyByPurge:
    """The floor advances only through real purge cycles, and rejections track it."""

    def test_floor_advances_after_one_purge_cycle(self, client: TestClient) -> None:
        from eventbus import retention

        first = _publish(client)
        second = _publish(client)
        db = _db()
        assert retention.get_earliest_available_seq(db) == 0
        assert _replay(client, 0).status_code == 200

        result = retention.run_retention_cycle(db)

        assert result["status"] == "ok"
        assert result["purged_seq"] == first
        assert retention.get_earliest_available_seq(db) == second

        # The now-below-floor cursor is rejected with the moved floor reported.
        _assert_expired(_replay(client, 0), requested_seq=0, floor=second)
        # The at-floor start position succeeds and delivers the retained Event.
        resp = _subscribe(client, since_seq=first)
        assert resp.status_code == 200
        assert f"id:{second}" in resp.text

    def test_rejected_positions_stay_rejected_across_cycles(
        self, client: TestClient
    ) -> None:
        from eventbus import retention

        for _ in range(3):
            _publish(client)
        db = _db()

        first = retention.run_retention_cycle(db)
        assert first["status"] == "ok"
        _assert_expired(_replay(client, 1), requested_seq=1, floor=2)

        second = retention.run_retention_cycle(db)
        assert second["status"] == "ok"

        # The earlier rejection stays rejected, with the current floor reported,
        # and the cursor that just became expired (2 < 3) is rejected too.
        _assert_expired(_replay(client, 1), requested_seq=1, floor=3)
        _assert_expired(_replay(client, 2), requested_seq=2, floor=3)

        # The at-floor start position succeeds: seq 3 is the oldest retained
        # Event after both cycles.
        resp = _subscribe(client, since_seq=2)
        assert resp.status_code == 200
        assert "id:3" in resp.text


def _purge(seq: int) -> None:
    """Delete one Event the way retention does, leaving the issued seq behind."""
    db = _db()
    db.execute("DELETE FROM events WHERE seq = ?", (seq,))
    db.commit()


class TestIssuedSeqBound:
    """412 means never issued, even after the Events have been purged."""

    def test_empty_store_accepts_floor_minus_one(self, client: TestClient) -> None:
        seq = _publish(client)
        _purge(seq)
        _seed_floor(seq + 1)

        assert _subscribe(client, last_event_id=str(seq)).status_code == 200
        assert _subscribe(client, last_event_id=str(seq + 1)).status_code == 412

    def test_never_used_store_rejects_a_positive_id(self, client: TestClient) -> None:
        assert _subscribe(client, last_event_id="1").status_code == 412

    def test_purged_newest_event_is_still_issued(self, client: TestClient) -> None:
        _publish(client)
        newest = _publish(client)
        _purge(newest)

        assert _subscribe(client, last_event_id=str(newest)).status_code == 200

    def test_negative_last_event_id_is_ignored(self, client: TestClient) -> None:
        _publish(client)
        _seed_floor(1)

        resp = _subscribe(client, last_event_id="-5")

        assert resp.status_code == 200
        assert "id:1\n" in resp.text


async def test_cancelled_live_stream_leaves_no_pending_task() -> None:
    """Cancelling the generator cancels both wait tasks."""
    from eventbus.subscribe_route import _Cursor, _live_events

    sub = SimpleNamespace(queue=asyncio.Queue(), disconnect=asyncio.Event())
    cfg = SimpleNamespace(sse_heartbeat_interval=60.0, sse_idle_timeout=60.0)
    stream = _live_events(MagicMock(), sub, cfg, _CONSUMER_ID, _Cursor(0))  # type: ignore[arg-type]  # — a MagicMock stands in for the request
    before = asyncio.all_tasks()
    reader = asyncio.ensure_future(anext(stream))
    await asyncio.sleep(0.01)

    reader.cancel()
    with pytest.raises(asyncio.CancelledError):
        await reader
    await asyncio.sleep(0)

    assert {t for t in asyncio.all_tasks() - before if not t.done()} == set()
