"""tests/integration/test_audit_emission_migration.py

Cross-layer run for the audit-emission migration (Plan `auditsql003`, row 55): one pass in which an
Agent consumer and an MCP consumer append through the client into the store, and the two stored
rows agree on shape, vocabulary, and identity.

The Writer process is still open (SHARED-009), so the store side is reached through the client seam
by a stand-in Writer that satisfies the `AuditWriter` protocol and delegates to a real store on a
temp path. The `integration` marker keeps this run out of the default suite.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sqlite3
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest
from agent.tool_audit import append_event as agent_append_event
from agent.tool_audit import build_event as agent_build_event
from audit_store import events as contract
from audit_store.client import ACTOR_TYPE, AuditClient
from audit_store.store import AuditStore, recompute_from_stored_row
from mcp_servers.audit import AuditEmission

from tests.conftest import AuditClientFixture, attach_audit

# One logical call seen from two processes. The Agent row names what its approval gate decided;
# the MCP row names what its call boundary executed. The join keys are contract fields, so the two
# rows describe the same call.
SESSION_ID = "sess-cross-layer"
REQUEST_ID = "req-cross-layer"
IDEMPOTENCY_KEY = "key-cross-layer"
TOOL_NAME = "write_file"
TARGET_HASH = "sha256:6f2c1a0b9d3e4578"
CALLER_IDENTITY = "cross-layer-caller"
FIELDS = tuple(field.name for field in dataclasses.fields(contract.AuditEvent))


class _StoreWriter:
    """Stand-in Writer on the client seam (SHARED-009), backed by a real store.

    Only the protocol members the client reads are implemented here: availability, the peer
    identity the client hashes into `actor_id_hash`, and the append. Nothing in this class builds a
    record shape, so the store stays the destination and the recorded events are what the client
    stamped.
    """

    def __init__(self, store: AuditStore) -> None:
        self._store = store
        self.recorded: list[contract.AuditEvent] = []

    def append(self, event: contract.AuditEvent) -> str:
        record_hash = self._store.append(event)
        self.recorded.append(event)
        return record_hash

    def is_available(self) -> bool:
        return True

    def caller_identity(self) -> str:
        return CALLER_IDENTITY


def _stored_rows(store: AuditStore) -> dict[str, dict[str, object]]:
    """Read the committed rows through an independent connection, keyed by `event_id`."""
    conn = sqlite3.connect(store._db_path)
    try:
        rows = {}
        for row in conn.execute("SELECT * FROM audit_events ORDER BY event_seq"):
            record = dict(zip(FIELDS, row, strict=True))
            rows[str(record["event_id"])] = record
        return rows
    finally:
        conn.close()


@pytest.fixture
def store(tmp_path: Any) -> Iterator[AuditStore]:
    store = AuditStore(str(tmp_path / "audit.sqlite"))
    try:
        yield store
    finally:
        store.close()


@pytest.mark.integration
class TestCrossLayerEmission:
    """Consumer, client, and store in one run (Plan row 55)."""

    def test_one_run_records_both_consumers_and_the_store_agrees(
        self, store: AuditStore, tmp_path: Any
    ) -> None:
        writer = _StoreWriter(store)
        agent_client = AuditClient(
            writer, service="agent", service_instance_id="agent-instance"
        )
        mcp_client = AuditClient(
            writer, service="file_write", service_instance_id="mcp-instance"
        )

        # Agent consumer: the writer supplies the event-specific fields and appends through the
        # client resolved from the service slot (Plan row 8).
        ctx = SimpleNamespace()
        agent_fixture = AuditClientFixture(agent_client, writer.recorded, writer)
        attach_audit(ctx, agent_fixture)
        agent_event = agent_build_event(
            ctx,
            "tool_approval",
            outcome="allowed",
            details={"decision": "approved", "risk": "high"},
            tool_name=TOOL_NAME,
            request_id=REQUEST_ID,
            idempotency_key=IDEMPOTENCY_KEY,
            context={"session_id": SESSION_ID},
        )
        agent_append_event(ctx, agent_event)

        # MCP consumer: the same call identity arrives from the request values the boundary reads,
        # and the per-call guard appends once.
        guard = AuditEmission(
            mcp_client,
            session_id=SESSION_ID,
            request_id=REQUEST_ID,
            action=TOOL_NAME,
            target_type="file",
            idempotency_key=IDEMPOTENCY_KEY,
        )
        guard.emit(
            target=TARGET_HASH,
            outcome="ok",
            details={"phase": "completion"},
        )
        # Exactly-once: the guard refuses a second record for the same call, and the store keeps
        # one row per consumer.
        assert guard.emit(target=TARGET_HASH, outcome="ok") is False
        assert len(writer.recorded) == 2

        rows = _stored_rows(store)
        assert len(rows) == 2
        agent_row = rows[agent_event.event_id]
        mcp_row = rows[writer.recorded[1].event_id]

        # Shape: the stored row is the event the consumer supplied, recomputable from the row, and
        # every contract field is present on both. Each consumer is its own stream, so each row is
        # the first entry of its stream head.
        assert len(FIELDS) == 29
        for row in (agent_row, mcp_row):
            assert recompute_from_stored_row(row, "") == row["record_hash"]
            assert row["event_seq"] == 1

        # Vocabulary: both consumers read the same closed sets, so one row is comparable with
        # the other.
        for row in (agent_row, mcp_row):
            assert row["event_type"] in contract.EVENT_TYPES
            assert row["outcome"] in contract.OUTCOMES
            assert row["error_code"] in contract.ERROR_CODES or row["error_code"] == ""
            assert (
                row["write_outcome"] in contract.WRITE_OUTCOME_VALUES
                or row["write_outcome"] == ""
            )
            assert set(json.loads(str(row["details_json"]))) <= set(
                contract.DETAILS_ALLOW_LIST[str(row["event_type"])]
            )

        # Identity: the consumer supplied an empty value and the client stamped it, including the
        # peer identity, which is the Writer's and never a value the caller declared (INV-03).
        for row in (agent_row, mcp_row):
            assert row["actor_type"] == ACTOR_TYPE
            assert row["actor_id_hash"]
            assert row["service_instance_id"] == row["stream_id"]
        assert agent_row["service"] == "agent"
        assert mcp_row["service"] == "file_write"
        assert agent_row["actor_id_hash"] == mcp_row["actor_id_hash"]

        # Correlation: the join keys match across the two record kinds.
        for field in ("session_id", "request_id", "idempotency_key_hash", "tool_name"):
            assert agent_row[field] == mcp_row[field]
        expected_key_hash = hashlib.sha256(IDEMPOTENCY_KEY.encode("utf-8")).hexdigest()
        assert agent_row["idempotency_key_hash"] == expected_key_hash
        assert agent_row["task_id"] == ctx.workflow.current_task_id

        # One destination: no audit log file is written next to the store (INV-06); only the store
        # files and the identity marker are there.
        names = sorted(p.name for p in tmp_path.iterdir())
        assert [name for name in names if name.endswith(".log")] == []
        assert "audit.sqlite" in names
