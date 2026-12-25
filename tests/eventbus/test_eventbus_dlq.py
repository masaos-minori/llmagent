from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Any
from unittest.mock import patch

import orjson
import pytest
from eventbus.auth import _derive_token_fingerprint
from fastapi.testclient import TestClient

from tests.eventbus.eventbus_helpers import eventbus_auth_headers, eventbus_test_tokens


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

    with TestClient(eb_app.app) as c:
        c.headers["Authorization"] = eventbus_auth_headers("publisher")["Authorization"]
        yield c


def _event(topic: str = "t") -> dict[str, Any]:
    return {
        "event_id": str(uuid.uuid4()),
        "topic": topic,
        "payload": {},
        "producer": "p",
        "published_at": "2026-06-22T12:00:00Z",
    }


def _dlq_failure_counter() -> float:
    """Current DLQ file-write failure counter, registering it if needed."""
    from eventbus import dlq
    from prometheus_client import REGISTRY

    # Ensure the counter is registered (may have been unregistered by a prior test's cleanup)
    if dlq._dlq_file_write_failure_counter not in REGISTRY._collector_to_names:
        try:
            REGISTRY.register(dlq._dlq_file_write_failure_counter)
        except ValueError:
            pass
    return REGISTRY.get_sample_value("eventbus_dlq_file_write_failure_total") or 0.0


def _outbox_failure_counter() -> float:
    """Current dlq_outbox attempt-failure counter, registering it if needed."""
    from eventbus import dlq
    from prometheus_client import REGISTRY

    if dlq._dlq_outbox_attempt_failure_counter not in REGISTRY._collector_to_names:
        try:
            REGISTRY.register(dlq._dlq_outbox_attempt_failure_counter)
        except ValueError:
            pass
    return REGISTRY.get_sample_value("eventbus_dlq_outbox_attempt_failure_total") or 0.0


def _make_promotable(db: Any, event_id: str) -> None:
    """Insert a consumer_delivery record at the retry limit so the event is promotable."""
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", event_id),
    )
    db.commit()


def _drain_outbox(db: Any, deadletter_dir: str) -> dict[str, int]:
    """Run the dlq_outbox worker once, synchronously (dlqbox001).

    Promotion paths are DB-only since dlqbox001; DLQ files are materialized by
    process_outbox. Tests that assert file presence call this after a sweep or
    an inline promotion to stand in for the periodic worker pass.
    """
    from eventbus.config import EventBusConfig
    from eventbus.dlq import process_outbox

    cfg = EventBusConfig(
        port=8015,
        db_path=str(Path(deadletter_dir).parent / "eventbus.sqlite"),
        storage_dir=str(Path(deadletter_dir).parent / "storage"),
        deadletter_dir=deadletter_dir,
        max_retry=2,
        **eventbus_test_tokens("test-token"),
    )

    async def _runner(fn: Any) -> Any:
        return fn()

    result: dict[str, int] = asyncio.run(
        process_outbox(db, deadletter_dir, cfg, _runner)
    )
    return result


def test_dlq_promotion_when_retry_exhausted(client: TestClient, tmp_path: Path) -> None:
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    n = sweep_orphans(db, max_retry=2)
    assert n == 1
    # Sweep is DB-only (dlqbox001); the outbox worker materializes the file.
    _drain_outbox(db, str(tmp_path / "deadletter"))
    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    assert dlq_file.exists()
    record = orjson.loads(dlq_file.read_bytes())
    assert record["event_id"] == ev["event_id"]
    assert record["dlq_at"] is not None


def test_dlq_list(client: TestClient, tmp_path: Path) -> None:
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)

    r = client.get("/dlq", headers=eventbus_auth_headers("operator"))
    assert r.status_code == 200
    body = r.json()
    ids = [e["event_id"] for e in body["items"]]
    assert ev["event_id"] in ids
    for item in body["items"]:
        assert "delivery_failure_count" not in item
        assert "cycle_failure_count" not in item


# ---------------------------------------------------------------------------
# dlqbox001 promotion transaction contracts (REQ-002/REQ-003, AC-1/AC-2)
# ---------------------------------------------------------------------------


