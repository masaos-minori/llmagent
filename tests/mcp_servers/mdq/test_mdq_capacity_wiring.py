"""tests/mcp_servers/mdq/test_mdq_capacity_wiring.py

Per-store wiring proof for mdq.sqlite (REQ-012, AC-2, AC-3 test half).

Levels come from `MdqCapacitySampler` recording real measurements against configured
pairs carried by a `StartupConfig`-shaped fixture and a temp store: the assertions
prove row 23's construction and call sites, not a synthetic tracker hand-off
(existing mdq tests supply synthetic trackers only). The critical pair is a tiny
synthetic value against the temp file and the ok pair is large (procedure Assumptions),
so the recorded level comes from classification, not from a hand-recorded state.

Fixture conventions follow the neighbouring mdq tests: the startup result comes from
`tests.mcp_servers.mdq._startup.make_startup` and the health body is decoded with
`parse_health_body` as in `test_mdq_health_posture.py`.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import patch

import pytest
from mcp_servers.mdq import mdq_capacity as mdq_capacity_module
from mcp_servers.mdq import mdq_server
from mcp_servers.mdq.health_check import MDQ_CAPABILITY, check_health
from mcp_servers.mdq.mdq_capacity import (
    _FRESHNESS_WINDOW_SECONDS,
    MDQ_STORE_KEY,
    MdqCapacitySampler,
)
from mcp_servers.mdq.mdq_models import MdqValidationError
from mcp_servers.mdq.mdq_service import MdqService
from mcp_servers.mdq.startup_config import StartupConfig
from shared.capacity_metrics import CapacityLevel
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    HEALTH_REASON_CAPACITY_CRITICAL,
    parse_health_body,
)
from shared.mdq_schema import MDQ_CREATE_STATEMENTS

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract

# Synthetic pairs, not shipped magnitudes: the db_size pair classifies every measured
# temp store, so a tiny pair forces `critical` and a huge pair admits `ok`.
_CRITICAL_PAIRS: dict[str, object] = {"db_size_warning_mb": 0, "db_size_critical_mb": 0}
_OK_PAIRS: dict[str, object] = {
    "db_size_warning_mb": 10_000,
    "db_size_critical_mb": 10_001,
}


def _canonical_store(tmp_path: Path, pairs: dict[str, object]) -> StartupConfig:
    """A healthy mdq store built from the canonical statements, with the pairs configured."""
    db = tmp_path / "mdq.sqlite"
    conn = sqlite3.connect(db)
    try:
        for statement in MDQ_CREATE_STATEMENTS:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()
    return cast(
        StartupConfig, make_startup(str(db), allowed_dirs=[str(tmp_path)], **pairs)
    )


def _wire_handlers(
    monkeypatch: pytest.MonkeyPatch, cfg: StartupConfig
) -> MdqCapacitySampler:
    """Replace the server's service and capacity state with fixtures built from `cfg`."""
    service = MdqService(cfg)
    sampler = MdqCapacitySampler(cfg)
    monkeypatch.setattr(mdq_server, "_service", service)
    monkeypatch.setattr(mdq_server, "_capacity", sampler)
    return sampler


def _md_file(tmp_path: Path) -> Path:
    md_file = tmp_path / "doc.md"
    md_file.write_text("# Capacity wiring\n\nProof document for the mdq write gates.\n")
    return md_file


