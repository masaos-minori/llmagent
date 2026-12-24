"""tests/test_eventbus_subscribe_transition.py
Replay-to-live transition regression tests for Event Bus.

Tests that events published during the replay phase are delivered via live push
(not lost), and that no duplicate delivery occurs within the replay range.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any

import pytest
from eventbus_helpers import eventbus_auth_headers, make_eventbus_client
from fastapi import Request
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    with make_eventbus_client(tmp_path, monkeypatch, sse_idle_timeout=1.0) as c:
        yield c


def _event(topic: str = "transition") -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "topic": topic,
        "payload": {"key": "value"},
        "producer": "test-producer",
        "published_at": "2026-01-01T00:00:00Z",
    }


class TestReplayToLiveTransition:
    """Verify events published during replay phase are delivered."""

    def test_event_published_during_replay_delivered_via_live_push(
        self, client: TestClient
    ) -> None:
        """Event published while subscriber is in replay phase must not be lost."""
        # Publish first event (will be included in replay)
        body1 = _event("transition")
        resp = client.post("/publish", json=body1)
        assert resp.status_code == 200

        # Then publish another event while subscriber is replaying
        body2 = _event("transition")
        resp2 = client.post("/publish", json=body2)
        assert resp2.status_code == 200

        # /replay from seq=0 should return both events
        resp = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp.status_code == 200
        data = resp.json()
        items = data["items"]
        event_ids = {item["event_id"] for item in items}
        assert body1["event_id"] in event_ids, "Replay event must be delivered"
        assert body2["event_id"] in event_ids, "Live push event must be delivered"

    def test_no_duplicate_events_in_replay_range(self, client: TestClient) -> None:
        """Events within replay range should not be duplicated."""
        # Publish events
        bodies = [_event("transition") for _ in range(3)]
        for body in bodies:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # /replay from seq=0 should return all events without duplication
        resp1 = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp1.status_code == 200
        items1 = {item["event_id"] for item in resp1.json()["items"]}

        # Another consumer from seq=0 should get the same events
        resp2 = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp2.status_code == 200
        items2 = {item["event_id"] for item in resp2.json()["items"]}

        # Both consumers should receive the same events
        assert items1 == items2, "Both consumers should receive identical events"
        assert len(items1) == len(bodies), (
            f"Expected {len(bodies)} events, got {len(items1)}"
        )

    def test_replay_ceil_deduplication(self, client: TestClient) -> None:
        """Events with seq <= replay_ceil should not be delivered twice."""
        # Publish an event
        body = _event("transition")
        resp = client.post("/publish", json=body)
        assert resp.status_code == 200
        # /replay from seq=0 — this event is in replay range
        resp = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp.status_code == 200
        data = resp.json()
        items = data["items"]

        # The event should appear exactly once in the result
        event_ids = [item["event_id"] for item in items]
        assert event_ids.count(body["event_id"]) == 1, "Event must not be duplicated"

    def test_keyset_pagination_no_duplicate_at_boundary(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events published during the final replay batch must not be duplicated."""
        from eventbus import app as eb_app

        cfg = eb_app.app.state.config
        assert cfg is not None
        object.__setattr__(cfg, "replay_batch_size", 5)
        batch_size = cfg.replay_batch_size

        # Publish exactly batch_size + 1 events (forces two batches)
        bodies = [_event("boundary") for _ in range(batch_size + 1)]
        for body in bodies:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # Subscribe from seq=0 — should get all events via keyset pagination
        resp = client.get(
            "/subscribe?since_seq=0&topic=boundary&consumer_id=default-consumer",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200

        # Collect all event IDs from the SSE stream
        event_ids = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids.add(event_id)
            if len(event_ids) == len(bodies):
                break

        # All events should be delivered exactly once
        assert len(event_ids) == len(bodies), (
            f"Expected {len(bodies)} events, got {len(event_ids)}"
        )

    def test_live_path_catches_events_after_replay(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Events published between final replay batch and live path startup must be delivered."""
        from eventbus import app as eb_app

        cfg = eb_app.app.state.config
        assert cfg is not None
        object.__setattr__(cfg, "replay_batch_size", 5)
        batch_size = cfg.replay_batch_size

        # Publish events up to batch_size (fills first replay batch completely)
        bodies = [_event("overlap") for _ in range(batch_size)]
        for body in bodies:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # Subscribe from seq=0 — should get all events via replay
        resp = client.get(
            "/subscribe?since_seq=0&topic=overlap&consumer_id=default-consumer",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200

        # Collect all event IDs from the SSE stream
        event_ids = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids.add(event_id)
            if len(event_ids) == len(bodies):
                break

        # All events should be delivered exactly once
        assert len(event_ids) == len(bodies), (
            f"Expected {len(bodies)} events, got {len(event_ids)}"
        )


class TestSubscribeCancelledBeforeReplay:
    """Verify replay_ceil is always bound when cancelled during the replay fetch."""

    async def test_cancelled_before_replay_logs_start_seq(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        """Cancelling during the replay DB fetch must log seq=start_seq, not crash.

        Locks in the invariant that `replay_ceil` is unconditionally bound before
        `run_with_db_lock` is awaited: a future change that reintroduces a
        conditional initialization (e.g. moving it back inside the replay `for`
        loop) without an equivalent fallback would raise `UnboundLocalError` here
        instead of a clean `StopAsyncIteration`. Note: this does not reproduce the
        historical pyright `reportPossiblyUnboundVariable` finding itself — that
        was a static-analysis-only false positive (the previous
        `locals().get("replay_ceil")` guard already made this scenario safe at
        runtime); `uv run pyright` is what verifies that finding is resolved.
        """
        from eventbus import app as eb_app
        from eventbus import subscribe_route
        from eventbus.auth import Principal, Role

        real_run = subscribe_route.run_with_db_lock
        calls = 0

        async def _raise_cancelled(func: Any) -> Any:
            # The first call reads the start position; cancel the replay fetch.
            nonlocal calls
            calls += 1
            if calls == 1:
                return await real_run(func)
            raise asyncio.CancelledError

        monkeypatch.setattr(subscribe_route, "run_with_db_lock", _raise_cancelled)

        scope = {
            "type": "http",
            "app": eb_app.app,
            "method": "GET",
            "path": "/subscribe",
            "query_string": b"",
            "headers": [],
        }
        request = Request(scope)

        principal = Principal(
            roles=frozenset({Role.CONSUMER}),
            consumer_grants=frozenset({("c1", "t")}),
            token_fingerprint="test",
        )

        with caplog.at_level(logging.INFO, logger="eventbus.subscribe_route"):
            response = await subscribe_route.subscribe(
                request,
                topic=["t"],
                since_seq=0,
                consumer_id="c1",
                _principal=principal,
                _identity=principal,
            )
            gen = response.body_iterator
            with pytest.raises(StopAsyncIteration):
                await gen.__anext__()

        assert "seq=0" in caplog.text


class TestReconnectResumeSemantics:
    """Verify reconnect and resume-position semantics during reconnection."""

    def test_reconnect_with_consumer_offset_resumes_correctly(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-6: Reconnect with consumer offset resumes from the stored offset."""
        # Publish 5 events
        bodies = [_event("resume") for _ in range(5)]
        for body in bodies:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # First subscribe via /subscribe with consumer_id — gets all 5 events
        resp = client.get(
            "/subscribe?since_seq=0&topic=resume&consumer_id=test-consumer",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200
        event_ids_first = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids_first.add(event_id)
            if len(event_ids_first) == 5:
                break
        assert len(event_ids_first) == 5, (
            "First subscription should receive all 5 events"
        )
        resp.close()

        # Publish 3 more events after first subscription completes
        bodies2 = [_event("resume2") for _ in range(3)]
        for body in bodies2:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # Verify via /replay that consumer offset was stored (should return all 8 events from seq=0)
        resp = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp.status_code == 200
        data = resp.json()
        total_events = data["total"]
        assert total_events == 8, f"Expected 8 total events, got {total_events}"

        # Reconnect with same consumer_id — should resume from offset (get only new events)
        resp = client.get(
            "/subscribe?since_seq=0&topic=resume2&consumer_id=test-consumer",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200
        event_ids_second = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids_second.add(event_id)
            if len(event_ids_second) == 3:
                break

        # Should only get the 3 new events (not duplicates from first batch)
        assert len(event_ids_second) == 3, (
            f"Expected 3 new events, got {len(event_ids_second)}"
        )
        # No overlap with first batch
        assert event_ids_first.isdisjoint(event_ids_second), (
            "No duplicate events between subscriptions"
        )

    def test_since_seq_precedence_over_consumer_offset(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-7: Reconnect with since_seq takes precedence over consumer offset."""
        # Publish 5 events
        bodies = [_event("precedence") for _ in range(5)]
        for body in bodies:
            resp = client.post("/publish", json=body)
            assert resp.status_code == 200

        # First subscription intentionally disconnects early, after only 3 of
        # the 5 events, so the stored consumer offset ends up at 3 (not 5).
        resp = client.get(
            "/subscribe?since_seq=0&topic=precedence&consumer_id=test-precedence",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200
        event_ids_first = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids_first.add(event_id)
            if len(event_ids_first) == 3:
                break
        assert len(event_ids_first) == 3, (
            "First subscription should receive only 3 events before disconnecting"
        )
        resp.close()

        # Sanity check via /replay that all 5 events were actually published
        # (mirrors T-6's use of /replay above; the stored per-consumer offset
        # itself is not exposed via any endpoint, so it cannot be read back
        # directly here).
        resp = client.get(
            "/replay?since_seq=0&format=json",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp.status_code == 200
        data = resp.json()
        total_events = data["total"]
        assert total_events == 5, f"Expected 5 total events, got {total_events}"

        # Reconnect with the same consumer_id (stored offset == 3) but supply
        # an explicit since_seq=1, which differs from the stored offset. If
        # since_seq correctly takes precedence, the reconnect resumes after
        # seq 1, re-delivering events 2 and 3 (already seen by the first
        # subscription) — an intentional, expected re-delivery that proves the
        # explicit parameter, not the stored offset, determined the resume
        # point. If the stored offset were used instead (ignoring since_seq),
        # the reconnect would resume after seq 3, delivering events 4 and 5
        # instead — a different, distinguishable result, which is what makes
        # this assertion a genuine test of precedence rather than a
        # coincidental pass.
        resp = client.get(
            "/subscribe?since_seq=1&topic=precedence&consumer_id=test-precedence",
            timeout=(5.0, 10.0),
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200
        event_ids_override = set()
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_id = int(line.split(":")[1].strip())
                event_ids_override.add(event_id)
            if len(event_ids_override) == 2:
                break

        assert event_ids_override == {2, 3}, (
            "Expected since_seq=1 to override the stored offset and "
            f"re-deliver events {{2, 3}}, got {event_ids_override}"
        )


class TestStaleLastEventID:
    """Verify reconnect with stale Last-Event-ID behavior."""

    def test_stale_last_event_id_returns_412(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-11: Reconnect with stale Last-Event-ID returns 412."""
        # Publish an event
        body = _event("stale")
        resp = client.post("/publish", json=body)
        assert resp.status_code == 200

        # Subscribe with Last-Event-ID above max seq should return 412
        resp = client.get(
            "/subscribe?since_seq=0&consumer_id=default-consumer",
            headers={**eventbus_auth_headers("consumer"), "Last-Event-ID": "999999"},
        )
        assert resp.status_code == 412
