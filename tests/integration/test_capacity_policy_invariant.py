"""tests/integration/test_capacity_policy_invariant.py

INV-23 (REQ-010, AC-3): no capacity-critical store is reported as normally available.

One case per store and its owning reporting path, each built through the store's own public entry
point against a real SQLite file in tmp_path. Every level a path reads comes from a measurement the
collector makes on that file, so a case cannot assert a level it assigned itself. Thresholds are
supplied explicitly, so the unconfirmed defaults (UNK-01) are not encoded here.

The paths the plan assigns:
  session    - the Agent readiness predicate. The Agent process now constructs its own tracker
               (`agent.capacity_monitor`, capthr001), and the entry-point case below drives that
               monitor-plus-gate chain; the producer-mapping cases keep the vocabulary half.
  workflow   - the same predicate: the Agent process has one reporting path for both its stores, so
               these two cases are per store key on one path, not two paths.
  mdq        - the health body the mdq process composes.
  mcp_dedup  - the report-only status the metrics read publishes.
  rag        - no reporting path. The RAG health body is composed from dependencies plus the probe in
               scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py, which no plan row modifies,
               so the case asserts the path the plan does assign to this store: its ingestion entry.

The `TestAgentMonitorEntryPoint` class adds the wired entry-point half (REQ-012): the monitor and
one gate against a real temp store, so both halves of AC-2 are visible in one file.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Iterable
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from agent.capacity_monitor import CapacityMonitor
from agent.http_lifecycle_health_checker import HealthChecker
from agent.session_persister import SESSION_STORE_KEY, SessionPersister
from agent.workflow.task_ops import WORKFLOW_STORE_KEY
from db.capacity import CapacityCollector
from db.config import (
    CAPACITY_STORE_PATH_KEYS,
    CapacityThresholds,
    DbConfig,
    build_capacity_thresholds,
)
from mcp_servers.health_response import capability_state_for_level, make_health_response
from mcp_servers.mdq.health_check import MDQ_CAPABILITY, MDQ_STORE_KEY, check_health
from mcp_servers.mdq.startup_config import StartupConfig
from rag.ingestion import ingester as ingester_module
from rag.ingestion.ingester import RAG_STORE_KEY, RagIngester
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.mcp_dedup import DedupStoreConfig, open_dedup_store
from shared.mcp_dedup_metrics import STATUS_FAIL, collect_dedup_metrics
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    HEALTH_REASON_CAPACITY_CRITICAL,
    parse_health_body,
)
from shared.mdq_schema import MDQ_CREATE_STATEMENTS

pytestmark = [pytest.mark.contract, pytest.mark.integration]

WARNING_MB = 1
CRITICAL_MB = 2
# Rows of this size put a real file above the explicit critical threshold.
_ROWS = 3000
_ROW_CHARS = 1024
DEDUP_STORE_KEY = "mcp_dedup"
# The mdq store is grown through its own table, so the schema fingerprint the probe validates stays canonical.
MDQ_INSERT_SQL = (
    "INSERT INTO documents (doc_id, source_path, mtime_ns, size_bytes,"
    " path_mtime_fingerprint, source_content_hash, indexed_at)"
    " VALUES (?, ?, ?, ?, ?, ?, ?)"
)


def _thresholds() -> CapacityThresholds:
    """The explicit pair the measurement classifies against, not a shipped default (UNK-01)."""
    return build_capacity_thresholds(
        {"db_size_warning_mb": WARNING_MB, "db_size_critical_mb": CRITICAL_MB}
    )


def _store_file(
    tmp_path: Path,
    name: str,
    statements: tuple[str, ...] = (),
    insert: tuple[str, Iterable[tuple[object, ...]]] | None = None,
) -> Path:
    """A real store file whose size crosses the explicit critical threshold.

    The default probe table is used for the stores the reporting paths do not read a schema for. The
    mdq case supplies the canonical statements and an insert into its own `documents` table, because
    the schema fingerprint is checked on open and an extra table would change it.
    """
    path = tmp_path / name
    conn = sqlite3.connect(path)
    try:
        for statement in statements or ("CREATE TABLE probe (payload TEXT)",):
            conn.execute(statement)
        if insert is None:
            conn.executemany(
                "INSERT INTO probe (payload) VALUES (?)",
                ((("x" * _ROW_CHARS),) for _ in range(_ROWS)),
            )
        else:
            conn.executemany(insert[0], insert[1])
        conn.commit()
    finally:
        conn.close()
    return path


def _collector(tmp_path: Path) -> CapacityCollector:
    """The measurement point the level for every store in this file comes from."""
    db_cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
    )
    return CapacityCollector(db_cfg, _thresholds())


def _critical_level(
    collector: CapacityCollector, store: str, db_path: Path
) -> CapacityLevel:
    """Measure the real file, record the sample, and return the level the tracker reports.

    Only a store the measurement assigns a level to is in the invariant, so the premise is asserted
    here: the level comes from the file size, not from an assigned value or a failed integrity check.
    """
    measurement = collector.measure_store(store, db_path)
    assert measurement.integrity_ok, (
        f"{store}: level must come from size, not a failed check"
    )
    level = collector.tracker.record(
        store, measurement.worst_level(_thresholds()), measurement.integrity_ok
    )
    assert level is CapacityLevel.CRITICAL, (
        f"{store}: file must cross the explicit threshold"
    )
    return level


def _readiness_from_the_producer_report(
    store: str, level: CapacityLevel | None
) -> bool:
    """The producer writes the body from the level; the consumer reads it back through the contract."""
    entry = capability_state_for_level(level)
    response = make_health_response(
        {},
        {"service": "agent"},
        capabilities={store: entry},
        degraded_reasons=[entry.reason_code] if entry.reason_code is not None else [],
    )
    report = parse_health_body(json.loads(bytes(response.body)))
    return HealthChecker.is_ready(report, store)


class _RecordingHandler(logging.Handler):
    """Capture the ingester's own records, because the stage logger does not propagate."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


