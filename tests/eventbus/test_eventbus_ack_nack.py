from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

import pytest
from eventbus.delivery_repo import NackResult
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from tests.eventbus.eventbus_helpers import (
    ConsumerCredentialAuth,
    eventbus_auth_headers,
    eventbus_test_tokens,
)


@pytest.fixture
def db(tmp_path: Path) -> Any:
    from eventbus.db_conn import open_db

    return open_db(str(tmp_path / "eventbus.sqlite"))


def _event(topic: str = "t") -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "topic": topic,
        "payload": {},
        "producer": "p",
        "published_at": "2026-06-22T12:00:00Z",
    }


def _simulate_delivery_http(client: Any, event_id: str, consumer_id: str) -> None:
    """Insert a consumer_delivery record to simulate event delivery (HTTP-level)."""
    import eventbus.app as eb_app

    db = eb_app.app.state.db
    db.execute(
        "DELETE FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
        (consumer_id, event_id),
    )
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked) VALUES (?, ?, 0)",
        (consumer_id, event_id),
    )
    db.commit()


class TestAckEvent:
    """Tests for ack_event_for_consumer — acked_at column replaced by acked boolean."""

    def test_two_consumers_ack_same_event(self, tmp_path: Path) -> None:
        """Two distinct consumer_ids can each ACK the same event independently."""
        from eventbus.db_conn import open_db
        from eventbus.delivery_repo import (  # noqa: PLC0415 — deferred import kept local to this test helper
            ack_event_for_consumer,
        )
        from eventbus.event_repo import insert_event

        db = open_db(str(tmp_path / "eventbus.sqlite"))
        now = "2026-09-09T10:00:00Z"

        # Insert an event first
        seq, inserted, _ = insert_event(
            db, "evt-multi-ack", "test-topic", '{"data": "value"}', "producer", now
        )
        assert inserted

        # Consumer A acknowledges
        found_a, newly_acked_a, _ = ack_event_for_consumer(
            db, "evt-multi-ack", "consumer_A", now
        )
        assert found_a
        assert newly_acked_a

        # Consumer B acknowledges the same event
        found_b, newly_acked_b, _ = ack_event_for_consumer(
            db, "evt-multi-ack", "consumer_B", now
        )
        assert found_b
        assert newly_acked_b

        # Both deliveries recorded separately
        row_a = db.execute(
            "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
            ("consumer_A", "evt-multi-ack"),
        ).fetchone()
        assert row_a is not None
        assert row_a["acked"] == 1

        row_b = db.execute(
            "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
            ("consumer_B", "evt-multi-ack"),
        ).fetchone()
        assert row_b is not None
        assert row_b["acked"] == 1

        # Offsets advanced independently
        row_off_a = db.execute(
            "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
            ("consumer_A",),
        ).fetchone()
        assert row_off_a is not None
        assert int(row_off_a["offset"]) == seq

        row_off_b = db.execute(
            "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
            ("consumer_B",),
        ).fetchone()
        assert row_off_b is not None
        assert int(row_off_b["offset"]) == seq


def _counter(name: str) -> float:
    return REGISTRY.get_sample_value(name) or 0.0


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=2,
        **eventbus_test_tokens("test-token"),
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    from fastapi.testclient import TestClient

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = eventbus_auth_headers("consumer")["Authorization"]
        yield c


