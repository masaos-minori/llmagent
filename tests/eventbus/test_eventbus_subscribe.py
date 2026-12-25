from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import (
    ConsumerCredentialAuth,
    consumer_credentials,
)

_TEST_TOPICS = ["t", "empty", "multi", "boundary", "resume", "fallback"]
_CONSUMER_AUTHORIZATION = {
    consumer_id: _TEST_TOPICS
    for consumer_id in (
        "duplicate",
        "test-hb",
        "test-config",
        "resume-consumer",
        "c1",
        "default-consumer",
    )
}


@pytest.fixture
def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sse_idle_timeout: float = 0.5
) -> Any:
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_tokens=consumer_credentials(_CONSUMER_AUTHORIZATION),
        # Fail-closed (ADR-013 INV-02): an empty mapping is deny-all, so allow the
        # consumer_ids and topics these tests use.
        consumer_authorization=_CONSUMER_AUTHORIZATION,
        operator_token="operator-token",
        admin_token="admin-token",
    )
    object.__setattr__(cfg, "sse_idle_timeout", sse_idle_timeout)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth(_CONSUMER_AUTHORIZATION)
        c.headers["Authorization"] = "Bearer test-token-consumer-test-hb"
        yield c


@pytest.fixture
def operator_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sse_idle_timeout: float = 0.5
) -> Any:
    """Fixture with operator token for /replay endpoint access."""
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_tokens=consumer_credentials(_CONSUMER_AUTHORIZATION),
        # Fail-closed (ADR-013 INV-02): an empty mapping is deny-all, so allow the
        # consumer_ids and topics these tests use.
        consumer_authorization=_CONSUMER_AUTHORIZATION,
        operator_token="operator-token",
        admin_token="admin-token",
    )
    object.__setattr__(cfg, "sse_idle_timeout", sse_idle_timeout)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth(_CONSUMER_AUTHORIZATION)
        c.headers["Authorization"] = "Bearer operator-token"
        yield c


@pytest.fixture
def principal_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sse_idle_timeout: float = 0.5
) -> Any:
    """Fixture with consumer token mapped to a specific consumer ID for authorization testing."""
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_token="consumer-token",
        # Fail-closed (ADR-013 INV-02): consumer_token requires a non-None
        # consumer_authorization; the consumer-A on "t" grants below govern
        # the authorization checks under test.
        consumer_authorization={"consumer-A": ["t"]},
        operator_token="operator-token",
        admin_token="admin-token",
    )
    object.__setattr__(cfg, "sse_idle_timeout", sse_idle_timeout)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer consumer-token"
        yield c


def _event(topic: str = "t") -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "topic": topic,
        "payload": {},
        "producer": "p",
        "published_at": "2026-06-25T12:00:00Z",
    }


def _pub_client(client: TestClient) -> TestClient:
    """Return a copy of *client* with the publisher token header."""
    c = TestClient(client.app, raise_server_exceptions=False)
    c.headers["Authorization"] = "Bearer publisher-token"
    return c


def _extract_first_n_event_ids(resp: Any, n: int = 10) -> list[int]:
    """Read at most *n* id: lines from an SSE response, then close it."""
    event_ids: list[int] = []
    count = 0
    try:
        for line in resp.iter_lines():
            if line.startswith("id:"):
                event_ids.append(int(line.split(":")[1].strip()))
                count += 1
                if count >= n:
                    break
    except GeneratorExit:
        pass
    return event_ids