class TestInvariantPerOwningPath:
    """REQ-010, AC-3: one case per store and its owning reporting path."""

    def test_the_session_path_does_not_report_the_store_as_available(
        self, tmp_path: Path
    ) -> None:
        path = _store_file(tmp_path, "session.sqlite")
        collector = _collector(tmp_path)
        level = _critical_level(collector, SESSION_STORE_KEY, path)
        assert _readiness_from_the_producer_report(SESSION_STORE_KEY, level) is False

    def test_the_workflow_path_does_not_report_the_store_as_available(
        self, tmp_path: Path
    ) -> None:
        path = _store_file(tmp_path, "workflow.sqlite")
        collector = _collector(tmp_path)
        level = _critical_level(collector, WORKFLOW_STORE_KEY, path)
        assert _readiness_from_the_producer_report(WORKFLOW_STORE_KEY, level) is False

    def test_the_mdq_health_body_reports_its_store_as_degraded(
        self, tmp_path: Path
    ) -> None:
        path = _store_file(
            tmp_path,
            "mdq.sqlite",
            MDQ_CREATE_STATEMENTS,
            (
                MDQ_INSERT_SQL,
                (
                    (f"d{i}", "p", 0, 1, "x" * _ROW_CHARS, "h", 0.0)
                    for i in range(_ROWS)
                ),
            ),
        )
        collector = _collector(tmp_path)
        level = _critical_level(collector, MDQ_STORE_KEY, path)
        startup = StartupConfig(
            values=MappingProxyType({"allowed_dirs": [str(tmp_path)]}),
            db_path=str(path),
            auth_token="test-token",
        )
        health = check_health(startup, capacity=collector.tracker)
        report = parse_health_body(json.loads(bytes(health.body)))
        entry = report.capabilities[MDQ_CAPABILITY]
        # The entry in the body is the mapping outcome for the level the measurement produced, so the
        # case reads the same definition the producer uses rather than a copy of it.
        assert entry == capability_state_for_level(level)
        assert entry.state == CAPABILITY_STATE_DEGRADED
        assert entry.reason_code == HEALTH_REASON_CAPACITY_CRITICAL
        assert report.degraded_reasons == (HEALTH_REASON_CAPACITY_CRITICAL,)
        # `status` and `ready` are decided by the dependencies and the posture, so the invariant holds
        # at the capability axis; the consumer that reads this body for the server is not ready.
        assert HealthChecker.is_ready(report, MDQ_CAPABILITY) is False

    def test_the_dedup_report_only_status_reports_the_store_as_failed(
        self, tmp_path: Path
    ) -> None:
        config = DedupStoreConfig(
            db_path=str(tmp_path / "mcp_dedup.sqlite"), max_dedup_rows=2
        )
        store = open_dedup_store(config)
        try:
            for index in range(3):
                store.try_acquire_execution(
                    f"k{index}", "probe", "hash", {"a": "b"}, "owner", now_epoch=1.0
                )
            payload = collect_dedup_metrics(store, config)
            block = payload["rows"]
            assert isinstance(block, dict)
            assert block["status"] == STATUS_FAIL
            # Report-only (D-6): the status is a report, so the store still answers a normal read.
            assert store.get_execution("k0") is not None
        finally:
            store.close()

    def test_the_rag_path_reports_a_refusal_rather_than_a_normal_run(
        self, tmp_path: Path
    ) -> None:
        path = _store_file(tmp_path, "rag.sqlite")
        collector = _collector(tmp_path)
        level = _critical_level(collector, RAG_STORE_KEY, path)
        ingester = RagIngester(
            {
                "rag_src_dir": str(tmp_path),
                "embed_url": "http://127.0.0.1:9",
                "embed_retry": 1,
            }
        )
        handler = _RecordingHandler()
        ingester_module.logger.addHandler(handler)
        try:
            summary = ingester.ingest_all(capacity=collector.tracker)
            messages = [record.getMessage() for record in handler.records]
            assert any("refused" in message for message in messages)
            assert any(str(level) in message for message in messages)
            # The path reports the refusal through the run summary: zero counters and no
            # verification, so a caller cannot count a normal run for a critical store.
            assert summary.groups_processed == 0
            assert summary.routing_failures == 0
            assert (
                summary.verification_state
                is ingester_module.VerificationState.UNAVAILABLE
            )
            assert (tmp_path / "registered").exists() is False
        finally:
            ingester_module.logger.removeHandler(handler)
            ingester.close()

    def test_an_unconfigured_store_assigns_no_level_so_no_path_reports_one(
        self, tmp_path: Path
    ) -> None:
        path = _store_file(tmp_path, "session.sqlite")
        unconfigured = build_capacity_thresholds({})
        collector = CapacityCollector(
            DbConfig(
                rag_db_path=str(tmp_path / "rag.sqlite"),
                session_db_path=str(path),
                workflow_db_path=str(tmp_path / "workflow.sqlite"),
            ),
            unconfigured,
        )
        measurement = collector.measure_store(SESSION_STORE_KEY, path)
        level = measurement.worst_level(unconfigured)
        assert level is None
        tracker = RevalidationTracker()
        assert (
            tracker.record(SESSION_STORE_KEY, level, measurement.integrity_ok) is None
        )
        assert _readiness_from_the_producer_report(SESSION_STORE_KEY, level) is True

    def test_every_store_in_the_invariant_has_a_path_key(self) -> None:
        """The store keys the cases read are the keys CAPACITY_STORE_PATH_KEYS defines."""
        for key in (
            SESSION_STORE_KEY,
            WORKFLOW_STORE_KEY,
            RAG_STORE_KEY,
            MDQ_STORE_KEY,
            DEDUP_STORE_KEY,
        ):
            assert key in CAPACITY_STORE_PATH_KEYS


