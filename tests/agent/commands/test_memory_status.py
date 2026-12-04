"""tests/test_memory_status.py
Tests for /memory status command and supporting infrastructure:
  - EmbeddingClient.get_status()
  - HybridRetriever.last_retrieval_mode and embed_client
  - _MemoryMixin._memory_status()
"""

from __future__ import annotations

import dataclasses
import time
from unittest.mock import MagicMock

import pytest
from agent.commands.memory_status import (
    MemoryStatus,
    build_memory_status,
    build_status_table,
)
from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingClientConfig,
    EmbeddingClientStatus,
)
from agent.memory.models import ConsistencyReport
from agent.memory.retriever import HybridRetriever

from tests.agent._config_test_defaults import MIN_DB_CONFIG

# ── EmbeddingClient.get_status() ─────────────────────────────────────────────


@pytest.fixture()
def config() -> EmbeddingClientConfig:
    return EmbeddingClientConfig(
        embed_url="http://localhost:8080/embed",
        circuit_open_after=3,
        circuit_reset_sec=60.0,
    )


class TestGetStatus:
    def test_disabled_client(self, config: EmbeddingClientConfig) -> None:
        client = EmbeddingClient(config, enabled=False)
        status = client.get_status()
        assert isinstance(status, EmbeddingClientStatus)
        assert status.enabled is False
        assert status.circuit_open is False
        assert status.fail_count == 0
        assert status.resets_in_sec is None

    def test_enabled_closed_circuit(self, config: EmbeddingClientConfig) -> None:
        client = EmbeddingClient(config, enabled=True)
        status = client.get_status()
        assert status.enabled is True
        assert status.circuit_open is False
        assert status.resets_in_sec is None

    def test_circuit_open_shows_resets_in_sec(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config, enabled=True)
        # Force circuit open
        client._fail_count = config.circuit_open_after
        client._circuit_opened_at = time.monotonic()
        status = client.get_status()
        assert status.circuit_open is True
        assert status.resets_in_sec is not None
        assert 0.0 < status.resets_in_sec <= config.circuit_reset_sec

    def test_circuit_open_fail_count_preserved(
        self, config: EmbeddingClientConfig
    ) -> None:
        client = EmbeddingClient(config, enabled=True)
        client._fail_count = 5
        client._circuit_opened_at = time.monotonic()
        status = client.get_status()
        assert status.fail_count == 5

    def test_auto_reset_when_elapsed(self) -> None:
        cfg = EmbeddingClientConfig(
            embed_url="http://localhost:8080/embed",
            circuit_open_after=3,
            circuit_reset_sec=0.001,
        )
        client = EmbeddingClient(cfg, enabled=True)
        client._fail_count = cfg.circuit_open_after
        client._circuit_opened_at = time.monotonic() - 1.0  # way past reset
        status = client.get_status()
        # Circuit auto-reset
        assert status.circuit_open is False
        assert status.resets_in_sec is None


# ── HybridRetriever attributes ────────────────────────────────────────────────


class TestHybridRetrieverAttributes:
    def test_embed_client_stored(self, config: EmbeddingClientConfig) -> None:
        ec = EmbeddingClient(config, enabled=False)
        ret = HybridRetriever(embed_client=ec, db_config=MIN_DB_CONFIG)
        assert ret.embed_client is ec

    def test_embed_client_defaults_to_none(self) -> None:
        ret = HybridRetriever(db_config=MIN_DB_CONFIG)
        assert ret.embed_client is None

    def test_last_retrieval_mode_defaults_to_unknown(self) -> None:
        ret = HybridRetriever(db_config=MIN_DB_CONFIG)
        assert ret.last_retrieval_mode == "unknown"


# ── /memory status command ────────────────────────────────────────────────────


def _make_mixin() -> object:
    from agent.commands.cmd_memory import _MemoryMixin
    from agent.commands.output_port import CliOutputPort

    mixin = _MemoryMixin.__new__(_MemoryMixin)
    mixin._out = MagicMock(spec=CliOutputPort)
    mixin._ctx = MagicMock()
    mixin._ctx.services_required.audit_logger = None
    # build_memory_status() reads the typed configuration, so the fixture supplies the
    # fields it actually uses. The counts come from the store accessor, so the fixture
    # supplies no DB path: a status path that opened its own connection would have
    # nothing to read here and the test would fail.
    mixin._ctx.cfg.memory.memory_max_pinned = 20
    mixin._ctx.cfg.memory.memory_retention_days = 90
    return mixin