def test_inline_promotion_inserts_pending_outbox_row_without_file(
    client: TestClient, tmp_path: Path
) -> None:
    """An inline NACK promotion commits dlq_at + a pending outbox row and writes no file."""
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    for key in ("promotion-txn-nack-1", "promotion-txn-nack-2"):
        r = client.post(
            f"/nack?event_id={ev['event_id']}&consumer_id=test-consumer"
            f"&idempotency_key={key}",
            headers=eventbus_auth_headers("consumer"),
        )
        assert r.status_code == 200
    assert r.json().get("dlq_promoted") is True

    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is not None
    outbox = db.execute(
        "SELECT status, attempts FROM dlq_outbox WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert outbox is not None
    assert outbox["status"] == "pending"
    assert outbox["attempts"] == 0
    # AC-2: the inline path never writes the artifact itself.
    assert not (tmp_path / "deadletter" / f"{ev['event_id']}.json").exists()


def test_sweep_promotion_inserts_outbox_rows(
    client: TestClient, tmp_path: Path
) -> None:
    """Sweep promotion carries its dlq_outbox request row in the same transaction."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    _make_promotable(db, ev["event_id"])

    assert sweep_orphans(db, max_retry=2) == 1

    outbox = db.execute(
        "SELECT status, requested_at FROM dlq_outbox WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert outbox is not None
    assert outbox["status"] == "pending"
    assert outbox["requested_at"] is not None
    assert not (tmp_path / "deadletter" / f"{ev['event_id']}.json").exists()


def test_sweep_promotes_only_the_not_yet_promoted_event(
    client: TestClient, tmp_path: Path
) -> None:
    """One sweep over an already-promoted and a newly promotable event."""
    from eventbus import dlq
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    done, pending = _event(), _event()
    for ev in (done, pending):
        client.post("/publish", json=ev)
        _make_promotable(db, ev["event_id"])
    assert dlq.promote_single(db, done["event_id"]) is True
    before = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (done["event_id"],)
    ).fetchone()["dlq_at"]

    assert dlq.sweep_orphans(db, max_retry=2) == 1

    rows = db.execute("SELECT event_id FROM dlq_outbox ORDER BY event_id").fetchall()
    assert [r["event_id"] for r in rows] == sorted(
        [done["event_id"], pending["event_id"]]
    )
    after = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (done["event_id"],)
    ).fetchone()["dlq_at"]
    assert after == before


def test_racing_promotion_inserts_single_outbox_row(
    client: TestClient, tmp_path: Path
) -> None:
    """The rowcount guard means a second promotion attempt duplicates neither dlq_at nor the outbox row."""
    from eventbus import dlq
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    _make_promotable(db, ev["event_id"])

    assert dlq.promote_single(db, ev["event_id"]) is True
    # A racing second attempt sees dlq_at already set: rowcount 0, no second row.
    assert dlq.promote_single(db, ev["event_id"]) is False
    # The sweep likewise finds nothing left to promote.
    assert dlq.sweep_orphans(db, max_retry=2) == 0

    count = db.execute(
        "SELECT COUNT(*) AS c FROM dlq_outbox WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()["c"]
    assert count == 1


def test_dlq_requeue(client: TestClient, tmp_path: Path) -> None:
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    pub = client.post("/publish", json=ev)
    assert pub.status_code == 200
    original_seq = pub.json()["seq"]
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)

    r = client.post(
        f"/dlq/{ev['event_id']}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert r.status_code == 200
    body = r.json()
    assert body["requeued"] is True
    assert "new_event_id" in body
    assert body["new_event_id"] != ev["event_id"]
    uuid.UUID(body["new_event_id"], version=4)
    # new_event_id and new_seq come from the same atomic result: the descendant
    # row insert and the seq assignment happen in one transaction, so new_seq is
    # strictly greater than the original seq.
    assert "new_seq" in body
    assert isinstance(body["new_seq"], int)
    assert body["new_seq"] > original_seq

    # Original event remains in DLQ (lineage model: original row's dlq_at IS NOT NULL)
    r2 = client.get("/dlq", headers=eventbus_auth_headers("operator"))
    body2 = r2.json()
    ids = [e["event_id"] for e in body2["items"]]
    assert ev["event_id"] in ids

    # New event exists with redelivered_from set
    new_row = db.execute(
        "SELECT event_id, redelivered_from FROM events WHERE event_id = ?",
        (body["new_event_id"],),
    ).fetchone()
    assert new_row is not None
    assert new_row["redelivered_from"] == ev["event_id"]


def test_requeue_records_lineage_on_new_event(
    client: TestClient, tmp_path: Path
) -> None:
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)

    # Requeue once — new row inserted with redelivered_from
    r = client.post(
        f"/dlq/{ev['event_id']}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert r.status_code == 200
    body = r.json()
    assert body["requeued"] is True
    new_event_id = body["new_event_id"]

    # Original DLQ row retains its dlq_at lineage marker
    orig_row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert orig_row["dlq_at"] is not None

    # New row has redelivered_from set
    new_row = db.execute(
        "SELECT redelivered_from FROM events WHERE event_id = ?",
        (new_event_id,),
    ).fetchone()
    assert new_row["redelivered_from"] == ev["event_id"]
    assert orig_row["dlq_at"] is not None

    # Exhaust retries again — should promote to DLQ
    # Need to create a consumer_delivery record for the new descendant event
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", new_event_id),
    )
    db.commit()

    n = sweep_orphans(db, max_retry=2)
    assert n == 1
    _drain_outbox(db, str(tmp_path / "deadletter"))
    dlq_file = tmp_path / "deadletter" / f"{new_event_id}.json"
    assert dlq_file.exists()


def test_inline_dlq_promotion_on_nack(client: TestClient, tmp_path: Path) -> None:
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # First nack — consumer_delivery_failure_count becomes 1, below threshold of 2
    r = client.post(
        f"/nack?event_id={ev['event_id']}&consumer_id=test-consumer"
        "&idempotency_key=inline-nack-key-1",
        headers=eventbus_auth_headers("consumer"),
    )
    assert r.status_code == 200
    assert r.json()["consumer_delivery_failure_count"] == 1
    assert "dlq_promoted" not in r.json()

    # Second nack — consumer_delivery_failure_count becomes 2, hits threshold, inline promote
    # A distinct idempotency key is required: the same key would be skipped
    # as a duplicate NACK attempt (idempotency guard).
    r = client.post(
        f"/nack?event_id={ev['event_id']}&consumer_id=test-consumer"
        "&idempotency_key=inline-nack-key-2",
        headers=eventbus_auth_headers("consumer"),
    )
    assert r.status_code == 200
    assert r.json()["consumer_delivery_failure_count"] == 2
    assert r.json().get("dlq_promoted") is True

    # Inline promotion is DB-only (dlqbox001); the worker materializes the file.
    _drain_outbox(db, str(tmp_path / "deadletter"))
    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    assert dlq_file.exists()
    record = orjson.loads(dlq_file.read_bytes())
    assert record["event_id"] == ev["event_id"]
    assert record["dlq_at"] is not None

    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert row["dlq_at"] is not None


def test_inline_dlq_promotion_skipped_below_threshold(
    client: TestClient, tmp_path: Path
) -> None:
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Nack once — below threshold of 2, no DLQ promotion
    r = client.post(
        f"/nack?event_id={ev['event_id']}&consumer_id=test-consumer"
        "&idempotency_key=below-threshold-nack-key",
        headers=eventbus_auth_headers("consumer"),
    )
    assert r.status_code == 200
    assert r.json()["consumer_delivery_failure_count"] == 1
    assert "dlq_promoted" not in r.json()

    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    assert not dlq_file.exists()

    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert row["dlq_at"] is None


def test_inline_dlq_promotion_not_found(client: TestClient) -> None:
    r = client.post(
        "/nack?event_id=nonexistent&consumer_id=test-consumer"
        "&idempotency_key=not-found-nack-key",
        headers=eventbus_auth_headers("consumer"),
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "event not found"


def test_nack_on_already_dlq_event_does_not_repromote(
    client: TestClient, tmp_path: Path
) -> None:
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    # Nack an already-DLQ'd event — should return 409 Conflict, not increment count
    r = client.post(
        f"/nack?event_id={ev['event_id']}&consumer_id=test-consumer"
        "&idempotency_key=already-dlq-nack-key",
        headers=eventbus_auth_headers("consumer"),
    )
    assert r.status_code == 409
    assert "event already in dead letter queue" in r.json()["detail"]

    dlq_files = list((tmp_path / "deadletter").glob("*.json"))
    assert len(dlq_files) == 1


def test_requeue_non_dlq_event_fails(client: TestClient, tmp_path: Path) -> None:
    """Requeue should fail with 409 for events not currently in DLQ."""
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Requeue an event that is NOT in DLQ — should return 409 Conflict
    r = client.post(
        f"/dlq/{ev['event_id']}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert r.status_code == 409, f"Expected 409, got {r.status_code}: {r.text}"

    # No lineage row is created for a non-DLQ event
    desc = db.execute(
        "SELECT COUNT(*) FROM events WHERE redelivered_from = ?",
        (ev["event_id"],),
    ).fetchone()[0]
    assert desc == 0


def test_requeue_unknown_event_returns_404(client: TestClient) -> None:
    """Requeue should return 404 for unknown events."""
    r = client.post(
        "/dlq/nonexistent-event-id/requeue", headers=eventbus_auth_headers("operator")
    )
    assert r.status_code == 404, f"Expected 404, got {r.status_code}: {r.text}"


def test_dlq_requeue_not_found_returns_404(client: TestClient) -> None:
    """Never published, so no events row exists -> repository status not_found -> 404."""
    missing_id = str(uuid.uuid4())
    resp = client.post(
        f"/dlq/{missing_id}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert resp.status_code == 404
    assert resp.json()["detail"] == "event not found"


def test_dlq_requeue_existing_not_in_dlq_returns_409(
    client: TestClient,
) -> None:
    """Published but never nacked: the events row exists but dlq_at is NULL ->
    repository status not_in_dlq -> 409."""
    body = _event("dlq")
    resp = client.post("/publish", json=body)
    assert resp.status_code == 200

    resp = client.post(
        f"/dlq/{body['event_id']}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "event is not in DLQ"


def test_promotion_commit_precedes_artifact_generation(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """dlqbox001 REQ-001: promotion commits dlq_at + outbox row before any file write.

    The old inline write failure could leave the row live with a written file. Since
    dlqbox001 the promotion path never touches the filesystem, so a later artifact
    failure can never roll the promoted row back.
    """
    from eventbus import dlq
    from eventbus.db_conn import open_db

    ev = _event()
    client.post("/publish", json=ev)
    db = open_db(str(tmp_path / "eventbus.sqlite"))
    _make_promotable(db, ev["event_id"])

    def _raise(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(dlq, "_atomic_write", _raise)

    promoted = dlq.promote_single(db, ev["event_id"])
    assert promoted is True
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is not None
    outbox = db.execute(
        "SELECT status, attempts FROM dlq_outbox WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert outbox["status"] == "pending"
    assert outbox["attempts"] == 0

    # The failure can now only happen in the worker, after the durable commit.
    report = _drain_outbox(db, str(tmp_path / "deadletter"))
    assert report["failed_attempts"] == 1
    outbox = db.execute(
        "SELECT status, attempts, last_error FROM dlq_outbox WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert outbox["status"] == "pending"
    assert outbox["attempts"] == 1
    assert "disk full" in str(outbox["last_error"])
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is not None  # the promoted row stands


def test_outbox_write_failure_meters_counter_and_records_attempt(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The outbox worker meters the artifact failure, records a bounded attempt, and keeps the row promoted."""
    from eventbus import dlq
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event("dlq-inline-io")
    client.post("/publish", json=ev)
    _make_promotable(db, ev["event_id"])
    dlq.sweep_orphans(db, max_retry=2)

    def _raise(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    before = _dlq_failure_counter()
    outbox_before = _outbox_failure_counter()
    monkeypatch.setattr(dlq, "_atomic_write", _raise)

    report = _drain_outbox(db, str(tmp_path / "deadletter"))
    assert report["processed"] == 1
    assert report["failed_attempts"] == 1
    assert _dlq_failure_counter() - before == 1
    assert _outbox_failure_counter() - outbox_before == 1
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is not None
    outbox = db.execute(
        "SELECT attempts, next_attempt_at FROM dlq_outbox WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert outbox["attempts"] == 1
    assert outbox["next_attempt_at"] is not None  # backoff scheduled (REQ-005)
    # No partial file is left behind by the failed atomic write.
    assert (
        not list((tmp_path / "deadletter").glob("*.json"))
        if (tmp_path / "deadletter").exists()
        else True
    )


def test_outbox_continues_after_one_event_write_failure(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failing artifact write is metered, recorded as an attempt, and isolated per event."""
    from eventbus import dlq
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev1 = _event("io-a")
    ev2 = _event("io-b")
    client.post("/publish", json=ev1)
    client.post("/publish", json=ev2)
    _make_promotable(db, ev1["event_id"])
    _make_promotable(db, ev2["event_id"])

    original = dlq._atomic_write

    def _flaky(deadletter_dir: str, event_id: str, record: Any) -> None:
        if event_id == ev1["event_id"]:
            raise OSError("transient disk error")
        original(deadletter_dir, event_id, record)

    monkeypatch.setattr(dlq, "_atomic_write", _flaky)

    before = _dlq_failure_counter()
    # Sweep is DB-only: the flaky artifact write cannot make it skip a promotion.
    promoted = dlq.sweep_orphans(db, max_retry=2)
    assert promoted == 2

    report = _drain_outbox(db, str(tmp_path / "deadletter"))
    assert report["processed"] == 2
    assert report["generated"] == 1
    assert report["failed_attempts"] == 1
    assert _dlq_failure_counter() - before == 1

    rows = db.execute(
        "SELECT event_id, dlq_at FROM events WHERE event_id IN (?, ?)",
        (ev1["event_id"], ev2["event_id"]),
    ).fetchall()
    dlq_at = {r["event_id"]: r["dlq_at"] for r in rows}
    assert (
        dlq_at[ev1["event_id"]] is not None
    )  # promoted row stands despite the failed write
    assert dlq_at[ev2["event_id"]] is not None
    assert (tmp_path / "deadletter" / f"{ev2['event_id']}.json").exists()
    assert not (tmp_path / "deadletter" / f"{ev1['event_id']}.json").exists()
    outbox1 = db.execute(
        "SELECT status, attempts, next_attempt_at FROM dlq_outbox WHERE event_id = ?",
        (ev1["event_id"],),
    ).fetchone()
    assert outbox1["status"] == "pending"
    assert outbox1["attempts"] == 1
    assert outbox1["next_attempt_at"] is not None

    # The pending row is due again once its backoff elapses; clearing it re-drives
    # the generation and the next worker pass repairs the event.
    db.execute(
        "UPDATE dlq_outbox SET next_attempt_at = NULL WHERE event_id = ?",
        (ev1["event_id"],),
    )
    db.commit()
    monkeypatch.setattr(dlq, "_atomic_write", original)
    report2 = _drain_outbox(db, str(tmp_path / "deadletter"))
    assert report2["processed"] == 1
    assert report2["generated"] == 1
    assert (tmp_path / "deadletter" / f"{ev1['event_id']}.json").exists()


def test_db_failure_during_promotion_is_repaired_by_next_sweep(
    client: TestClient, tmp_path: Path
) -> None:
    """A commit failure mid-promotion leaves the row live; the next sweep re-promotes it.

    dlqbox001: the promotion path writes no file, so the crash window that used to
    leave a file behind with a live row can no longer occur — the failure leaves
    neither dlq_at nor an outbox row committed.
    """
    import sqlite3

    from eventbus import dlq
    from eventbus.db_conn import open_db

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event("dlq-db-fail")
    client.post("/publish", json=ev)
    _make_promotable(db, ev["event_id"])

    class _CommitFailingConn:
        """Proxy connection whose first commit raises, simulating a crash at the promotion commit."""

        def __init__(self, inner: Any) -> None:
            self._inner = inner

        def execute(self, sql: str, params: Any = ()) -> Any:
            return self._inner.execute(sql, params)

        def commit(self) -> None:
            if not self._failed:
                self._failed = True
                raise sqlite3.OperationalError("disk I/O error")
            self._inner.commit()

        def rollback(self) -> None:
            self._inner.rollback()

        _failed = False

    before = _dlq_failure_counter()
    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        dlq.promote_single(
            _CommitFailingConn(db),  # type: ignore[arg-type]  # — test-only: proxy connection stand-in
            ev["event_id"],
        )

    # No file write happens on the promotion path; only file-write failures move the counter.
    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    assert not dlq_file.exists()
    assert _dlq_failure_counter() - before == 0

    # The proxy shares one underlying connection: roll back the un-committed dlq_at UPDATE
    # so the sweep sees the same state a fresh connection would.
    db.rollback()
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is None
    # The outbox insert rolled back with the stamp: nothing durable survived.
    count = db.execute(
        "SELECT COUNT(*) AS c FROM dlq_outbox WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()["c"]
    assert count == 0

    promoted = dlq.sweep_orphans(db, max_retry=2)
    assert promoted == 1
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert row["dlq_at"] is not None

    # The worker generates the artifact once; exactly one valid JSON record, no counter movement.
    _drain_outbox(db, str(tmp_path / "deadletter"))
    assert len(list((tmp_path / "deadletter").glob("*.json"))) == 1
    record = orjson.loads(dlq_file.read_bytes())
    assert record["event_id"] == ev["event_id"]
    assert record["dlq_at"] is not None
    assert _dlq_failure_counter() - before == 0


@pytest.mark.asyncio
async def test_concurrent_requeue_same_event(
    client: TestClient, tmp_path: Path
) -> None:
    """Concurrent requeue attempts on the same event must produce exactly one successful redelivery."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Create consumer_delivery record required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)

    from httpx import ASGITransport, AsyncClient

    async def requeue(event_id: str) -> dict[str, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=client.app), base_url="http://test"
        ) as ac:
            r = await ac.post(
                f"/dlq/{event_id}/requeue",
                headers=eventbus_auth_headers("operator"),
            )
            body: dict[str, Any] = r.json()
            return body

    results = await asyncio.gather(
        requeue(ev["event_id"]),
        requeue(ev["event_id"]),
        requeue(ev["event_id"]),
    )

    successes = [r for r in results if r.get("requeued")]
    failures = [r for r in results if not r.get("requeued")]

    assert len(successes) == 1
    assert len(failures) == 2

    success_body = successes[0]
    assert "new_event_id" in success_body
    assert "new_seq" in success_body
    assert isinstance(success_body["new_seq"], int)
    assert success_body["new_seq"] > 0

    for fail_body in failures:
        assert "error" in fail_body or "detail" in fail_body

    new_rows = db.execute(
        "SELECT COUNT(*) FROM events WHERE redelivered_from = ?",
        (ev["event_id"],),
    ).fetchone()[0]
    assert new_rows == 1


@pytest.mark.asyncio
async def test_concurrent_requeue_different_events(
    client: TestClient, tmp_path: Path
) -> None:
    """Concurrent requeue attempts on different events must both succeed independently."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans
    from httpx import ASGITransport, AsyncClient

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev1 = _event(topic="t1")
    ev2 = _event(topic="t2")
    client.post("/publish", json=ev1)
    client.post("/publish", json=ev2)
    # Create consumer_delivery records required for ADR-006 INV-13 per-consumer DLQ promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev1["event_id"]),
    )
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-B", ev2["event_id"]),
    )
    db.commit()

    sweep_orphans(db, max_retry=2)

    async def requeue(event_id: str) -> dict[str, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=client.app), base_url="http://test"
        ) as ac:
            r = await ac.post(
                f"/dlq/{event_id}/requeue",
                headers=eventbus_auth_headers("operator"),
            )
            body: dict[str, Any] = r.json()
            return body

    results = await asyncio.gather(
        requeue(ev1["event_id"]),
        requeue(ev2["event_id"]),
    )

    assert all(r.get("requeued") for r in results)

    new_ids = {r["new_event_id"] for r in results}
    assert len(new_ids) == 2

    new_seqs = {r["new_seq"] for r in results}
    assert len(new_seqs) == 2

    new_rows = db.execute(
        "SELECT COUNT(*) FROM events WHERE redelivered_from IN (?, ?)",
        (ev1["event_id"], ev2["event_id"]),
    ).fetchone()[0]
    assert new_rows == 2


def test_reconciliation_orphan_file(client: TestClient, tmp_path: Path) -> None:
    """Orphan DLQ file (dlq_at IS NULL but .json exists) is resolved deterministically."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Create consumer_delivery record required for promotion
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev["event_id"]),
    )
    db.commit()

    # Create a DLQ file without promoting the DB row (orphan scenario)
    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    dlq_file.parent.mkdir(parents=True, exist_ok=True)
    import orjson

    dlq_file.write_bytes(orjson.dumps(ev))

    # Sweep should promote the event (file exists, so write succeeds)
    promoted = sweep_orphans(db, max_retry=2)
    assert promoted == 1

    # Verify the event was promoted (dlq_at set)
    row = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?",
        (ev["event_id"],),
    ).fetchone()
    assert row is not None
    assert row["dlq_at"] is not None


