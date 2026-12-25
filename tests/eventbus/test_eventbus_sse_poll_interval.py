"""Tests for the SSE stream's poll interval (the tick that evaluates idle deadlines)."""

from __future__ import annotations

import ast
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from eventbus_helpers import eventbus_auth_headers, make_eventbus_client


def _live_event(seq: int) -> dict[str, Any]:
    """A broker-queue event for the "test" topic (live delivery, no DB row)."""
    return {
        "seq": seq,
        "event_id": f"evt-{seq}",
        "topic": "test",
        "payload": {},
        "producer": "p",
        "published_at": "2026-12-25T00:00:00Z",
    }


def test_production_poll_interval_defaults_to_one_second() -> None:
    """The tests shorten the interval; the shipped default must stay 1 s."""
    import eventbus.subscribe_route as subscribe_route

    tree = ast.parse(Path(subscribe_route.__file__).read_text(encoding="utf-8"))
    defaults = [
        node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "SSE_POLL_INTERVAL_SEC"
            for t in node.targets
        )
        and isinstance(node.value, ast.Constant)
    ]
    assert defaults == [1.0]


def test_idle_disconnect_follows_the_poll_interval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A quiet stream closes on the first poll tick after the idle timeout.

    With a 1 s tick this would take at least 1 s whatever the idle timeout is.
    """
    import eventbus.subscribe_route as subscribe_route

    monkeypatch.setattr(subscribe_route, "SSE_POLL_INTERVAL_SEC", 0.05)
    with make_eventbus_client(tmp_path, monkeypatch, sse_idle_timeout=0.2) as client:
        start = time.monotonic()
        resp = client.get(
            "/subscribe?consumer_id=test-consumer&topic=test",
            timeout=5.0,
            headers=eventbus_auth_headers("consumer"),
        )
        elapsed = time.monotonic() - start

    assert resp.status_code == 200
    assert 0.15 <= elapsed < 0.9, f"closed after {elapsed:.2f}s"


def test_traffic_slides_the_idle_deadline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A delivered event restarts the idle window (the recorded contract: only
    real traffic extends the deadline).

    Event one lands at ~0.3 s and event two at ~0.6 s. Wide margins separate
    the three candidate deadlines: a non-sliding deadline closes at 1.0 s, an
    event-one-only slide at ~1.35 s, and the recorded contract (event two's
    slide) at ~1.65 s or later — event two cannot arrive before 0.6 s, so the
    close cannot precede 1.6 s.
    """
    import eventbus.subscribe_route as subscribe_route
    from eventbus import app as eb_app

    monkeypatch.setattr(subscribe_route, "SSE_POLL_INTERVAL_SEC", 0.05)
    with make_eventbus_client(tmp_path, monkeypatch, sse_idle_timeout=1.0) as client:
        broker = eb_app.app.state.broker

        def _publish_two() -> None:
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            time.sleep(0.3)
            broker.publish(_live_event(1))
            time.sleep(0.3)
            broker.publish(_live_event(2))

        worker = threading.Thread(target=_publish_two)
        worker.start()
        start = time.monotonic()
        resp = client.get(
            "/subscribe?consumer_id=test-consumer&topic=test",
            timeout=5.0,
            headers=eventbus_auth_headers("consumer"),
        )
        worker.join()
        elapsed = time.monotonic() - start

    assert resp.status_code == 200
    assert "id:1" in resp.text and "id:2" in resp.text
    assert elapsed >= 1.5, (
        f"closed after {elapsed:.2f}s — the deadline did not slide past event two"
    )
    assert elapsed < 2.5, f"closed after {elapsed:.2f}s — slide overshoot"


def test_active_delivery_heartbeat_frame_precedes_the_last_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """While events keep flowing, a ': heartbeat' frame appears between event
    frames — the active-delivery heartbeat
    (scripts/eventbus/subscribe_route.py:255-257).

    Attribution (UNK-03): the idle-phase heartbeat (:229-232) and the
    active-delivery heartbeat emit the same frame string from the same clock,
    so a lone post-event frame cannot attribute the yield. The burst keeps the
    broker queue non-empty for its whole duration (produce 1 per 0.02 s vs
    consume 1 per 0.05 s tick), so the not-done branch that carries the
    idle-phase yield is unreachable mid-burst; every ': heartbeat' frame
    between the first and last event frame can therefore only come from the
    active-delivery yield. Removing that yield empties the window and fails
    this pin.
    """
    import eventbus.subscribe_route as subscribe_route
    from eventbus import app as eb_app

    monkeypatch.setattr(subscribe_route, "SSE_POLL_INTERVAL_SEC", 0.05)
    with make_eventbus_client(tmp_path, monkeypatch, sse_idle_timeout=0.5) as client:
        object.__setattr__(eb_app.app.state.config, "sse_heartbeat_interval", 0.1)
        broker = eb_app.app.state.broker

        def _publish_burst() -> None:
            # Wait for the route's registration: a publish before
            # broker.subscribe fans out to zero subscribers and the event is
            # lost (measured: delivered count 0 for the first put).
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            for seq in range(1, 11):
                broker.publish(_live_event(seq))
                time.sleep(0.02)

        worker = threading.Thread(target=_publish_burst)
        worker.start()
        resp = client.get(
            "/subscribe?consumer_id=test-consumer&topic=test",
            timeout=5.0,
            headers=eventbus_auth_headers("consumer"),
        )
        worker.join()

    assert resp.status_code == 200
    lines = [ln for ln in resp.text.splitlines() if ln]
    first = lines.index("id:1")
    last = lines.index("id:10")
    assert last > first
    window = lines[first:last]
    heartbeats = [ln for ln in window if ln == ": heartbeat"]
    assert heartbeats, (
        "no active-delivery ': heartbeat' frame between the first and last "
        f"event frame: {resp.text!r}"
    )