class TestCmdMemoryStatus:
    def test_memory_disabled_writes_disabled_message(self) -> None:
        mixin = _make_mixin()
        mixin._memory_status(None)
        mixin._out.write.assert_called_once()
        msg = mixin._out.write.call_args[0][0]
        assert "disabled" in msg

    def test_memory_enabled_writes_table(self, config: EmbeddingClientConfig) -> None:
        ec = EmbeddingClient(config, enabled=True)
        mem = MagicMock()
        mem.retriever.embed_client = ec
        mem.retriever.last_retrieval_mode = "fts_only"
        mixin = _make_mixin()
        mixin._memory_status(mem)
        mixin._out.write_table.assert_called_once()
        args = mixin._out.write_table.call_args[0]
        rows = args[1]
        enabled_row = next(r for r in rows if r[0] == "Embedding enabled")
        assert enabled_row[1] == "Yes"

    def test_circuit_open_shown_in_status(self, config: EmbeddingClientConfig) -> None:
        ec = EmbeddingClient(config, enabled=True)
        ec._fail_count = config.circuit_open_after
        ec._circuit_opened_at = time.monotonic()
        mem = MagicMock()
        mem.retriever.embed_client = ec
        mem.retriever.last_retrieval_mode = "fts_only"
        mixin = _make_mixin()
        mixin._memory_status(mem)
        args = mixin._out.write_table.call_args[0]
        rows = args[1]
        circuit_row = next(r for r in rows if r[0] == "Circuit")
        assert "OPEN" in circuit_row[1]

    def test_no_embed_client_writes_message(self) -> None:
        mem = MagicMock()
        mem.retriever.embed_client = None
        mixin = _make_mixin()
        mixin._memory_status(mem)
        mixin._out.write.assert_called_once()
        msg = mixin._out.write.call_args[0][0]
        assert "embed_client" in msg

    def test_last_retrieval_mode_shown(self, config: EmbeddingClientConfig) -> None:
        ec = EmbeddingClient(config, enabled=True)
        mem = MagicMock()
        mem.retriever.embed_client = ec
        mem.retriever.last_retrieval_mode = "hybrid"
        mixin = _make_mixin()
        mixin._memory_status(mem)
        args = mixin._out.write_table.call_args[0]
        rows = args[1]
        mode_row = next(r for r in rows if r[0] == "Last retrieval mode")
        assert mode_row[1] == "hybrid"

    def test_pinned_count_comes_from_the_store_accessor(
        self, config: EmbeddingClientConfig
    ) -> None:
        """The status figure is read through the store, not a connection the mixin opens.

        The accessor is the mock here, so the test fails if the status path builds its own
        connection again: the row would then show a count the fixture never supplied (REQ-005).
        """
        ec = EmbeddingClient(config, enabled=True)
        mem = MagicMock()
        mem.retriever.embed_client = ec
        mem.retriever.last_retrieval_mode = "hybrid"
        mem.store.pinned_count.return_value = 3
        mixin = _make_mixin()
        mixin._memory_status(mem)
        rows = mixin._out.write_table.call_args[0][1]
        pinned_row = next(r for r in rows if r[0] == "Pinned")
        assert pinned_row[1] == "3 / 20"
        mem.store.pinned_count.assert_called_once_with()


# ── build_status_table mode labels ─────────────────────────────────────────────


class TestBuildStatusTableModeLabels:
    def test_memory_layer_disabled_label(self) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        status = MemoryStatus(memory_layer_enabled=False)
        rows = build_status_table(status)
        mode_row = next(r for r in rows if r[0] == "Mode")
        assert mode_row[1] == "Memory layer disabled"

    def test_hybrid_mode_label(self, config: EmbeddingClientConfig) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        status = MemoryStatus(
            memory_layer_enabled=True,
            embedding_enabled=True,
            circuit_open=False,
        )
        rows = build_status_table(status)
        mode_row = next(r for r in rows if r[0] == "Mode")
        assert mode_row[1] == "Hybrid mode (semantic + FTS)"

    def test_degraded_mode_label(self, config: EmbeddingClientConfig) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        ec = EmbeddingClient(config, enabled=True)
        ec._fail_count = config.circuit_open_after
        ec._circuit_opened_at = time.monotonic()
        status = MemoryStatus(
            memory_layer_enabled=True,
            embedding_enabled=True,
            circuit_open=True,
        )
        rows = build_status_table(status)
        mode_row = next(r for r in rows if r[0] == "Mode")
        assert mode_row[1] == "Degraded mode (circuit open, FTS fallback)"

    def test_fts_only_label(self, config: EmbeddingClientConfig) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        status = MemoryStatus(
            memory_layer_enabled=True,
            embedding_enabled=False,
            circuit_open=False,
        )
        rows = build_status_table(status)
        mode_row = next(r for r in rows if r[0] == "Mode")
        assert mode_row[1] == "Memory enabled, embedding disabled (FTS-only)"


