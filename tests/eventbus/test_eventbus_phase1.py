from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import (
    eventbus_auth_headers,
    eventbus_test_tokens,
)


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from eventbus import app as eb_app
    from eventbus.config import EventBusConfig

    cfg = EventBusConfig(
        port=8015,
        db_path=str(tmp_path / "eventbus.sqlite"),
        storage_dir=str(tmp_path / "storage"),
        deadletter_dir=str(tmp_path / "deadletter"),
        max_retry=3,
        **eventbus_test_tokens("test-token"),
    )
    monkeypatch.setattr(eb_app, "load_config", lambda path=None: cfg)
    schema_path = (
        Path(__file__).parent.parent.parent / "schemas" / "event_envelope.json"
    )
    monkeypatch.setattr(eb_app, "get_schema_path", lambda: schema_path)

    with TestClient(eb_app.app) as c:
        c.headers["Authorization"] = eventbus_auth_headers("publisher")["Authorization"]
        yield c


def _event(topic: str = "test.topic") -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "topic": topic,
        "payload": {"key": "value"},
        "producer": "test-producer",
        "published_at": "2026-06-22T11:56:00Z",
    }


def test_health_returns_ok(client: TestClient) -> None:
    r = client.get("/health", headers=eventbus_auth_headers("monitoring"))
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert body["dlq_task"] == "running"


def test_publish_inserts_event(client: TestClient, tmp_path: Path) -> None:
    ev = _event()
    r = client.post("/publish", json=ev)
    assert r.status_code == 200
    body = r.json()
    assert body["event_id"] == ev["event_id"]
    assert body["seq"] >= 1
    with sqlite3.connect(tmp_path / "eventbus.sqlite") as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM events WHERE event_id = ?",
            (ev["event_id"],),
        ).fetchone()[0]
    assert count == 1
    assert not (tmp_path / "storage" / "events.jsonl").exists()


def test_publish_idempotent(client: TestClient) -> None:
    ev = _event()
    r1 = client.post("/publish", json=ev)
    r2 = client.post("/publish", json=ev)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["seq"] == r2.json()["seq"]


def test_publish_invalid_schema(client: TestClient) -> None:
    r = client.post("/publish", json={"invalid": "body"})
    assert r.status_code == 422