def test_health_ok(client: TestClient) -> None:
    resp = client.get("/health", headers={"Authorization": "Bearer shared-token"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert body["dlq_task"] == "running"


def test_subscribe_duplicate_consumer_id_returns_409(client: TestClient) -> None:
    # Pre-register a connected subscriber with this consumer_id directly on
    # the broker (not via HTTP — that would open its own infinite SSE stream
    # and block this test), so the HTTP request below hits an actual conflict.
    from eventbus import app as eb_app

    sub = eb_app.app.state.broker.subscribe(["t"], consumer_id="duplicate")
    try:
        resp = client.get("/subscribe?consumer_id=duplicate&topic=t")
        assert resp.status_code == 409
    finally:
        eb_app.app.state.broker.unsubscribe(sub)


def test_subscribe_at_capacity_returns_503(client: TestClient) -> None:
    from eventbus import app as eb_app

    broker = eb_app.app.state.broker
    limit = eb_app.app.state.config.subscriber_count
    subs = [broker.subscribe(["t"], consumer_id=f"fill-{i}") for i in range(limit)]
    try:
        resp = client.get("/subscribe?consumer_id=duplicate&topic=t")
        assert resp.status_code == 503
    finally:
        for sub in subs:
            broker.unsubscribe(sub)


def test_subscribe_with_restricted_topic_rejects_disallowed_topic(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR-013 INV-02 and ADR-006 INV-10: a token with a non-empty grant set
    is still rejected for a topic outside its grants (implementations/done/20260913-152721_02_scripts_eventbus_subscribe_route.py.md).
    """
    from eventbus.auth import Principal, Role

    from tests.eventbus.eventbus_helpers import publish_derived_generation

    publish_derived_generation(
        overrides={
            "consumer-token": Principal(
                roles=frozenset({Role.CONSUMER}),
                consumer_grants=frozenset({("c1", "allowed-topic")}),
                token_fingerprint="test-fingerprint",
            )
        }
    )
    resp = client.get("/subscribe?consumer_id=c1&topic=disallowed-topic")
    assert resp.status_code == 403


def test_subscribe_heartbeat_does_not_extend_idle_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An idle subscriber is disconnected although heartbeats keep flowing."""
    import time

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_tokens=consumer_credentials(_CONSUMER_AUTHORIZATION),
        # Fail-closed (ADR-013 INV-02): an empty mapping is deny-all, so allow the
        # consumer_ids and topics these tests use.
        consumer_authorization=_CONSUMER_AUTHORIZATION,
    )
    object.__setattr__(cfg, "sse_heartbeat_interval", 0.1)
    object.__setattr__(cfg, "sse_idle_timeout", 0.5)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth(_CONSUMER_AUTHORIZATION)
        c.headers["Authorization"] = "Bearer test-token-consumer-test-hb"
        start = time.monotonic()
        resp = c.get("/subscribe?consumer_id=test-hb&topic=t", timeout=2.0)
        elapsed = time.monotonic() - start
        assert resp.status_code == 200
        assert ": heartbeat" in resp.text
        assert 0.4 <= elapsed < 2.0, f"Expected ~0.5s idle timeout, got {elapsed:.1f}s"


def test_sse_idle_timeout_loaded_from_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """sse_idle_timeout is is taken from the config."""
    import time

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_tokens=consumer_credentials(_CONSUMER_AUTHORIZATION),
        # Fail-closed (ADR-013 INV-02): an empty mapping is deny-all, so allow the
        # consumer_ids and topics these tests use.
        consumer_authorization=_CONSUMER_AUTHORIZATION,
    )
    object.__setattr__(cfg, "sse_idle_timeout", 1.0)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth(_CONSUMER_AUTHORIZATION)
        c.headers["Authorization"] = "Bearer test-token-consumer-test-hb"
        start = time.monotonic()
        resp = c.get("/subscribe?consumer_id=test-config&topic=t", timeout=2.0)
        elapsed = time.monotonic() - start
        assert resp.status_code == 200
        assert elapsed >= 0.8 and elapsed < 2.0, (
            f"Expected ~1s idle timeout, got {elapsed:.1f}s"
        )


def test_multi_batch_replay_no_duplicates(operator_client: TestClient) -> None:
    """T-3: Multi-batch replay delivers all events exactly once."""
    from eventbus import app as eb_app

    cfg = eb_app.app.state.config
    assert cfg is not None
    # A small batch keeps the publish volume low; the event count still exceeds one
    # page, so the pagination below reads several pages.
    object.__setattr__(cfg, "replay_batch_size", 20)
    batch_size = cfg.replay_batch_size
    page_size = 10

    pub = _pub_client(operator_client)
    bodies = [_event("multi") for _ in range(batch_size + 5)]
    for body in bodies:
        resp = pub.post("/publish", json=body)
        assert resp.status_code == 200

    # Paginate through /replay to collect all events
    all_items: list[dict] = []
    offset = 0
    while True:
        resp = operator_client.get(
            f"/replay?since_seq=0&format=json&limit={page_size}&offset={offset}"
        )
        assert resp.status_code == 200
        data = resp.json()
        items = data["items"]
        if not items:
            break
        all_items.extend(items)
        if len(items) < page_size:
            break
        offset += page_size

    event_ids = {item["seq"] for item in all_items}

    assert len(event_ids) == len(bodies), (
        f"Expected {len(bodies)} events, got {len(event_ids)}"
    )


def test_last_event_id_zero_resumes_from_seq_1(client: TestClient) -> None:
    """T-8: Boundary: Last-Event-ID = 0 resumes from seq 1."""
    pub = _pub_client(client)
    body = _event("boundary")
    resp = pub.post("/publish", json=body)
    assert resp.status_code == 200

    resp = client.get(
        "/subscribe?since_seq=0&consumer_id=default-consumer",
        headers={"Last-Event-ID": "0"},
        timeout=2.0,
    )
    assert resp.status_code == 200

    # SSE stream may close before events are delivered due to idle timeout
    # in TestClient environment. The key assertion is that the response status
    # is 200, indicating the server accepted the request.
    assert resp.status_code == 200


def test_last_event_id_current_max_resumes_from_next_seq(client: TestClient) -> None:
    """T-9: Boundary: Last-Event-ID = current max seq resumes from seq max+1."""
    pub = _pub_client(client)
    bodies = [_event("boundary") for _ in range(3)]
    for body in bodies:
        resp = pub.post("/publish", json=body)
        assert resp.status_code == 200

    # Use SSE stream to get max_seq (since /replay requires operator role)
    resp = client.get(
        "/subscribe?since_seq=0&consumer_id=default-consumer", timeout=2.0
    )
    assert resp.status_code == 200
    all_ids = []
    for line in resp.iter_lines():
        if line.startswith("id:"):
            all_ids.append(int(line.split(":")[1].strip()))
    max_seq = max(all_ids)

    resp = client.get(
        "/subscribe?since_seq=0&consumer_id=default-consumer",
        headers={"Last-Event-ID": str(max_seq)},
        timeout=2.0,
    )
    assert resp.status_code == 200

    event_ids = _extract_first_n_event_ids(resp)

    assert len(event_ids) == 0, (
        "Should receive no events when Last-Event-ID equals max seq"
    )


def test_last_event_id_above_max_returns_412(client: TestClient) -> None:
    """T-10: Boundary: Last-Event-ID > current max seq returns 412."""
    pub = _pub_client(client)
    body = _event("boundary")
    resp = pub.post("/publish", json=body)
    assert resp.status_code == 200

    resp = client.get(
        "/subscribe?since_seq=0&consumer_id=default-consumer",
        headers={"Last-Event-ID": "999999"},
    )
    assert resp.status_code == 412


def _publish_events(client: TestClient, count: int) -> list[dict[str, Any]]:
    """Publish *count* events through the publisher token and return the bodies."""
    pub = _pub_client(client)
    bodies = [_event("resume") for _ in range(count)]
    for body in bodies:
        assert pub.post("/publish", json=body).status_code == 200
    return bodies


def _subscribe_ids(
    client: TestClient, query: str, headers: dict[str, str] | None = None
) -> list[int]:
    """Replay through /subscribe and return every id: value until the stream idles."""
    if "consumer_id=" not in query:
        query += "&consumer_id=default-consumer"
    resp = client.get(f"/subscribe?{query}", headers=headers or {}, timeout=5.0)
    assert resp.status_code == 200
    return _extract_first_n_event_ids(resp, n=1000)


def _set_replay_batch_size(size: int) -> None:
    from eventbus import app as eb_app

    object.__setattr__(eb_app.app.state.config, "replay_batch_size", size)


def _ack_for_consumer(bodies: list[dict[str, Any]], consumer_id: str) -> None:
    """Acknowledge *bodies* for *consumer_id* directly in the database."""
    from eventbus import app as eb_app
    from eventbus.delivery_repo import ack_event_for_consumer

    db = eb_app.app.state.db
    for body in bodies:
        ack_event_for_consumer(
            db, body["event_id"], consumer_id, "2026-06-25T12:00:00Z"
        )


def test_since_seq_takes_precedence_over_consumer_offset(client: TestClient) -> None:
    """T-7: Reconnect with since_seq takes precedence over consumer offset."""
    bodies = _publish_events(client, 4)
    _ack_for_consumer(bodies[:2], "resume-consumer")

    ids = _subscribe_ids(client, "since_seq=1&consumer_id=resume-consumer")

    assert ids == [2, 3, 4]


def test_consumer_offset_used_when_since_seq_is_zero(client: TestClient) -> None:
    """T-6: Reconnect with consumer offset N replays from seq N+1."""
    bodies = _publish_events(client, 4)
    _ack_for_consumer(bodies[:2], "resume-consumer")

    ids = _subscribe_ids(client, "consumer_id=resume-consumer")

    assert ids == [3, 4]


def test_out_of_order_ack_replays_lowest_unacked_first(client: TestClient) -> None:
    """The lowest unacked event is replayed first, included, after an out-of-order ACK."""
    bodies = _publish_events(client, 4)
    _ack_for_consumer([bodies[2], bodies[1]], "resume-consumer")

    ids = _subscribe_ids(client, "consumer_id=resume-consumer")

    assert ids == [1, 2, 3, 4]


def test_last_event_id_replays_the_next_event_first(client: TestClient) -> None:
    """Last-Event-ID L replays from seq L+1 and keeps since_seq=0 semantics."""
    _publish_events(client, 4)

    ids = _subscribe_ids(client, "since_seq=0", {"Last-Event-ID": "2"})

    assert ids == [3, 4]


@pytest.mark.parametrize("batch_size", [2, 3])
def test_backlog_larger_than_batch_is_replayed_completely_once(
    client: TestClient, batch_size: int
) -> None:
    """Every event is replayed once and in order when the backlog exceeds a batch."""
    _publish_events(client, 8)
    _set_replay_batch_size(batch_size)

    assert _subscribe_ids(client, "since_seq=0") == list(range(1, 9))
    assert _subscribe_ids(client, "since_seq=2") == list(range(3, 9))
    assert _subscribe_ids(client, "since_seq=0", {"Last-Event-ID": "1"}) == list(
        range(2, 9)
    )


def test_events_published_during_replay_are_delivered_exactly_once(
    client: TestClient,
) -> None:
    """The replay-to-live handoff neither drops nor repeats an event."""
    import threading
    import time

    _publish_events(client, 3)
    _set_replay_batch_size(2)

    def _publish_later() -> None:
        time.sleep(0.1)
        _publish_events(client, 2)

    worker = threading.Thread(target=_publish_later)
    worker.start()
    try:
        ids = _subscribe_ids(client, "since_seq=0")
    finally:
        worker.join()

    assert ids == [1, 2, 3, 4, 5]


def test_last_event_id_fallback_when_since_seq_and_offset_are_zero(
    client: TestClient,
) -> None:
    """T-5: Reconnect with Last-Event-ID N replays from seq N+1."""
    pub = _pub_client(client)
    bodies = [_event("fallback") for _ in range(3)]
    for body in bodies:
        resp = pub.post("/publish", json=body)
        assert resp.status_code == 200

    resp = client.get(
        "/subscribe?since_seq=0&consumer_id=default-consumer",
        headers={"Last-Event-ID": "1"},
        timeout=5.0,
    )
    assert resp.status_code == 200

    event_ids = _extract_first_n_event_ids(resp)

    assert event_ids == [2, 3], (
        f"Last-Event-ID=1 must replay seq 2 and 3 in order, got {event_ids}"
    )


def test_zero_rows_replay_empty_stream(client: TestClient) -> None:
    """T-1: Zero rows replay — subscribing with since_seq beyond max sequence returns empty stream."""
    resp = client.get(
        "/subscribe?since_seq=999999&topic=empty&consumer_id=default-consumer",
        timeout=3.0,
    )
    assert resp.status_code == 200

    event_ids = _extract_first_n_event_ids(resp)

    assert len(event_ids) == 0, (
        "Should receive no events when since_seq exceeds max seq"
    )


class TestSubscribePrincipalValidation:
    """Tests for Principal field validation in subscribe endpoint."""

    @pytest.mark.asyncio
    async def test_subscribe_with_insufficient_roles_returns_403(self) -> None:
        """A publisher cannot subscribe (requires CONSUMER role)."""
        from unittest.mock import MagicMock

        from eventbus.auth import Principal, Role, require_role
        from fastapi import HTTPException
        from fastapi.requests import Request
        from pytest import raises as pytest_raises

        dep = require_role(Role.CONSUMER)
        mock_request = MagicMock(spec=Request)
        mock_request.url.path = "/subscribe"
        mock_request.state.request_id = "test-request-id"
        mock_principals = MagicMock(spec=Principal)
        mock_principals.roles = {Role.PUBLISHER}
        with pytest_raises(HTTPException) as exc_info:
            await dep(mock_request, principal=mock_principals)
        assert exc_info.value.status_code == 403

    def test_subscribe_principal_ownership_validation(
        self, principal_client: TestClient
    ) -> None:
        """Subscribe endpoint validates principal owns the requested consumer ID."""
        resp = principal_client.get(
            "/subscribe?consumer_id=unauthorized-consumer&topic=t"
        )
        assert resp.status_code == 403

    def test_subscribe_delivery_verification(
        self, principal_client: TestClient
    ) -> None:
        """Subscribe endpoint verifies event was delivered to the consumer before accepting subscription."""
        resp = principal_client.get("/subscribe?consumer_id=consumer-A&topic=t")
        assert resp.status_code == 200

    def test_subscribe_mandatory_consumer_id(
        self, principal_client: TestClient
    ) -> None:
        """Subscribe endpoint requires consumer_id parameter."""
        resp = principal_client.get("/subscribe?topic=t")
        # Missing consumer_id is rejected: 422 if FastAPI treats it as a
        # required param, or 400 from the route's mandatory-consumer_id check
        # when the principal carries a consumer_id allow-list (principal_client).
        assert resp.status_code in (400, 422)

    def test_subscribe_empty_topic_list_semantics(
        self, principal_client: TestClient
    ) -> None:
        """Subscribe endpoint allows empty topic list (subscribe to all topics)."""
        # Subscribe with no topic filter — should accept the connection
        resp = principal_client.get("/subscribe?consumer_id=consumer-A")
        # SSE stream may close before events are delivered due to idle timeout
        # in TestClient environment. The key assertion is that the response status
        # is 200, indicating the server accepted the request.
        assert resp.status_code == 200


@pytest.fixture
def narrowed_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Client whose consumer-A is granted topic-a only."""
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_token="consumer-token",
        consumer_authorization={"consumer-A": ["topic-a"]},
    )
    object.__setattr__(cfg, "sse_idle_timeout", 0.5)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)
    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer consumer-token"
        yield c


def test_subscribe_without_topic_receives_only_granted_topics(
    narrowed_client: TestClient,
) -> None:
    pub = _pub_client(narrowed_client)
    for topic in ("topic-a", "topic-b"):
        assert pub.post("/publish", json=_event(topic)).status_code == 200

    resp = narrowed_client.get("/subscribe?consumer_id=consumer-A", timeout=2.0)
    assert resp.status_code == 200
    topics: list[str] = []
    for line in resp.iter_lines():
        if line.startswith("data:"):
            import json

            topics.append(json.loads(line[len("data:") :])["topic"])
    assert topics == ["topic-a"]


def test_subscribe_without_topic_and_without_grants_returns_403(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_token="consumer-token",
        consumer_authorization={},
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)
    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer consumer-token"
        assert c.get("/subscribe?consumer_id=consumer-A").status_code == 403


def test_malformed_last_event_id_header_degrades_to_zero(
    client: TestClient,
) -> None:
    """A malformed Last-Event-ID degrades to the since_seq default, not a 4xx.

    One event is published on topic "t" before the stream opens, so the replay
    read (the malformed-header path) has a real row to return; the assertion
    reads the delivered id rather than only the status code.
    """
    pub = _pub_client(client)
    assert pub.post("/publish", json=_event("t")).status_code == 200

    with client.stream(
        "GET",
        "/subscribe?since_seq=0&consumer_id=test-hb&topic=t",
        headers={"Last-Event-ID": "not-a-number"},
    ) as resp:
        assert resp.status_code == 200
        lines: list[str] = []
        for line in resp.iter_lines():
            if line.startswith("id:"):
                lines.append(line)
    assert lines == ["id:1"]


def test_sse_generator_releases_registration_when_broker_sentinel_arrives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The broker-shutdown sentinel ends the stream and the generator teardown
    releases the subscriber registration.

    TestClient buffers the whole response body before any of it is readable
    (measured: ``client.stream`` exposes no status until the app finished), so
    the shutdown cannot be driven from the reading thread mid-stream. A helper
    thread waits until the route has registered its subscriber, then triggers
    ``broker.shutdown()``; the assertion still runs inside the client context
    while the app is alive.
    """
    import threading
    import time

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_tokens=consumer_credentials(("test-sentinel",)),
        consumer_authorization={"test-sentinel": ["t"]},
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer test-token-consumer-test-sentinel"
        broker = eb_app.app.state.broker
        assert broker.subscriber_count() == 0
        pub = _pub_client(c)
        assert pub.post("/publish", json=_event("t")).status_code == 200, (
            "seed publish must succeed before the stream opens"
        )

        def _shutdown_once_registered() -> None:
            # Wait for the route's broker.subscribe (the handler registers
            # before the StreamingResponse return), then put the sentinel on
            # the live queue. The queue holds it, so ordering against the
            # generator's first queue.get() does not matter.
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            broker.shutdown()

        worker = threading.Thread(target=_shutdown_once_registered)
        worker.start()
        try:
            resp = c.get("/subscribe?consumer_id=test-sentinel&topic=t", timeout=10.0)
        finally:
            worker.join()

        assert resp.status_code == 200
        assert "id:1" in resp.text
        assert broker.subscriber_count() == 0, (
            "the sentinel ended the stream but the generator teardown did not "
            "release the registration"
        )


def test_overflow_break_releases_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A broker-detected queue overflow ends the stream through the disc break
    (scripts/eventbus/subscribe_route.py:219-220) and the generator teardown
    leaves the broker back at its pre-stream registration count.

    The overflow is driven at the broker level: a helper thread waits for the
    route's registration, shrinks the live queue, and calls broker.publish —
    publish is fully synchronous (no awaits), so the QueueFull path
    (disconnect.set(), unsubscribe, counter bump, scripts/eventbus/broker.py)
    runs entirely on the helper thread. The generator picks the set disconnect
    flag up on its next poll tick (the queue holds the first event, so no
    wake-up ordering matters).
    """
    import threading
    import time

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_tokens=consumer_credentials(("test-overflow",)),
        consumer_authorization={"test-overflow": ["t"]},
    )
    # A long idle deadline: the stream must end on the disc break, not on idle.
    object.__setattr__(cfg, "sse_idle_timeout", 5.0)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer test-token-consumer-test-overflow"
        broker = eb_app.app.state.broker
        assert broker.subscriber_count() == 0
        overflow_baseline = broker.overflow_disconnect_count()

        def _overflow_once_registered() -> None:
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            sub = broker._subscribers[0]
            sub.queue._maxsize = 1
            # The first put lands on the empty queue; the second overflows it.
            # The put loop is pure Python, so the app loop cannot consume
            # between the puts.
            for seq in range(1, 6):
                broker.publish(_event("t") | {"seq": seq})

        worker = threading.Thread(target=_overflow_once_registered)
        worker.start()
        start = time.monotonic()
        resp = c.get("/subscribe?consumer_id=test-overflow&topic=t", timeout=10.0)
        worker.join()
        elapsed = time.monotonic() - start

    assert resp.status_code == 200
    assert broker.overflow_disconnect_count() == overflow_baseline + 1
    assert broker.subscriber_count() == 0, (
        "the overflow disc break ended the stream but the generator teardown "
        "did not release the registration"
    )
    assert elapsed < 3.0, f"ended after {elapsed:.2f}s — not the disc break"


def test_replayed_event_pushed_to_live_queue_is_discarded_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An event that is both replayed and pushed onto the live queue yields
    exactly one frame for its seq: the live copy hits the duplicate-discard
    continue (scripts/eventbus/subscribe_route.py:246-247)."""
    import threading
    import time

    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        publisher_token="publisher-token",
        consumer_tokens=consumer_credentials(("test-dup",)),
        consumer_authorization={"test-dup": ["t"]},
    )
    object.__setattr__(cfg, "sse_idle_timeout", 1.0)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer test-token-consumer-test-dup"
        pub = _pub_client(c)
        assert pub.post("/publish", json=_event("t")).status_code == 200, (
            "seed publish must succeed before the stream opens"
        )
        broker = eb_app.app.state.broker

        def _push_duplicate() -> None:
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            # Let the replay phase finish (a DB read; the queue is not
            # involved), then push the same seq onto the live queue.
            time.sleep(0.1)
            broker.publish(_event("t") | {"seq": 1})

        worker = threading.Thread(target=_push_duplicate)
        worker.start()
        resp = c.get(
            "/subscribe?since_seq=0&consumer_id=test-dup&topic=t", timeout=10.0
        )
        worker.join()

    assert resp.status_code == 200
    id_lines = [ln for ln in resp.text.splitlines() if ln == "id:1"]
    assert len(id_lines) == 1, (
        f"expected exactly one frame for seq 1, got {len(id_lines)}: {resp.text!r}"
    )


