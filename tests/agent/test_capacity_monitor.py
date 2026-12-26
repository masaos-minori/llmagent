"""Regression tests for agent.capacity_monitor and the Agent gate wiring (REQ-012, AC-2).

Unit cases: the owned-store filter, the freshness gate, and the startup report lines.
Wiring cases: one chain per gate (session persist, memory save, workflow create-task), each
building real temp stores through the DbConfig fields and a monitor whose thresholds are
tiny synthetic pairs (refusal) or large pairs (admission), so the recorded level comes from
real classification and the assertion exercises the production gate code, not a stand-in.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent import capacity_monitor as capacity_monitor_module
from agent.capacity_monitor import _FRESHNESS_WINDOW_SECONDS, CapacityMonitor
from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingErrorKind,
    EmbeddingResult,
)
from agent.memory.enums import EventType
from agent.memory.exceptions import MemoryStorageError
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.models import EpisodicEvent
from agent.memory.retriever import HybridRetriever
from agent.session_persister import SessionPersister
from agent.workflow.state_store import StateStore
from db.config import CapacityThresholds, DbConfig
from db.create_schema import create_session_schema, create_workflow_schema
from shared.capacity_metrics import CapacityLevel

from tests.agent._config_test_defaults import SHIPPED_DB_PATH_KEYS

pytestmark = pytest.mark.contract

# Synthetic pairs, not shipped magnitudes (Procedure Assumptions): the db_size pair
# classifies every measured temp store, so a tiny pair forces `critical` and a huge
# pair admits `ok`. All other pairs stay unconfigured and contribute no level.
_CRITICAL_PAIRS = CapacityThresholds(db_size_warning_mb=0, db_size_critical_mb=0)
_OK_PAIRS = CapacityThresholds(db_size_warning_mb=10_000, db_size_critical_mb=10_001)


def _store_cfg(tmp_path: Path) -> DbConfig:
    """Return a typed config whose three store paths are created temp stores."""
    cfg = DbConfig(
        rag_db_path=str(tmp_path / "rag.sqlite"),
        session_db_path=str(tmp_path / "session.sqlite"),
        workflow_db_path=str(tmp_path / "workflow.sqlite"),
        sqlite_vec_so=SHIPPED_DB_PATH_KEYS["sqlite_vec_so"],
    )
    create_session_schema(db_config=cfg)
    create_workflow_schema(db_config=cfg)
    return cfg


class TestMonitorSampling:
    """REQ-006: the owned-store filter and the freshness gate."""

    def test_only_owned_stores_are_measured(self, tmp_path: Path) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _OK_PAIRS)
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.OK
        assert monitor.level("workflow") is CapacityLevel.OK
        # `rag` carries a real path in the DbConfig but the Agent never measures it.
        assert monitor.level("rag") is None
        assert monitor.tracker.stores() == ("session", "workflow")

    def test_refresh_samples_once_per_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        clock = {"now": 1000.0}
        monkeypatch.setattr(
            capacity_monitor_module,
            "time",
            SimpleNamespace(monotonic=lambda: clock["now"]),
        )
        monitor = CapacityMonitor(_store_cfg(tmp_path), lambda: _OK_PAIRS)
        with patch.object(
            monitor._collector,
            "measure_store",
            wraps=monitor._collector.measure_store,
        ) as measure:
            monitor.refresh()
            assert measure.call_count == 2  # one sample per owned store
            monitor.refresh()
            assert measure.call_count == 2  # inside the window: no re-measure
            clock["now"] += _FRESHNESS_WINDOW_SECONDS + 1.0
            monitor.refresh()
            assert measure.call_count == 4  # past the window: sampled again

    def test_changed_thresholds_apply_on_next_refresh(self, tmp_path: Path) -> None:
        """A /reload replaces the thresholds object; the monitor must follow it."""
        current = {"value": _OK_PAIRS}
        monitor = CapacityMonitor(_store_cfg(tmp_path), lambda: current["value"])
        monitor.refresh()
        current["value"] = _CRITICAL_PAIRS
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.CRITICAL

    def test_report_lines_name_owned_stores(self, tmp_path: Path) -> None:
        monitor = CapacityMonitor(_store_cfg(tmp_path), lambda: _OK_PAIRS)
        # Before any sampling the level is stated as `unrecorded`: a silent
        # absence would look like activation (row 17's design decision).
        assert monitor.report_lines() == [
            "capacity session: unrecorded",
            "capacity workflow: unrecorded",
        ]
        monitor.refresh()
        assert monitor.report_lines() == [
            "capacity session: ok",
            "capacity workflow: ok",
        ]


def _persist_ctx() -> Any:
    """A context whose memory service records calls, for the persister chains."""
    services = MagicMock()
    services.memory.on_session_stop = AsyncMock()
    session = MagicMock()
    session.session_id = 7
    session.generation = 3
    session.memory_finalized_marker.return_value = 0
    # First finalize: the full persisted row set is the suffix.
    session.fetch_messages_after.return_value = (
        [{"message_id": 1, "role": "user", "content": "fix the build"}],
        1,
    )
    return SimpleNamespace(
        session=session,
        conv=SimpleNamespace(history=[{"role": "user", "content": "fix the build"}]),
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


class TestSessionGateChain:
    """Row 11's shape: SessionPersister built with the monitor's tracker (AC-2)."""

    @pytest.mark.asyncio
    async def test_persist_memories_refused_at_critical(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _CRITICAL_PAIRS)
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.CRITICAL  # real classification
        ctx = _persist_ctx()
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view, capacity=monitor.tracker)

        await persister.persist_session_memories()

        view.write_warning.assert_called_once()
        warning = view.write_warning.call_args[0][0]
        assert "not persisted" in warning
        assert "capacity" in warning
        ctx.services.memory.on_session_stop.assert_not_awaited()
        assert "Session store reports" in caplog.text

    @pytest.mark.asyncio
    async def test_persist_memories_admitted_at_ok(self, tmp_path: Path) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _OK_PAIRS)
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.OK
        ctx = _persist_ctx()
        view = MagicMock()
        persister = SessionPersister(ctx, MagicMock(), view, capacity=monitor.tracker)

        await persister.persist_session_memories()

        view.write_warning.assert_not_called()
        ctx.services.memory.on_session_stop.assert_awaited_once()
        ctx.session.record_memory_finalized_marker.assert_called_once_with(7, 1)


def _event() -> EpisodicEvent:
    return EpisodicEvent(
        event_id="capthr001-wiring-event",
        event_type=EventType.FAILURE,
        content="the worker failed with a traceback and the retry timed out",
        session_id=1,
    )


def _fake_helper() -> tuple[MagicMock, MagicMock]:
    """Patch write_ops.SQLiteHelper so an admitted write is observable on the connection."""
    helper = MagicMock()
    connection = MagicMock()
    helper.open.return_value.__enter__.return_value = connection
    helper.open.return_value.begin_immediate.return_value.__enter__.return_value = None
    # The canonical write measures its postcondition on the connection.
    connection.fetchall.return_value = [(1,)]
    return helper, connection


class TestMemoryGateChain:
    """Rows 13-14's shape: MemoryIngestionService built with the monitor's tracker."""

    @pytest.mark.asyncio
    async def test_save_event_refused_at_critical(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _CRITICAL_PAIRS)
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.CRITICAL
        svc = MemoryIngestionService(
            store=MagicMock(embed_dim=None),
            retriever=MagicMock(spec=HybridRetriever),
            embed_client=MagicMock(spec=EmbeddingClient),
            db_config=cfg,
            capacity=monitor.tracker,
        )
        helper, connection = _fake_helper()
        embed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.DISABLED
        )

        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            with pytest.raises(MemoryStorageError, match="critical"):
                await svc._persist_event_with_embedding(_event(), embed_result)

        connection.execute.assert_not_called()
        helper.open.assert_not_called()
        assert "refused" in caplog.text

    @pytest.mark.asyncio
    async def test_save_event_admitted_at_ok(self, tmp_path: Path) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _OK_PAIRS)
        monitor.refresh()
        assert monitor.level("session") is CapacityLevel.OK
        svc = MemoryIngestionService(
            store=MagicMock(embed_dim=None),
            retriever=MagicMock(spec=HybridRetriever),
            embed_client=MagicMock(spec=EmbeddingClient),
            db_config=cfg,
            capacity=monitor.tracker,
        )
        helper, connection = _fake_helper()
        embed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.DISABLED
        )

        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            await svc._persist_event_with_embedding(_event(), embed_result)

        connection.execute.assert_called()


class TestWorkflowGateChain:
    """Rows 15-16's shape: StateStore built with the monitor's tracker."""

    def test_create_task_refused_at_critical(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _CRITICAL_PAIRS)
        monitor.refresh()
        assert monitor.level("workflow") is CapacityLevel.CRITICAL
        store = StateStore(db_config=cfg, capacity=monitor.tracker)
        try:
            with pytest.raises(RuntimeError, match="critical"):
                store.create_task("s-capthr", 1, "1.0.0", "wf-capthr")
            assert "refused" in caplog.text
        finally:
            store.close()

    def test_create_task_admitted_at_ok(self, tmp_path: Path) -> None:
        cfg = _store_cfg(tmp_path)
        monitor = CapacityMonitor(cfg, lambda: _OK_PAIRS)
        monitor.refresh()
        assert monitor.level("workflow") is CapacityLevel.OK
        store = StateStore(db_config=cfg, capacity=monitor.tracker)
        try:
            task = store.create_task("s-capthr-ok", 1, "1.0.0", "wf-capthr-ok")
            assert task.status == "pending"
        finally:
            store.close()