def test_reconciliation_missing_file(client: TestClient, tmp_path: Path) -> None:
    """Missing DLQ file (promoted event without .json) does not cause errors."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Promote the event normally
    dlq_file = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    dlq_file.parent.mkdir(parents=True, exist_ok=True)
    import orjson

    dlq_file.write_bytes(orjson.dumps(ev))
    sweep_orphans(db, max_retry=2)

    # Now delete the DLQ file (simulating loss)
    dlq_file.unlink()

    # Create another event that needs promotion
    ev2 = _event()
    client.post("/publish", json=ev2)
    db.execute(
        "INSERT INTO consumer_delivery (consumer_id, event_id, acked, consumer_delivery_failure_count) VALUES (?, ?, 0, 2)",
        ("consumer-A", ev2["event_id"]),
    )
    db.commit()

    # Sweep should not fail even though the first event's file is missing
    promoted = sweep_orphans(db, max_retry=2)
    assert promoted == 1  # Only ev2 should be promoted


# ---------------------------------------------------------------------------
# reconcile_missing_dlq_files (new) — rebuild lost DLQ files for promoted events
# ---------------------------------------------------------------------------


def test_reconcile_rebuilds_full_record_from_db(
    client: TestClient, tmp_path: Path
) -> None:
    """A promoted event whose file was lost is rebuilt byte-for-byte from SQLite."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Promote via sweep so the event has a DLQ record, then delete the file.
    _make_promotable(db, ev["event_id"])
    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    original_bytes = (tmp_path / "deadletter" / f"{ev['event_id']}.json").read_bytes()
    (tmp_path / "deadletter" / f"{ev['event_id']}.json").unlink()

    # Reconcile returns {checked, rebuilt, failed, orphans, interrupted_tmp, mismatch};
    # the file is absent so it rebuilds.
    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert reconciled == {
        "checked": 1,
        "rebuilt": 1,
        "failed": 0,
        "orphans": 0,
        "interrupted_tmp": 0,
        "mismatch": 0,
    }

    rebuilt = (tmp_path / "deadletter" / f"{ev['event_id']}.json").read_bytes()
    assert rebuilt == original_bytes  # byte-for-byte identical to sweep-time record