class TestAgentMonitorEntryPoint:
    """REQ-012: the wired Agent entry point against a real temp store.

    The production shape of the invariant: `CapacityMonitor` measures the owned stores at
    startup and `SessionPersister`, the gated session write, consults the recorded level.
    The refusal pair is this file's explicit crossing pair; the admission pair is the
    shipped interim pair (row 26 Assumptions). The context follows the shape pinned in
    `tests/agent/test_capacity_monitor.py`.
    """

    def _monitor(
        self, tmp_path: Path, thresholds: CapacityThresholds
    ) -> CapacityMonitor:
        """The startup shape of the Agent process: both owned stores exist, one refresh."""
        _store_file(tmp_path, "session.sqlite")
        _store_file(tmp_path, "workflow.sqlite")
        monitor = CapacityMonitor(
            DbConfig(
                rag_db_path=str(tmp_path / "rag.sqlite"),
                session_db_path=str(tmp_path / "session.sqlite"),
                workflow_db_path=str(tmp_path / "workflow.sqlite"),
            ),
            lambda: thresholds,
        )
        monitor.refresh()
        return monitor

    def _ctx(self) -> SimpleNamespace:
        """A context whose memory service records calls, for the gated persist path."""
        services = MagicMock()
        services.memory.on_session_stop = AsyncMock()
        session = MagicMock()
        session.session_id = 7
        session.generation = 3
        session.memory_finalized_marker.return_value = 0
        # First finalize: the suffix fetch must be a concrete 2-tuple.
        session.fetch_messages_after.return_value = ([], 0)
        return SimpleNamespace(
            session=session,
            conv=SimpleNamespace(
                history=[{"role": "user", "content": "grow the store"}]
            ),
            turn=SimpleNamespace(current_turn_id="turn-1"),
            stats=SimpleNamespace(
                stat_turns=1,
                stat_tool_calls=0,
                stat_tool_errors=0,
                stat_partial_completions=0,
                stat_input_tokens=0,
                stat_output_tokens=0,
            ),
            services=services,
        )

    async def test_a_critical_store_refuses_the_session_write(
        self, tmp_path: Path
    ) -> None:
        monitor = self._monitor(tmp_path, _thresholds())
        assert monitor.level(SESSION_STORE_KEY) is CapacityLevel.CRITICAL
        ctx = self._ctx()
        view = MagicMock()
        persister = SessionPersister(
            cast(Any, ctx), MagicMock(), view, capacity=monitor.tracker
        )

        await persister.persist_session_memories()

        warning = view.write_warning.call_args[0][0]
        assert "not persisted" in warning and "capacity" in warning
        ctx.services.memory.on_session_stop.assert_not_awaited()

    async def test_an_ok_store_admits_the_session_write(self, tmp_path: Path) -> None:
        monitor = self._monitor(
            tmp_path,
            build_capacity_thresholds(
                {"db_size_warning_mb": 200, "db_size_critical_mb": 500}
            ),
        )
        assert monitor.level(SESSION_STORE_KEY) is CapacityLevel.OK
        ctx = self._ctx()
        view = MagicMock()
        persister = SessionPersister(
            cast(Any, ctx), MagicMock(), view, capacity=monitor.tracker
        )

        await persister.persist_session_memories()

        view.write_warning.assert_not_called()
        ctx.services.memory.on_session_stop.assert_awaited_once()