@pytest.fixture
def principal_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Create a TestClient with Principal-based authentication."""
    from eventbus import app as eb_app
    from eventbus.auth import build_and_publish_generation
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8017,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=2,
        auth_token="principal-token",
        # Per-role tokens for principal-based auth
        publisher_token="publisher-token",
        consumer_token="consumer-token",
        # Fail-closed (ADR-013 INV-02): consumer_token requires a non-None
        # consumer_authorization; the consumer-A on "t" grants below govern
        # the ownership check under test.
        consumer_authorization={"consumer-A": ["t"]},
        operator_token="operator-token",
        monitoring_token="monitoring-token",
        admin_token="admin-token",
    )
    build_and_publish_generation(cfg)
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = "Bearer consumer-token"
        yield c


class TestAckHttpBehavior:
    def test_ack_first_time_returns_200(self, client: Any) -> None:
        """POST /events/{id}/ack returns 200 with acked: true, seq: int on first ack."""
        body = _event()
        resp = client.post(
            "/publish", json=body, headers=eventbus_auth_headers("publisher")
        )
        assert resp.status_code == 200

        _simulate_delivery_http(client, body["event_id"], "consumer-A")

        resp = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["acked"] is True
        assert data["seq"] is not None

    def test_ack_repeated_returns_200_already_acked(self, client: Any) -> None:
        """Second POST /events/{id}/ack returns 200 with acked: true, already_acked: true."""
        body = _event()
        resp = client.post(
            "/publish", json=body, headers=eventbus_auth_headers("publisher")
        )
        assert resp.status_code == 200

        _simulate_delivery_http(client, body["event_id"], "consumer-A")

        client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        resp = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["acked"] is True
        assert data["already_acked"] is True

    def test_ack_unknown_event_returns_404(self, client: Any) -> None:
        """POST /events/{id}/ack with unknown event_id returns 404 (no matching event/delivery)."""
        resp = client.post(
            "/events/nonexistent-event/ack", params={"consumer_id": "test-consumer"}
        )
        assert resp.status_code == 404

    def test_ack_dlq_event_returns_409(self, client: Any) -> None:
        """POST /events/{id}/ack for an event already in the DLQ returns 409 and writes nothing."""
        import eventbus.app as eb_app

        body = _event()
        resp = client.post(
            "/publish", json=body, headers=eventbus_auth_headers("publisher")
        )
        assert resp.status_code == 200

        db = eb_app.app.state.db
        db.execute(
            "UPDATE events SET dlq_at = ? WHERE event_id = ?",
            ("2026-10-11T00:00:00Z", body["event_id"]),
        )
        db.commit()

        resp = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp.status_code == 409
        assert resp.json()["detail"] == "event already in dead letter queue"

        delivery = db.execute(
            "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
            ("consumer-A", body["event_id"]),
        ).fetchone()
        assert delivery is None or delivery["acked"] == 0
        offset = db.execute(
            "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
            ("consumer-A",),
        ).fetchone()
        assert offset is None

    def test_ack_lower_seq_keeps_offset(self, client: Any) -> None:
        """ADR-006 Decision 11a: an older-seq ACK is accepted, but the offset does not move."""
        import eventbus.app as eb_app

        first, second = _event(), _event()
        for body in (first, second):
            assert (
                client.post(
                    "/publish", json=body, headers=eventbus_auth_headers("publisher")
                ).status_code
                == 200
            )
            _simulate_delivery_http(client, body["event_id"], "consumer-A")

        resp_high = client.post(
            f"/events/{second['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp_high.status_code == 200
        high_seq = resp_high.json()["seq"]

        resp_low = client.post(
            f"/events/{first['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp_low.status_code == 200
        assert resp_low.json()["acked"] is True
        assert resp_low.json()["seq"] < high_seq

        db = eb_app.app.state.db
        delivery = db.execute(
            "SELECT acked FROM consumer_delivery WHERE consumer_id = ? AND event_id = ?",
            ("consumer-A", first["event_id"]),
        ).fetchone()
        assert delivery["acked"] == 1
        offset = db.execute(
            "SELECT offset FROM consumer_offsets WHERE consumer_id = ?",
            ("consumer-A",),
        ).fetchone()
        assert offset["offset"] == high_seq

    def test_two_consumers_ack_same_event_independently(self, client: Any) -> None:
        """Two distinct consumer_ids can each ACK the same event_id independently."""
        body = _event()
        resp = client.post(
            "/publish", json=body, headers=eventbus_auth_headers("publisher")
        )
        assert resp.status_code == 200

        _simulate_delivery_http(client, body["event_id"], "consumer-a")
        _simulate_delivery_http(client, body["event_id"], "consumer-b")

        resp_a = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-a"}
        )
        assert resp_a.status_code == 200
        data_a = resp_a.json()
        assert data_a["acked"] is True
        assert data_a.get("already_acked") is not True

        resp_b = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-b"}
        )
        assert resp_b.status_code == 200
        data_b = resp_b.json()
        assert data_b["acked"] is True
        assert data_b.get("already_acked") is not True


class TestNackEvent:
    def _publish_with_publisher(self, client: TestClient, body: dict[str, Any]) -> int:
        """Publish an event using the publisher token."""
        publisher_headers = {"Authorization": "Bearer publisher-token"}
        resp = client.post("/publish", json=body, headers=publisher_headers)
        return int(resp.status_code)

    def test_nack_event_increments_failure_count(self, db: sqlite3.Connection) -> None:
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        result = nack_event(db, ev["event_id"], consumer_id="consumer-A")
        assert result == NackResult("ok", consumer_failure_count=1)

    def test_nack_event_increments_again(self, db: sqlite3.Connection) -> None:
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        result1 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-1"
        )
        assert result1 == NackResult("ok", consumer_failure_count=1)

        result2 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-2"
        )
        assert result2 == NackResult("ok", consumer_failure_count=2)

    def test_nack_event_not_found(self, db: sqlite3.Connection) -> None:
        from eventbus.delivery_repo import nack_event

        result = nack_event(db, "nonexistent-event", consumer_id="consumer-A")
        assert result == NackResult("not_found")

    def test_nack_missing_consumer_id_raises_type_error(
        self, db: sqlite3.Connection
    ) -> None:
        """consumer_id is a required positional argument; omitting it raises TypeError."""
        from eventbus.delivery_repo import nack_event

        with pytest.raises(TypeError):
            # Intentional contract test: omit the required consumer_id to pin the
            # TypeError at runtime; mypy correctly flags the missing argument.
            nack_event(db, "some-event")  # type: ignore[call-arg]  # — intentional contract test: omit the required consumer_id to pin the TypeError at runtime

    def test_nack_empty_consumer_id_raises_value_error(
        self, db: sqlite3.Connection
    ) -> None:
        """An empty consumer_id raises ValueError before any query writes delivery state."""
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        with pytest.raises(ValueError):
            nack_event(db, ev["event_id"], consumer_id="")

        # The guard runs before any query: no consumer_delivery row was written.
        row = db.execute(
            "SELECT * FROM consumer_delivery WHERE event_id = ?", (ev["event_id"],)
        ).fetchone()
        assert row is None

    def test_nack_per_consumer_acked_then_nack_returns_invalid_transition(
        self, db: sqlite3.Connection
    ) -> None:
        """NACK from consumer C for event E, when C has already ACKed E, returns NackResult("invalid_state")."""
        from eventbus.delivery_repo import ack_event_for_consumer, nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        # Consumer A ACKs the event
        found, newly_acked, _ = ack_event_for_consumer(
            db, ev["event_id"], "consumer-A", "2026-06-22T13:00:00Z"
        )
        assert found is True
        assert newly_acked is True

        # Consumer A sends NACK — should be rejected
        result = nack_event(db, ev["event_id"], consumer_id="consumer-A")
        assert result == NackResult("invalid_state")

    def test_nack_different_consumer_after_same_consumer_acks(
        self, db: sqlite3.Connection
    ) -> None:
        """Consumer D (different consumer) can still NACK event E after consumer A ACKed it."""
        from eventbus.delivery_repo import ack_event_for_consumer, nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        # Consumer A ACKs the event
        found, newly_acked, _ = ack_event_for_consumer(
            db, ev["event_id"], "consumer-A", "2026-06-22T13:00:00Z"
        )
        assert found is True
        assert newly_acked is True

        # Consumer B sends NACK — should succeed
        result = nack_event(db, ev["event_id"], consumer_id="consumer-B")
        assert result == NackResult("ok", consumer_failure_count=1)

    def test_nack_http_409_on_per_consumer_acked(
        self, principal_client: TestClient
    ) -> None:
        """HTTP NACK returns 409 when same consumer ACKed then NACKs."""
        body = _event()
        resp = self._publish_with_publisher(principal_client, body)
        assert resp == 200

        # Simulate delivery to consumer-A
        _simulate_delivery_http(principal_client, body["event_id"], "consumer-A")

        # Consumer-A ACKs
        resp = principal_client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp.status_code == 200

        # Consumer-A NACKs — should get 409
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "consumer-A",
                "idempotency_key": "test-key-1",
            },
        )
        assert resp.status_code == 409
        data = resp.json()
        assert data["detail"] == "event already acknowledged"

    def test_nack_http_200_on_different_consumer_after_acked(
        self, client: TestClient
    ) -> None:
        """HTTP NACK returns 200 when different consumer NACKs after same consumer ACKed."""
        body = _event()
        resp = client.post(
            "/publish", json=body, headers=eventbus_auth_headers("publisher")
        )
        assert resp.status_code == 200

        # Simulate delivery to consumer-A
        _simulate_delivery_http(client, body["event_id"], "consumer-A")

        # Consumer-A ACKs
        resp = client.post(
            f"/events/{body['event_id']}/ack", params={"consumer_id": "consumer-A"}
        )
        assert resp.status_code == 200

        # Consumer-B NACKs — should succeed
        resp = client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "consumer-B",
                "idempotency_key": "test-key-2",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["consumer_delivery_failure_count"] == 1

    def test_nack_event_principal_ownership_validation(
        self, principal_client: TestClient
    ) -> None:
        """NACK endpoint validates principal owns the requested consumer ID."""
        body = _event()
        resp = self._publish_with_publisher(principal_client, body)
        assert resp == 200

        # Simulate delivery to an authorized consumer first
        _simulate_delivery_http(principal_client, body["event_id"], "consumer-A")

        # Try to NACK with a consumer ID not owned by the principal
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "unauthorized-consumer",
                "idempotency_key": "test-key-3",
            },
        )
        # Authorization check (403) should come before delivery check (409)
        assert resp.status_code in (403, 409)

    def test_nack_event_delivery_record_atomic(
        self, principal_client: TestClient
    ) -> None:
        """NACK accepts the event and records the failure atomically; no separate pre-delivery gate exists."""
        body = _event()
        resp = self._publish_with_publisher(principal_client, body)
        assert resp == 200

        # NACKing without a prior delivery still succeeds and records the failure atomically
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "consumer-A",
                "idempotency_key": "test-key-4",
            },
        )
        assert resp.status_code == 200

    def test_nack_event_mandatory_consumer_id(
        self, principal_client: TestClient
    ) -> None:
        """NACK endpoint requires consumer_id parameter."""
        body = _event()
        resp = self._publish_with_publisher(principal_client, body)
        assert resp == 200

        # Try to NACK without providing consumer_id — FastAPI returns 422 for missing required param
        resp = principal_client.post("/nack", params={"event_id": body["event_id"]})
        assert resp.status_code == 422


class TestNackIdempotency:
    """Tests for NACK idempotency under the recommended latest-key-only model."""

    def test_nack_same_key_no_increment(self, db: sqlite3.Connection) -> None:
        """A repeated delivery-attempt key does not increment the failure counter."""
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        result1 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-A"
        )
        assert result1 == NackResult("ok", consumer_failure_count=1)

        result2 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-A"
        )
        assert result2 == NackResult(
            "ok", consumer_failure_count=1
        )  # second call is a no-op

    def test_nack_distinct_key_and_boundary(self, db: sqlite3.Connection) -> None:
        """Different keys each count once; a non-latest key counts as a new attempt (latest-key-only)."""
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        result1 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="A"
        )
        assert result1 == NackResult("ok", consumer_failure_count=1)

        result2 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="B"
        )
        assert result2 == NackResult("ok", consumer_failure_count=2)

        result3 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="A"
        )
        assert result3 == NackResult(
            "ok", consumer_failure_count=3
        )  # "A retry": non-latest → count=3

    def test_nack_concurrent_same_key_collapses(self, db: sqlite3.Connection) -> None:
        """Sequential same-key retries collapse to a single increment.

        Note: SQLite connections are not thread-safe, so true concurrent testing
        is not possible here. Sequential retries of the same key are tested instead.
        """
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        result1 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-A"
        )
        assert result1 == NackResult("ok", consumer_failure_count=1)

        result2 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-A"
        )
        assert result2 == NackResult("ok", consumer_failure_count=1)  # no-op

        result3 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-A"
        )
        assert result3 == NackResult("ok", consumer_failure_count=1)  # still no-op

    def test_nack_max_retry_minus_one_boundary(self, db: sqlite3.Connection) -> None:
        """At max_retry - 1, the next distinct key increments the counter (DLQ promotion is HTTP-layer)."""
        from eventbus.delivery_repo import nack_event

        ev = _event()
        db.execute(
            "INSERT INTO events (event_id, topic, payload, producer, published_at) VALUES (?, ?, ?, ?, ?)",
            (
                ev["event_id"],
                ev["topic"],
                json.dumps(ev["payload"]),
                ev["producer"],
                ev["published_at"],
            ),
        )
        db.commit()

        # Simulate max_retry=2: at count=1 (max_retry - 1), no promotion yet
        result1 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-1"
        )
        assert result1 == NackResult("ok", consumer_failure_count=1)

        # At count=2 (max_retry), the counter increments (promotion is HTTP-layer)
        result2 = nack_event(
            db, ev["event_id"], consumer_id="consumer-A", last_nack_attempt="key-2"
        )
        assert result2 == NackResult("ok", consumer_failure_count=2)


class TestNackPrincipalValidation:
    """Tests for Principal field validation in nack endpoint."""

    @pytest.mark.asyncio
    async def test_nack_with_insufficient_roles_returns_403(self) -> None:
        """A publisher cannot NACK events (requires CONSUMER role)."""
        from unittest.mock import MagicMock

        from eventbus.auth import Principal, Role, require_role
        from fastapi import HTTPException
        from fastapi.requests import Request
        from pytest import raises as pytest_raises

        dep = require_role(Role.CONSUMER)
        mock_request = MagicMock(spec=Request)
        mock_request.url.path = "/nack"
        mock_request.state.request_id = "test-request-id"
        mock_principals = MagicMock(spec=Principal)
        mock_principals.roles = {Role.PUBLISHER}
        with pytest_raises(HTTPException) as exc_info:
            await dep(mock_request, principal=mock_principals)
        assert exc_info.value.status_code == 403


class TestNackPairwiseAuthorization:
    """A NACK is authorized on the (consumer_id, event topic) pair before any write."""

    @staticmethod
    def _publish(client: TestClient, topic: str) -> dict[str, Any]:
        body = _event(topic)
        resp = client.post(
            "/publish", json=body, headers={"Authorization": "Bearer publisher-token"}
        )
        assert resp.status_code == 200
        return body

    @staticmethod
    def _delivery_rows() -> list[Any]:
        import eventbus.app as eb_app

        return list(
            eb_app.app.state.db.execute("SELECT * FROM consumer_delivery").fetchall()
        )

    def test_nack_with_other_consumers_id_returns_403(
        self, principal_client: TestClient
    ) -> None:
        body = self._publish(principal_client, "t")
        before = self._delivery_rows()
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "consumer-B",
                "idempotency_key": "pair-key-1",
            },
        )
        assert resp.status_code == 403
        assert self._delivery_rows() == before

    def test_nack_for_event_of_ungranted_topic_returns_403(
        self, principal_client: TestClient
    ) -> None:
        body = self._publish(principal_client, "other-topic")
        before = self._delivery_rows()
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": body["event_id"],
                "consumer_id": "consumer-A",
                "idempotency_key": "pair-key-2",
            },
        )
        assert resp.status_code == 403
        assert self._delivery_rows() == before

    def test_nack_for_unknown_event_still_returns_404(
        self, principal_client: TestClient
    ) -> None:
        resp = principal_client.post(
            "/nack",
            params={
                "event_id": "missing-event",
                "consumer_id": "consumer-A",
                "idempotency_key": "pair-key-3",
            },
        )
        assert resp.status_code == 404


@pytest.fixture
def dlq_fault_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    """TestClient with the periodic dlq_loop disabled, for injected-failure cycles.

    The repair contract is the subject of these tests: a live loop cycle would race
    with the fault injection and the direct worker calls.
    """
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=2,
        **eventbus_test_tokens("test-token"),
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    async def _no_loop(app: Any) -> None:
        """Disable the periodic dlq_loop: these tests drive the worker explicitly."""

    monkeypatch.setattr(eb_app, "_dlq_loop", _no_loop)

    with TestClient(eb_app.app) as c:
        c.auth = ConsumerCredentialAuth()
        c.headers["Authorization"] = eventbus_auth_headers("consumer")["Authorization"]
        yield c


def _nack(dlq_client: Any, event_id: str, key: str) -> Any:
    """POST /nack for the shared test consumer with one attempt key."""
    return dlq_client.post(
        "/nack",
        params={
            "event_id": event_id,
            "consumer_id": "test-consumer",
            "idempotency_key": key,
        },
    )


def _failure_count(db: Any, event_id: str) -> int:
    """Current per-consumer delivery-failure count for the shared test consumer."""
    row: Any = db.execute(
        "SELECT consumer_delivery_failure_count FROM consumer_delivery "
        "WHERE consumer_id = ? AND event_id = ?",
        ("test-consumer", event_id),
    ).fetchone()
    return int(row[0]) if row else 0


def _outbox_rows(db: Any, event_id: str) -> list[Any]:
    """Every dlq_outbox row recorded for the event."""
    rows: list[Any] = list(
        db.execute(
            "SELECT status, attempts FROM dlq_outbox WHERE event_id = ?", (event_id,)
        )
    )
    return rows


def _artifacts(tmp_path: Path) -> list[Path]:
    """DLQ artifacts currently on disk."""
    return list((tmp_path / "deadletter").glob("*.json"))


def _run_outbox_once(tmp_path: Path) -> dict[str, int]:
    """Run one synchronous process_outbox cycle (stand-in for a dlq_loop tick)."""
    import asyncio

    from eventbus import app as eb_app
    from eventbus.dlq import process_outbox

    db: Any = eb_app.app.state.db
    cfg: Any = eb_app.app.state.config

    async def _runner(fn: Any) -> Any:
        return fn()

    result: dict[str, int] = asyncio.run(
        process_outbox(db, str(tmp_path / "deadletter"), cfg, _runner)
    )
    return result


def _make_outbox_due(db: Any) -> None:
    """Mark every pending outbox row due now (stand-in for the backoff elapsing)."""
    from eventbus.dlq import now_iso

    db.execute(
        "UPDATE dlq_outbox SET next_attempt_at = ? WHERE status = 'pending'",
        (now_iso(),),
    )
    db.commit()


def test_nack_crash_before_outbox_insert_is_repaired_by_sweep(
    dlq_fault_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """evbc001 REQ-003 window (a): one sweep cycle repairs a promotion that died.

    The injected failure lands between the dlq_at UPDATE and its dlq_outbox insert,
    so the promotion transaction never commits. sweep_orphans re-evaluates
    is_promotable and completes the promotion in one background cycle; the repeated
    attempt key never increments the counter or duplicates the request row.
    """
    from eventbus import app as eb_app
    from eventbus import dlq

    db: Any = eb_app.app.state.db
    ev = _event(topic="dlq")
    event_id = ev["event_id"]
    published = dlq_fault_client.post(
        "/publish", json=ev, headers=eventbus_auth_headers("publisher")
    )
    assert published.status_code == 200

    state = {"fail": False}
    real_insert = dlq.insert_outbox_row

    def flaky_insert(conn: Any, target: str, requested_at: str) -> None:
        if state["fail"]:
            raise RuntimeError("simulated crash before the outbox insert")
        real_insert(conn, target, requested_at)

    monkeypatch.setattr(dlq, "insert_outbox_row", flaky_insert)
    failing_client = TestClient(dlq_fault_client.app, raise_server_exceptions=False)
    failing_client.headers["Authorization"] = eventbus_auth_headers("consumer")[
        "Authorization"
    ]

    first = _nack(dlq_fault_client, event_id, "window-a-key-1")
    assert first.status_code == 200
    assert first.json()["consumer_delivery_failure_count"] == 1
    assert "dlq_promoted" not in first.json()

    state["fail"] = True
    assert _nack(failing_client, event_id, "window-a-key-2").status_code == 500
    db.rollback()  # the crash boundary: the partial promotion transaction is discarded

    assert (
        db.execute(
            "SELECT dlq_at FROM events WHERE event_id = ?", (event_id,)
        ).fetchone()["dlq_at"]
        is None
    )
    assert _outbox_rows(db, event_id) == []
    assert _artifacts(tmp_path) == []

    # the repeated attempt key is idempotent: no counter growth, no half-promotion
    assert _nack(failing_client, event_id, "window-a-key-2").status_code == 500
    db.rollback()
    assert _failure_count(db, event_id) == 2
    assert _outbox_rows(db, event_id) == []

    # one background sweep cycle repairs the promotion and carries its request row
    state["fail"] = False
    promoted_before = _counter("eventbus_dlq_promotion_total")
    assert dlq.sweep_orphans(db, max_retry=2) == 1
    assert _counter("eventbus_dlq_promotion_total") == promoted_before + 1
    assert (
        db.execute(
            "SELECT dlq_at FROM events WHERE event_id = ?", (event_id,)
        ).fetchone()["dlq_at"]
        is not None
    )
    rows = _outbox_rows(db, event_id)
    assert len(rows) == 1
    assert rows[0]["status"] == "pending"

    # exactly one artifact, and further cycles add nothing
    assert _run_outbox_once(tmp_path)["generated"] == 1
    assert len(_artifacts(tmp_path)) == 1

    assert dlq.sweep_orphans(db, max_retry=2) == 0
    repeat = _run_outbox_once(tmp_path)
    assert repeat["processed"] == 0
    assert repeat["generated"] == 0
    assert len(_artifacts(tmp_path)) == 1
    assert len(_outbox_rows(db, event_id)) == 1
    assert _failure_count(db, event_id) == 2


def test_nack_artifact_write_failure_is_re_driven_by_outbox(
    dlq_fault_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """evbc001 REQ-003 window (b): a failed artifact write is re-driven by the worker.

    The promotion commits together with its dlq_outbox request row, then the injected
    failure breaks the artifact write. The persisted pending row is re-driven by the
    next process_outbox cycle; a restart reading the same row and a repeated cycle
    never duplicate the row or the artifact.
    """
    from eventbus import app as eb_app
    from eventbus import dlq

    db: Any = eb_app.app.state.db
    ev = _event(topic="dlq")
    event_id = ev["event_id"]
    published = dlq_fault_client.post(
        "/publish", json=ev, headers=eventbus_auth_headers("publisher")
    )
    assert published.status_code == 200

    assert _nack(dlq_fault_client, event_id, "window-b-key-1").status_code == 200
    promoted = _nack(dlq_fault_client, event_id, "window-b-key-2")
    assert promoted.status_code == 200
    assert promoted.json()["dlq_promoted"] is True

    rows = _outbox_rows(db, event_id)
    assert len(rows) == 1
    assert rows[0]["status"] == "pending"
    assert _artifacts(tmp_path) == []

    state = {"fail": True}
    real_write = dlq._atomic_write

    def flaky_write(deadletter_dir: str, target: str, record: Any) -> None:
        if state["fail"]:
            raise OSError("simulated artifact write failure")
        real_write(deadletter_dir, target, record)

    monkeypatch.setattr(dlq, "_atomic_write", flaky_write)

    report = _run_outbox_once(tmp_path)
    assert report == {
        "processed": 1,
        "generated": 0,
        "failed_attempts": 1,
        "terminal_failed": 0,
    }
    row = _outbox_rows(db, event_id)[0]
    assert row["status"] == "pending"
    assert row["attempts"] == 1
    assert _artifacts(tmp_path) == []

    # a restarted worker sees the same durable request: fresh connection, same row
    from eventbus.db_conn import open_db

    reopened = open_db(str(tmp_path / "eventbus.sqlite"))
    try:
        durable = _outbox_rows(reopened, event_id)
        assert len(durable) == 1
        assert durable[0]["status"] == "pending"
    finally:
        reopened.close()

    # the row is due again after its backoff: re-driven to exactly one artifact
    state["fail"] = False
    _make_outbox_due(db)
    assert _run_outbox_once(tmp_path)["generated"] == 1
    assert len(_artifacts(tmp_path)) == 1

    repeat = _run_outbox_once(tmp_path)
    assert repeat["processed"] == 0
    assert repeat["generated"] == 0
    assert len(_artifacts(tmp_path)) == 1
    assert len(_outbox_rows(db, event_id)) == 1
    row = _outbox_rows(db, event_id)[0]
    assert row["status"] == "done"
    assert row["attempts"] == 1
    assert _failure_count(db, event_id) == 2


def test_publish_ack_nack_and_promotion_are_counted(client: Any) -> None:
    names = (
        "eventbus_publish_total",
        "eventbus_ack_total",
        "eventbus_nack_total",
        "eventbus_dlq_promotion_total",
    )
    before = {name: _counter(name) for name in names}
    publisher = eventbus_auth_headers("publisher")

    def publish(event_id: str) -> None:
        response = client.post(
            "/publish",
            headers=publisher,
            json={
                "event_id": event_id,
                "topic": "t",
                "payload": {},
                "producer": "p",
                "published_at": "2026-06-22T11:56:00Z",
            },
        )
        assert response.status_code == 200

    acked, nacked = str(uuid.uuid4()), str(uuid.uuid4())
    for event_id in (acked, acked, nacked):
        publish(event_id)
    for _ in range(2):
        response = client.post(f"/events/{acked}/ack?consumer_id=consumer-A")
        assert response.status_code == 200
    for attempt in ("k1", "k2"):
        assert _nack(client, nacked, attempt).status_code == 200

    assert {name: _counter(name) - before[name] for name in names} == {
        "eventbus_publish_total": 2,
        "eventbus_ack_total": 1,
        "eventbus_nack_total": 2,
        "eventbus_dlq_promotion_total": 1,
    }