def test_reconcile_ignores_unpromoted_events(
    client: TestClient, tmp_path: Path
) -> None:
    """Events with dlq_at IS NULL are not touched (only promoted events are reconciled)."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    # Never promoted: dlq_at stays NULL.
    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert reconciled == {
        "checked": 0,
        "rebuilt": 0,
        "failed": 0,
        "orphans": 0,
        "interrupted_tmp": 0,
        "mismatch": 0,
    }
    assert not (tmp_path / "deadletter" / f"{ev['event_id']}.json").exists()


def test_reconcile_is_idempotent_and_preserves_existing_file(
    client: TestClient, tmp_path: Path
) -> None:
    """Re-running reconcile on an intact file leaves it untouched (no rewrite, mtime preserved)."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)

    # Promote via sweep; do NOT delete the file, so reconcile must skip it.
    _make_promotable(db, ev["event_id"])
    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    target = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    stat_before = target.stat()
    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    # File already present and canonical: counted as checked, never rewritten.
    assert reconciled == {
        "checked": 1,
        "rebuilt": 0,
        "failed": 0,
        "orphans": 0,
        "interrupted_tmp": 0,
        "mismatch": 0,
    }
    stat_after = target.stat()
    assert (
        stat_before.st_mtime_ns == stat_after.st_mtime_ns
    )  # existing file not rewritten