# ── Pinned row (REQ-001) ──────────────────────────────────────────────────────


class TestPinnedRow:
    def test_pinned_row_renders_ratio(self) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        status = MemoryStatus(
            memory_layer_enabled=True,
            pinned_count=3,
            memory_max_pinned=10,
        )
        rows = build_status_table(status)
        pinned_row = next(r for r in rows if r[0] == "Pinned")
        assert pinned_row[1] == "3 / 10"

    def test_pinned_row_defaults_to_zero(self) -> None:
        from agent.commands.memory_status import MemoryStatus, build_status_table

        status = MemoryStatus()
        rows = build_status_table(status)
        pinned_row = next(r for r in rows if r[0] == "Pinned")
        assert pinned_row[1] == "0 / 0"


# ── Aggregate Memory rows (REQ-009) ───────────────────────────────────────────


class TestAggregateMemoryRows:
    """The rows REQ-009 names carry counts and configured numbers only (REQ-010)."""

    def _status(self, *, report: ConsistencyReport) -> MemoryStatus:
        mem = MagicMock()
        mem.retriever.embed_client = None
        mem.retriever.fts_fallback_count = 0
        mem.retriever.last_retrieval_mode = "fts_only"
        mem.get_activation_mode.return_value = "fts_only"
        mem.get_stats.return_value = {
            "total": 10,
            "semantic": 6,
            "episodic": 4,
            "by_source": {},
            "embed_skip": 0,
        }
        mem.store.pinned_count.return_value = 1
        # The aggregate rows are read through the store accessor, so the fixture supplies
        # the report here and the display path still opens no connection of its own.
        mem.store.check_consistency.return_value = report
        cfg = MagicMock()
        cfg.memory.memory_max_pinned = 20
        cfg.memory.memory_retention_days = 45
        return build_memory_status(mem, cfg)

    def _values(self, status: MemoryStatus) -> dict[str, str]:
        return {row[0]: row[1] for row in build_status_table(status)}

    def test_retention_and_consistency_rows_render_the_read_values(self) -> None:
        values = self._values(
            self._status(report=ConsistencyReport(memories=10, fts=10, vec=9))
        )
        assert values["Retention (days)"] == "45"
        assert values["Consistency mismatches"] == "1"

    def test_all_three_counts_agree_renders_zero(self) -> None:
        values = self._values(
            self._status(report=ConsistencyReport(memories=10, fts=10, vec=10))
        )
        assert values["Consistency mismatches"] == "0"

    def test_search_mode_row_still_renders_the_degraded_label(self) -> None:
        values = self._values(
            self._status(report=ConsistencyReport(memories=10, fts=10, vec=10))
        )
        assert (
            values["Last retrieval mode"]
            == "fts_only  [DEGRADED — embedding unavailable]"
        )

    def test_counters_with_no_source_at_head_are_not_fabricated(self) -> None:
        # No extraction or prune counter exists at HEAD, so the row says the value is not
        # tracked rather than showing a zero that was never measured.
        values = self._values(
            self._status(report=ConsistencyReport(memories=10, fts=10, vec=10))
        )
        assert values["Extraction count"] == "not tracked"
        assert values["Prune count"] == "not tracked"

    def test_populated_counters_render_the_number(self) -> None:
        status = MemoryStatus(extraction_count=7, prune_count=3)
        values = self._values(status)
        assert values["Extraction count"] == "7"
        assert values["Prune count"] == "3"

    def test_new_fields_can_hold_counts_only(self) -> None:
        fields = {f.name: str(f.type) for f in dataclasses.fields(MemoryStatus)}
        for name in (
            "retention_days",
            "consistency_mismatches",
            "extraction_count",
            "prune_count",
        ):
            assert "int" in fields[name], name
