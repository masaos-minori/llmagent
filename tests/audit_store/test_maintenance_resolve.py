"""
tests/audit_store/test_maintenance_resolve.py
Unit tests for audit_store/maintenance_resolve.py (implementation procedure 03).

Covers: one linked record for an existing operation, the refusal with no append for an
unknown operation, the hash chain after a resolution, the purge protection after a
resolution, the read grant for the existence check, and the unchanged seeded record
(REQ-003, REQ-005; AC-2, AC-3, AC-4).

The module hands the event to the caller's append callable, as `retention.py` does, so the
rows are written through the runtime append path and the run executes on the granted
maintenance connection.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from audit_store import integrity, retention
from audit_store import maintenance_protocol as protocol
from audit_store import maintenance_resolve as mod
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.maintenance_store import MaintenanceStore
from audit_store.writer_config import WriterConfig

DB = "audit.sqlite"
NOW = time.time()
STREAM = "s1"
SEED_OPERATION = "0198f3a6-0000-7000-8000-000000000000"
PLACEHOLDER_HASH = "0" * 64
EMITTED: list[AuditEvent] = []


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events between tests so each run reports only its own record."""
    EMITTED.clear()


def _config(**overrides: object) -> WriterConfig:
    """The default configuration with the given fields replaced."""
    defaults = WriterConfig()
    values: dict[str, Any] = {
        field_name: getattr(defaults, field_name) for field_name in defaults.__dict__
    }
    values.update(overrides)
    return WriterConfig(**values)


def _request(**arguments: str) -> protocol.MaintenanceRequest:
    """One request for the resolve kind.

    Built as the dataclass directly: the `resolve` kind itself lands with row 5, so the
    parser would refuse it before that row exists.
    """
    return protocol.MaintenanceRequest(
        kind="resolve", arguments={name: value for name, value in arguments.items()}
    )


def _seed_event(occurred_at: float = NOW) -> AuditEvent:
    """One intent record for the seeded operation, with no completion."""
    return AuditEvent(
        event_id="00000001",
        event_type="mcp_tool_exec",
        occurred_at=occurred_at,
        service="mcp_server",
        stream_id=STREAM,
        event_seq=1,
        source="agent",
        actor_type="user",
        actor_id_hash="a" * 64,
        operation_id=SEED_OPERATION,
        outcome="allowed",
    )


def _record(event: AuditEvent) -> str:
    """Stand in for the runtime append path: record the event, return its hash."""
    EMITTED.append(event)
    return PLACEHOLDER_HASH


def _stamp(runtime: store_mod.AuditStore) -> Callable[[AuditEvent], str]:
    """The caller's append callable: record the event, then stamp it through the store."""

    def append(event: AuditEvent) -> str:
        EMITTED.append(event)
        return runtime.append(event)

    return append


@pytest.fixture
def granted(tmp_path: Path) -> Iterator[tuple[store_mod.AuditStore, MaintenanceStore]]:
    """The runtime store for writing rows and the granted maintenance connection for reading."""
    path = str(tmp_path / DB)
    runtime = store_mod.AuditStore(path)
    maintenance = MaintenanceStore(path)
    try:
        yield runtime, maintenance
    finally:
        maintenance.close()
        runtime.close()


class TestResolve:
    def test_resolution_appends_one_linked_record(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-2: one record with the link key as a dict key, completion fields left empty."""
        runtime, maintenance = granted
        runtime.append(_seed_event())
        result = mod.run_resolve(
            maintenance.connection,
            append=_stamp(runtime),
            request=_request(operation_id=SEED_OPERATION),
            run_id="run-1",
        )
        assert result.resolved == 1
        assert len(EMITTED) == 1
        record = EMITTED[0]
        assert record.event_type == "maintenance_op"
        assert record.outcome == "ok"
        assert record.details_json["op"] == mod.OP_RESOLVE
        assert record.details_json["resolved_operation"] == SEED_OPERATION
        assert record.operation_id == ""
        assert record.idempotency_key_hash == ""

    def test_unknown_operation_is_refused_and_appends_nothing(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-4: a refused request appends nothing; the run never started."""
        _, maintenance = granted
        with pytest.raises(protocol.ProtocolError):
            mod.run_resolve(
                maintenance.connection,
                append=_record,  # must never be called
                request=_request(operation_id="no-such-operation"),
                run_id="run-2",
            )
        assert EMITTED == []

    def test_chain_verifies_after_a_resolution(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-3: the resolution record's chain position is the store's and verifies."""
        runtime, maintenance = granted
        runtime.append(_seed_event())
        mod.run_resolve(
            maintenance.connection,
            append=_stamp(runtime),
            request=_request(operation_id=SEED_OPERATION),
            run_id="run-3",
        )
        # Every stream verifies: the record takes the store's chain position in the default
        # maintenance stream, as the query run record does.
        assert integrity.verify_all(maintenance.connection) == []

    def test_purge_after_a_resolution_still_protects_the_intent_record(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-3 (REQ-005): the resolution is not a completion, so the intent row stays."""
        runtime, maintenance = granted
        old = NOW - 400 * 86400
        runtime.append(_seed_event(occurred_at=old))
        mod.run_resolve(
            maintenance.connection,
            append=_stamp(runtime),
            request=_request(operation_id=SEED_OPERATION),
            run_id="run-4",
        )
        results = retention.run_purge(
            maintenance.connection,
            append=_record,  # the purge's own event; no store append inside its transaction
            retention_days=_config().retention_days,
            batch_rows=_config().batch_rows,
            run_id="run-5",
            now=NOW,
            stream_id=STREAM,
        )
        # The walk stops at the protected intent row: the resolution is not a completion.
        assert sum(result.blocked for result in results) == 1
        assert sum(result.deleted for result in results) == 0
        retained = maintenance.connection.execute(
            "SELECT event_seq FROM audit_events WHERE stream_id = ? ORDER BY event_seq",
            (STREAM,),
        ).fetchall()
        # The walk stopped at the protected intent row; nothing was deleted anywhere.
        assert [int(row[0]) for row in retained] == [1]

    def test_the_read_grant_covers_the_existence_check(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """Plan Assumptions: the grant for `audit_events` is pinned, not assumed."""
        runtime, maintenance = granted
        runtime.append(_seed_event())
        assert mod.find_operation(maintenance.connection, SEED_OPERATION)

    def test_the_original_records_are_unchanged(
        self, granted: tuple[store_mod.AuditStore, MaintenanceStore]
    ) -> None:
        """AC-2: the seeded row keeps its chain fields after a resolution."""
        runtime, maintenance = granted
        runtime.append(_seed_event())
        before = maintenance.connection.execute(
            "SELECT record_hash, previous_hash FROM audit_events WHERE event_seq = 1"
        ).fetchone()
        mod.run_resolve(
            maintenance.connection,
            append=_stamp(runtime),
            request=_request(operation_id=SEED_OPERATION),
            run_id="run-6",
        )
        after = maintenance.connection.execute(
            "SELECT record_hash, previous_hash FROM audit_events WHERE event_seq = 1"
        ).fetchone()
        assert before == after