def test_reconcile_isolates_single_event_write_failure(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    """A write failure for one event is skipped without blocking the others."""
    from eventbus import dlq
    from eventbus.db_conn import open_db
    from eventbus.dlq import _atomic_write, reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))

    ev1 = _event()
    ev2 = _event()
    client.post("/publish", json=ev1)
    client.post("/publish", json=ev2)

    for ev in (ev1, ev2):
        _make_promotable(db, ev["event_id"])
    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    # Delete both files; both are now reconcile targets.
    for ev in (ev1, ev2):
        (tmp_path / "deadletter" / f"{ev['event_id']}.json").unlink()

    # _atomic_write is a module-level function: (deadletter_dir, event_id, record).
    # Force the write of ev1 to fail; ev2 writes normally via the real function.
    def flaky_atomic_write(deadletter_dir, event_id, record):
        if event_id == ev1["event_id"]:
            raise OSError("simulated disk failure")
        return _atomic_write(deadletter_dir, event_id, record)

    monkeypatch.setattr(dlq, "_atomic_write", flaky_atomic_write)

    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    # ev1 fails, ev2 succeeds: checked=2, rebuilt=1, failed=1.
    assert reconciled == {
        "checked": 2,
        "rebuilt": 1,
        "failed": 1,
        "orphans": 0,
        "interrupted_tmp": 0,
        "mismatch": 0,
    }

    assert (tmp_path / "deadletter" / f"{ev2['event_id']}.json").exists()
    assert not (tmp_path / "deadletter" / f"{ev1['event_id']}.json").exists()

    # Both events were promoted by sweep (dlq_at set); only the file differs.
    row1 = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev1["event_id"],)
    ).fetchone()
    row2 = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev2["event_id"],)
    ).fetchone()
    assert row1["dlq_at"] is not None
    assert row2["dlq_at"] is not None

    # The single write failure was metered on the failure counter.
    assert _dlq_failure_counter() >= 1.0


