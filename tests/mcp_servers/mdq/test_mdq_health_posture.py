"""tests/mcp_servers/mdq/test_mdq_health_posture.py

Security Posture HTTP bind gate for scripts/mcp_servers/mdq/mdq_server.py (REQ-004, AC-004).

The posture is built once at module import from the shared startup-configuration result, so the
gate is startup-only and no later /health probe re-validates it (ADR-003 Static Availability).
tests/conftest.py sets MCP_MDQ_AUTH_TOKEN to a non-empty dummy value, so the shipped posture
carries every check as OK and stays validated.
"""

from __future__ import annotations

import logging
from pathlib import Path
from types import MappingProxyType

import pytest
from mcp_servers.mdq import mdq_server
from mcp_servers.mdq.mdq_security_validation import build_mdq_posture
from mcp_servers.mdq.startup_config import StartupConfig
from shared.mcp_health_contract import HEALTH_REASON_SERVER_UNAVAILABLE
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