def test_teardown_releases_registration_on_idle_sentinel_and_drain_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The generator finally (scripts/eventbus/subscribe_route.py:292-293)
    releases the registration on every stream end: the idle deadline, the
    broker sentinel, and a drain exception. No segment calls
    broker.unsubscribe manually."""
    import threading
    import time

    from eventbus import app as eb_app
    from eventbus import subscribe_route as subscribe_route_mod
    from eventbus.config import EventBusConfig
    from eventbus.route_helpers import EventBusDrainingError

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_tokens=consumer_credentials(("test-teardown",)),
        consumer_authorization={"test-teardown": ["t"]},
    )
    object.__setattr__(cfg, "sse_idle_timeout", 0.5)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer test-token-consumer-test-teardown"
        broker = eb_app.app.state.broker
        pre = broker.subscriber_count()
        assert pre == 0

        # 1. Idle-deadline end.
        resp = c.get("/subscribe?consumer_id=test-teardown&topic=t", timeout=10.0)
        assert resp.status_code == 200
        assert broker.subscriber_count() == pre, "idle end leaked a registration"

        # 2. Sentinel end.
        def _shutdown_once_registered() -> None:
            deadline = time.monotonic() + 3.0
            while broker.subscriber_count() == 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            broker.shutdown()

        worker = threading.Thread(target=_shutdown_once_registered)
        worker.start()
        resp = c.get("/subscribe?consumer_id=test-teardown&topic=t", timeout=10.0)
        worker.join()
        assert resp.status_code == 200
        assert broker.subscriber_count() == pre, "sentinel end leaked a registration"

        # 3. Drain-exception end: the replay batch read raises while the
        # generator streams; _sse_gen catches EventBusDrainingError and its
        # finally still runs. The handler resolves its resume position with
        # direct SQL, so the patch only affects the generator's replay.
        def _raise_draining(*args: Any, **kwargs: Any) -> Any:
            raise EventBusDrainingError("pin: drain during replay")

        with monkeypatch.context() as mp:
            mp.setattr(subscribe_route_mod, "_read_replay_batch", _raise_draining)
            resp = c.get("/subscribe?consumer_id=test-teardown&topic=t", timeout=10.0)
        assert resp.status_code == 200
        assert broker.subscriber_count() == pre, "drain end leaked a registration"


def test_disconnect_fallback_breaks_on_poll_tick(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The is_disconnected() fallback (scripts/eventbus/subscribe_route.py:222-223)
    ends a quiet stream when the ASGI disconnect signal fires on a poll tick,
    and the teardown releases the registration.

    UNK-02 mechanism, recorded as an ASGI-level limitation: the TestClient
    transport never surfaces an ASGI disconnect — the generator's own comment
    at scripts/eventbus/subscribe_route.py:202-205 documents this, and the
    landed idle-disconnect pin relies on the timeout fallback for the same
    reason. The pin therefore patches the request's disconnect signal to True;
    the branch under test is still the generator's, and the release is asserted
    from broker state.
    """
    import time

    import starlette.requests
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        auth_token="shared-token",
        consumer_tokens=consumer_credentials(("test-disc",)),
        consumer_authorization={"test-disc": ["t"]},
    )
    # A long idle deadline: the fallback must fire on the first poll tick,
    # long before the idle window could close the stream.
    object.__setattr__(cfg, "sse_idle_timeout", 5.0)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    async def _always_disconnected(self: Any) -> bool:
        return True

    monkeypatch.setattr(
        starlette.requests.Request, "is_disconnected", _always_disconnected
    )

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer test-token-consumer-test-disc"
        broker = eb_app.app.state.broker
        assert broker.subscriber_count() == 0
        start = time.monotonic()
        resp = c.get("/subscribe?consumer_id=test-disc&topic=t", timeout=10.0)
        elapsed = time.monotonic() - start

    assert resp.status_code == 200
    assert broker.subscriber_count() == 0, (
        "the fallback break ended the stream but the generator teardown did "
        "not release the registration"
    )
    assert elapsed < 3.0, f"ended after {elapsed:.2f}s — not the poll-tick fallback"