def test_reconcile_concurrent_callers_under_db_lock(
    client: TestClient, tmp_path: Path
) -> None:
    """Two callers each holding get_db_lock() reconcile their events without corruption."""
    import threading

    from eventbus.db_conn import get_db_lock, open_db
    from eventbus.dlq import reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))

    ev_a = _event()
    ev_b = _event()
    client.post("/publish", json=ev_a)
    client.post("/publish", json=ev_b)

    for ev in (ev_a, ev_b):
        _make_promotable(db, ev["event_id"])
    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    # Delete both files; both are now reconcile targets.
    for ev in (ev_a, ev_b):
        (tmp_path / "deadletter" / f"{ev['event_id']}.json").unlink()

    # get_db_lock() is a non-reentrant threading.Lock, so two callers that both hold
    # it serialize by design. Each worker mirrors the real caller: hold the lock
    # around the whole reconcile call. No sleeps or barriers.
    def worker() -> None:
        with get_db_lock():
            reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))

    t_a = threading.Thread(target=worker)
    t_b = threading.Thread(target=worker)
    t_a.start()
    t_b.start()
    t_a.join()
    t_b.join()

    for ev in (ev_a, ev_b):
        assert (tmp_path / "deadletter" / f"{ev['event_id']}.json").exists()
        row = db.execute(
            "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
        ).fetchone()
        assert row["dlq_at"] is not None


