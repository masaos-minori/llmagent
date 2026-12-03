"""tests/mcp_servers/mdq/test_mdq_health_posture.py

Security Posture HTTP bind gate for scripts/mcp_servers/mdq/mdq_server.py (REQ-004, AC-004).

The posture is built once at module import from the shared startup-configuration result, so the
gate is startup-only and no later /health probe re-validates it (ADR-003 Static Availability).
tests/conftest.py sets MCP_MDQ_AUTH_TOKEN to a non-empty dummy value, so the shipped posture
carries every check as OK and stays validated.

The second class covers the capacity branch of the same probe: the capability entry for this
process's store is reported through the closed state and reason vocabularies, and the level reaches
the body only through that entry, never as a measured value in `details` (REQ-007, AC-3).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path
from types import MappingProxyType

import pytest
from mcp_servers.mdq import mdq_server
from mcp_servers.mdq.health_check import (
    MDQ_CAPABILITY,
    MDQ_STORE_KEY,
    check_health,
)
from mcp_servers.mdq.mdq_security_validation import build_mdq_posture
from mcp_servers.mdq.startup_config import StartupConfig
from shared.capacity_metrics import CapacityLevel, RevalidationTracker
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_REASON_CAPACITY_CRITICAL,
    HEALTH_REASON_SERVER_UNAVAILABLE,
    parse_health_body,
)
from shared.mdq_schema import MDQ_CREATE_STATEMENTS
from shared.security.result_dto import (
    REASON_DEPENDENCY_UNREACHABLE,
    SecurityCheckStatus,
)

pytestmark = pytest.mark.contract


def _let_the_module_log(monkeypatch: pytest.MonkeyPatch) -> None:
    """Re-enable propagation so caplog sees the dedicated logger shared.logger disables."""
    monkeypatch.setattr(logging.getLogger(mdq_server.__name__), "propagate", True)


def _unvalidated_startup() -> StartupConfig:
    """The startup result as it looks when nothing about the deployment is usable."""
    return StartupConfig(
        values=MappingProxyType({}), db_path="", auth_token="test-token"
    )


def _validated_startup(tmp_path: Path) -> StartupConfig:
    """A startup result every check passes, so a posture failure can only come from one check."""
    return StartupConfig(
        values=MappingProxyType({"allowed_dirs": [str(tmp_path)]}),
        db_path=str(tmp_path / "mdq.sqlite"),
        auth_token="test-token",
    )


class TestBindGate:
    """AC-004: mdq-mcp does not bind HTTP when the posture is not validated."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        mdq_server._enforce_posture_gate()

    def test_gate_refuses_bind_and_logs_reason_codes(
        self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The failure is carried as the field-path dependency key plus the contract reason code,
        # the shape check_health() produces, so the gate logs the same pair the body reports.
        posture = build_mdq_posture(
            _unvalidated_startup(),
            db_file_present=False,
            schema_error=("db_file", HEALTH_REASON_SERVER_UNAVAILABLE),
            schema_checked=True,
            index_stats=None,
        )
        monkeypatch.setattr(mdq_server, "_security_posture", posture)
        _let_the_module_log(monkeypatch)

        assert posture.validated is False
        failed = {
            f"{check.check_id}:{check.reason_code}"
            for check in posture.checks
            if check.status.value == "failed"
        }
        assert failed, "expected the failing inputs to produce a FAILED check"

        with pytest.raises(SystemExit) as excinfo:
            mdq_server._enforce_posture_gate()

        assert excinfo.value.code == 1
        gate_lines = [
            record.getMessage()
            for record in caplog.records
            if "refusing to bind" in record.getMessage()
        ]
        assert gate_lines, "the gate did not log a refusal"
        for expected in failed:
            assert expected in gate_lines[0]

    def test_empty_index_over_rows_is_not_validated_and_refuses_bind(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        tmp_path: Path,
    ) -> None:
        """AC-4: an empty FTS index over rows is a FAILED check, so the gate refuses the bind."""
        posture = build_mdq_posture(
            _validated_startup(tmp_path),
            db_file_present=True,
            schema_error=None,
            schema_checked=True,
            index_stats={"document_count": 4, "chunk_count": 5, "fts_row_count": 0},
        )
        monkeypatch.setattr(mdq_server, "_security_posture", posture)
        _let_the_module_log(monkeypatch)

        # Every other check is OK on this startup, so the empty index is the only failure the gate sees.
        assert posture.validated is False
        index_check = {check.check_id: check for check in posture.checks}[
            "server.index_available"
        ]
        assert index_check.status is SecurityCheckStatus.FAILED
        assert index_check.reason_code == REASON_DEPENDENCY_UNREACHABLE

        with pytest.raises(SystemExit) as excinfo:
            mdq_server._enforce_posture_gate()

        assert excinfo.value.code == 1
        gate_lines = [
            record.getMessage()
            for record in caplog.records
            if "refusing to bind" in record.getMessage()
        ]
        assert gate_lines, "the gate did not log a refusal"
        assert "server.index_available:dependency_unreachable" in gate_lines[0]


def _critical_tracker() -> RevalidationTracker:
    """The critical state the tracker reports for this process's store, supplied by the test."""
    tracker = RevalidationTracker()
    tracker.record(MDQ_STORE_KEY, CapacityLevel.CRITICAL, integrity_ok=True)
    return tracker


def _canonical_store(tmp_path: Path) -> StartupConfig:
    """The store the probe reads, built from the canonical statements so the condition is healthy."""
    conn = sqlite3.connect(tmp_path / "mdq.sqlite")
    try:
        for statement in MDQ_CREATE_STATEMENTS:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()
    return _validated_startup(tmp_path)


def _body_for(
    startup: StartupConfig, capacity: RevalidationTracker | None = None
) -> dict[str, object]:
    """The decoded /health body the probe composes for the supplied startup result and tracker."""
    return json.loads(check_health(startup, capacity=capacity).body)


class TestCapacityCapabilityState:
    """AC-3: a capacity-critical store is not reported as normally available (REQ-007)."""

    def test_a_critical_level_reports_degraded_with_the_capacity_code(
        self, tmp_path: Path
    ) -> None:
        report = parse_health_body(
            _body_for(_canonical_store(tmp_path), _critical_tracker())
        )
        entry = report.capabilities[MDQ_CAPABILITY]
        assert entry.state == CAPABILITY_STATE_DEGRADED
        assert entry.reason_code == HEALTH_REASON_CAPACITY_CRITICAL
        assert report.degraded_reasons == (HEALTH_REASON_CAPACITY_CRITICAL,)

    def test_no_measured_value_reaches_the_body_from_the_capacity_branch(
        self, tmp_path: Path
    ) -> None:
        body = _body_for(_canonical_store(tmp_path), _critical_tracker())
        # The level is expressed through the capability entry only. `details` stays the pinned
        # non-sensitive set, so a measured size, count, or growth value cannot appear here.
        assert set(body["details"]) <= {
            "service",
            "allowed_dirs_count",
            "deny_all",
            "mdq_schema_id",
            "readiness_condition",
        }

    def test_no_tracker_supplied_keeps_the_report_as_it_is_today(
        self, tmp_path: Path
    ) -> None:
        # No plan row constructs a tracker for the mdq process, so the branch stays inert until a
        # caller supplies one; the body must not change on its own.
        report = parse_health_body(_body_for(_canonical_store(tmp_path)))
        entry = report.capabilities[MDQ_CAPABILITY]
        assert entry.state == CAPABILITY_STATE_OK
        assert entry.reason_code is None
        assert report.degraded_reasons == ()

    def test_a_dependency_failure_keeps_the_state_and_code_it_already_reports(
        self, tmp_path: Path
    ) -> None:
        startup = _validated_startup(tmp_path)
        report = parse_health_body(_body_for(startup, _critical_tracker()))
        entry = report.capabilities[MDQ_CAPABILITY]
        assert entry.state == CAPABILITY_STATE_UNAVAILABLE
        assert entry.reason_code == HEALTH_REASON_SERVER_UNAVAILABLE