class TestWriteHandlerGate:
    """Row 23's write call sites: the sampler's tracker reaches both guarded handlers."""

    async def test_index_paths_write_refused_at_critical(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        cfg = _canonical_store(tmp_path, _CRITICAL_PAIRS)
        sampler = _wire_handlers(monkeypatch, cfg)
        service = mdq_server._service
        md_file = _md_file(tmp_path)
        with patch.object(service, "index_paths", wraps=service.index_paths) as spy:
            with pytest.raises(MdqValidationError, match="critical"):
                await mdq_server._handle_index_paths({"paths": [str(md_file)]})
        assert spy.call_args.kwargs.get("capacity") is sampler.tracker
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.CRITICAL
        assert "refused" in caplog.text

    async def test_index_paths_dry_run_stays_available_at_critical(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """mdq AC-4: the refusal is a write refusal; the decision-only preview still runs."""
        cfg = _canonical_store(tmp_path, _CRITICAL_PAIRS)
        _wire_handlers(monkeypatch, cfg)
        md_file = _md_file(tmp_path)

        text = await mdq_server._handle_index_paths(
            {"paths": [str(md_file)], "dry_run": True}
        )

        assert isinstance(text, str) and text

    async def test_write_handlers_complete_at_ok(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg = _canonical_store(tmp_path, _OK_PAIRS)
        sampler = _wire_handlers(monkeypatch, cfg)
        service = mdq_server._service
        md_file = _md_file(tmp_path)
        with (
            patch.object(
                service, "index_paths", wraps=service.index_paths
            ) as index_spy,
            patch.object(
                service, "refresh_index", wraps=service.refresh_index
            ) as refresh_spy,
        ):
            index_text = await mdq_server._handle_index_paths({"paths": [str(md_file)]})
            refresh_text = await mdq_server._handle_refresh_index(
                {"paths": [str(md_file)]}
            )
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.OK
        assert index_spy.call_args.kwargs.get("capacity") is sampler.tracker
        assert refresh_spy.call_args.kwargs.get("capacity") is sampler.tracker
        assert isinstance(index_text, str) and isinstance(refresh_text, str)


class TestHealthBody:
    """Row 23's health call site: the body carries the level the sampler recorded."""

    def test_critical_level_maps_to_degraded_with_the_capacity_code(
        self, tmp_path: Path
    ) -> None:
        cfg = _canonical_store(tmp_path, _CRITICAL_PAIRS)
        sampler = MdqCapacitySampler(cfg)
        sampler.refresh()
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.CRITICAL

        report = parse_health_body(
            json.loads(cast("bytes", check_health(cfg, capacity=sampler.tracker).body))
        )

        entry = report.capabilities[MDQ_CAPABILITY]
        assert entry.state == CAPABILITY_STATE_DEGRADED
        assert entry.reason_code == HEALTH_REASON_CAPACITY_CRITICAL

    def test_ok_level_keeps_the_capability_ok(self, tmp_path: Path) -> None:
        cfg = _canonical_store(tmp_path, _OK_PAIRS)
        sampler = MdqCapacitySampler(cfg)
        sampler.refresh()
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.OK

        report = parse_health_body(
            json.loads(cast("bytes", check_health(cfg, capacity=sampler.tracker).body))
        )

        assert report.capabilities[MDQ_CAPABILITY].state == CAPABILITY_STATE_OK

    async def test_health_handler_refreshes_then_passes_the_tracker(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg = _canonical_store(tmp_path, _CRITICAL_PAIRS)
        sampler = MdqCapacitySampler(cfg)
        monkeypatch.setattr(mdq_server, "_capacity", sampler)

        with patch.object(
            mdq_server, "check_health", wraps=mdq_server.check_health
        ) as spy:
            response = await mdq_server.health()

        assert spy.call_args.kwargs.get("capacity") is sampler.tracker
        # The handler refreshed before composing: the level was recorded by that call.
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.CRITICAL
        assert response.status_code == 200


class TestSamplerConstruction:
    """Row 22's sampler driven directly: constructed state, owned store, freshness, report-only."""

    def test_server_state_holds_a_capacity_sampler(self) -> None:
        """The module-level state is the sampler built from the server's startup result."""
        assert isinstance(mdq_server._capacity, MdqCapacitySampler)

    def test_construction_records_no_level(self, tmp_path: Path) -> None:
        """Import-path safety: construction performs no measurement."""
        sampler = MdqCapacitySampler(_canonical_store(tmp_path, _CRITICAL_PAIRS))
        assert sampler.tracker.level(MDQ_STORE_KEY) is None

    def test_only_mdq_is_measured(self, tmp_path: Path) -> None:
        sampler = MdqCapacitySampler(_canonical_store(tmp_path, _OK_PAIRS))
        sampler.refresh()
        assert sampler.tracker.stores() == (MDQ_STORE_KEY,)

    def test_refresh_remeasures_only_after_the_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        clock = {"now": 1000.0}
        monkeypatch.setattr(
            mdq_capacity_module, "time", SimpleNamespace(monotonic=lambda: clock["now"])
        )
        sampler = MdqCapacitySampler(_canonical_store(tmp_path, _OK_PAIRS))
        with patch.object(
            sampler._collector, "measure_store", wraps=sampler._collector.measure_store
        ) as measure:
            sampler.refresh()
            assert measure.call_count == 1
            clock["now"] += 1.0
            sampler.refresh()
            assert measure.call_count == 1  # inside the window: no re-measure
            clock["now"] += _FRESHNESS_WINDOW_SECONDS + 1.0
            sampler.refresh()
            assert measure.call_count == 2

    def test_refresh_never_raises_and_keeps_the_last_level(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        sampler = MdqCapacitySampler(_canonical_store(tmp_path, _OK_PAIRS))
        sampler.refresh()
        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.OK

        def _fail(store: str, db_path: Path) -> None:
            raise OSError("measurement unavailable")

        monkeypatch.setattr(sampler._collector, "measure_store", _fail)
        sampler._last_sample = None  # age the sample so `refresh` attempts again
        sampler.refresh()  # must not raise

        assert sampler.tracker.level(MDQ_STORE_KEY) is CapacityLevel.OK
        assert "capacity refresh failed" in caplog.text