def test_reconcile_counts_orphan_file_without_deleting(
    client: TestClient, tmp_path: Path
) -> None:
    """REQ-007: a DLQ file with no promoted row and no done outbox row is counted, not deleted."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    deadletter = tmp_path / "deadletter"
    deadletter.mkdir(parents=True, exist_ok=True)
    orphan = deadletter / f"{uuid.uuid4()}.json"
    orphan.write_bytes(orjson.dumps({"event_id": orphan.stem, "topic": "ghost"}))

    reconciled = reconcile_missing_dlq_files(db, str(deadletter))
    assert reconciled == {
        "checked": 0,
        "rebuilt": 0,
        "failed": 0,
        "orphans": 1,
        "interrupted_tmp": 0,
        "mismatch": 0,
    }
    assert orphan.exists()  # report-only: reconcile never deletes


def test_reconcile_counts_interrupted_tmp_leftovers(
    client: TestClient, tmp_path: Path
) -> None:
    """REQ-007: .dlq_tmp_* leftovers from interrupted atomic writes are counted, not removed."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    deadletter = tmp_path / "deadletter"
    deadletter.mkdir(parents=True, exist_ok=True)
    leftover = deadletter / ".dlq_tmp_leftover_0001"
    leftover.write_bytes(b'{"partial": true}')

    reconciled = reconcile_missing_dlq_files(db, str(deadletter))
    assert reconciled == {
        "checked": 0,
        "rebuilt": 0,
        "failed": 0,
        "orphans": 0,
        "interrupted_tmp": 1,
        "mismatch": 0,
    }
    assert leftover.exists()


def test_reconcile_counts_mismatch_without_rewrite(
    client: TestClient, tmp_path: Path
) -> None:
    """REQ-007: a tampered existing file is reported as mismatch and never silently rewritten."""
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    client.post("/publish", json=ev)
    _make_promotable(db, ev["event_id"])
    sweep_orphans(db, max_retry=2)
    _drain_outbox(db, str(tmp_path / "deadletter"))

    target = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    tampered_record = orjson.loads(target.read_bytes())
    tampered_record["producer"] = "tampered-producer"
    tampered = orjson.dumps(tampered_record)  # canonical JSON, but a mismatched field
    target.write_bytes(tampered)

    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert reconciled == {
        "checked": 1,
        "rebuilt": 0,
        "failed": 0,
        "orphans": 0,
        "interrupted_tmp": 0,
        "mismatch": 1,
    }
    assert target.read_bytes() == tampered  # counted, never rewritten


def test_reconcile_audit_note_requeued_subdirectory_not_orphaned(
    client: TestClient, tmp_path: Path
) -> None:
    """A leftover requeued/ subdirectory stays outside the orphan scan.

    Only *.json files directly in deadletter_dir are orphan candidates: the scan is
    boundary-limited and never descends into subdirectories.
    """
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    requeued = tmp_path / "deadletter" / "requeued"
    requeued.mkdir(parents=True, exist_ok=True)
    archived = requeued / f"{uuid.uuid4()}_20260101T000000Z.json"
    archived.write_bytes(orjson.dumps({"event_id": archived.stem}))

    reconciled = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert reconciled["orphans"] == 0


def test_reconcile_rebuilds_requeued_source_event_artifact(
    client: TestClient, tmp_path: Path
) -> None:
    """evbc001 REQ-002 (AC-1/AC-2): a requeued source event stays a rebuild target.

    Full cycle: sweep promotion, outbox materialization, operator requeue (which
    leaves the source DLQ'd and adds a redelivered_from child), source JSON deleted,
    then reconcile rebuilds it byte-identically from SQLite with the lineage rows
    unchanged. The second pass is a no-op.
    """
    from eventbus.db_conn import open_db
    from eventbus.dlq import reconcile_missing_dlq_files, sweep_orphans

    db = open_db(str(tmp_path / "eventbus.sqlite"))
    ev = _event()
    assert client.post("/publish", json=ev).status_code == 200

    _make_promotable(db, ev["event_id"])
    assert sweep_orphans(db, max_retry=2) == 1
    _drain_outbox(db, str(tmp_path / "deadletter"))

    artifact = tmp_path / "deadletter" / f"{ev['event_id']}.json"
    canonical = artifact.read_bytes()

    requeued = client.post(
        f"/dlq/{ev['event_id']}/requeue", headers=eventbus_auth_headers("operator")
    )
    assert requeued.status_code == 200
    new_event_id = requeued.json()["new_event_id"]

    artifact.unlink()
    report = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert report["checked"] == 1
    assert report["rebuilt"] == 1
    assert report["failed"] == 0
    assert report["mismatch"] == 0
    assert report["orphans"] == 0
    assert artifact.read_bytes() == canonical  # byte-identical rebuild

    child = db.execute(
        "SELECT dlq_at, redelivered_from FROM events WHERE event_id = ?",
        (new_event_id,),
    ).fetchone()
    assert child["redelivered_from"] == ev["event_id"]
    assert child["dlq_at"] is None  # requeued descendants stay outside the selection
    parent = db.execute(
        "SELECT dlq_at FROM events WHERE event_id = ?", (ev["event_id"],)
    ).fetchone()
    assert parent["dlq_at"] is not None  # the source's DLQ state is unchanged

    second = reconcile_missing_dlq_files(db, str(tmp_path / "deadletter"))
    assert second["checked"] == 1
    assert second["rebuilt"] == 0
    assert second["mismatch"] == 0


def test_requeue_audit_record_uses_registered_route(
    client: TestClient, tmp_path: Path
) -> None:
    """T-012 (REQ-007/AC-005): a successful requeue emits one privileged record whose `route` is the registered path template `/dlq/{event_id}/requeue`, carrying the operator token fingerprint and the real request id."""

    ev = {
        "event_id": str(uuid.uuid4()),
        "topic": "t",
        "payload": {"key": "value"},
        "producer": "test-producer",
        "published_at": "2026-06-22T11:56:00Z",
    }
    resp = client.post("/publish", json=ev, headers=eventbus_auth_headers("publisher"))
    assert resp.status_code == 200
    event_id = ev["event_id"]

    # Nack the event until it lands in the DLQ: inline promotion triggers at the
    # max_retry threshold (2); each nack needs a unique idempotency key (this
    # file's canonical pattern, e.g. test_inline_dlq_promotion_on_nack). A third
    # nack is not attempted: the event is already in the DLQ (nack returns 409).
    for i in range(2):
        resp = client.post(
            f"/nack?event_id={event_id}&consumer_id=test-consumer"
            f"&idempotency_key=requeue-audit-nack-key-{i}",
            headers=eventbus_auth_headers("consumer"),
        )
        assert resp.status_code == 200

    # Requeue with operator credential
    with patch("eventbus.dlq_route.log_privileged_action") as mock_log:
        resp = client.post(
            f"/dlq/{event_id}/requeue",
            headers=eventbus_auth_headers("operator"),
        )
        assert resp.status_code == 200
        assert resp.json()["requeued"] is True
        assert mock_log.call_count == 1
        kwargs = mock_log.call_args.kwargs
        assert kwargs["route"] == "/dlq/{event_id}/requeue"
        assert kwargs["target"] == event_id
        assert kwargs["actor"] == _derive_token_fingerprint(
            eventbus_test_tokens("test-token")["operator_token"]
        )
        assert kwargs["request_id"] != ""


def test_dlq_module_does_not_expose_archive_dlq_record() -> None:
    """evbc001 REQ-006 (AC-4): the legacy archive API is removed, not shimmed.

    Module-level pin: importing eventbus.dlq must not surface archive_dlq_record, so
    a reintroduction or a compat re-export fails here.
    """
    from eventbus import dlq

    assert not hasattr(dlq, "archive_dlq_record")
    assert "archive_dlq_record" not in dir(dlq)
