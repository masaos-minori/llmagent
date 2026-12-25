"""tests/mcp_servers/file/test_file_read_health_posture.py

Security Posture publication and the HTTP bind gate for
scripts/mcp_servers/file/read_server.py (REQ-002, REQ-003, REQ-011).

The posture is built once at module import from the already loaded config, so the gate is
startup-only and no later /health probe re-validates it (ADR-003 Static Availability).
FileReadConfig is frozen, so a failing posture is produced with `dataclasses.replace()`.
"""

from __future__ import annotations

import dataclasses
import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mcp_servers.file import read_server
from shared.security.posture_contract import SecurityPosture

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers._health_posture_contract import (
    assert_bind_gate_allows,
    assert_block_carries_no_config_values,
    assert_failed_check_reason,
    assert_fingerprint_changes,
    assert_fingerprint_is_64_lowercase_hex,
    assert_gate_refuses_bind,
    assert_health_503_unvalidated,
    assert_health_block_carries_contract,
    assert_posture_unvalidated_with_failed_check,
    assert_posture_validated_and_ready,
    assert_view_carries_counts,
)

_READ_CHECK_IDS = {
    "server.allowed_dirs_configured",
    "server.allowed_dirs_exist",
    "server.max_read_bytes",
}


@pytest.fixture
def client() -> TestClient:
    """TestClient for the real file-read app with the test-suite Bearer token."""
    return TestClient(read_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _security_block(client: TestClient) -> dict[str, Any]:
    """Return the `security` block of a real /health response body."""
    body: dict[str, Any] = client.get("/health").json()
    block = body["security"]
    assert isinstance(block, dict)
    return block


def _published_checks(client: TestClient) -> dict[str, str]:
    """Return the published check ids mapped to their published status values."""
    return {
        str(check["id"]): str(check["status"])
        for check in _security_block(client)["checks"]
    }


def _posture_with(
    monkeypatch: pytest.MonkeyPatch, **overrides: object
) -> SecurityPosture:
    """Rebuild the posture from a patched copy of the frozen loaded config."""
    posture = read_server._build_security_posture(
        dataclasses.replace(read_server._cfg, **overrides)
    )
    monkeypatch.setattr(read_server, "_security_posture", posture)
    return posture


def _failed_checks(posture: SecurityPosture) -> dict[str, str]:
    """Return the failed check ids mapped to their reason codes."""
    return {
        check.check_id: check.reason_code
        for check in posture.checks
        if check.status.value == "failed"
    }


def _let_the_module_log(monkeypatch: pytest.MonkeyPatch) -> None:
    """Re-enable propagation so caplog sees the dedicated logger shared.logger disables."""
    monkeypatch.setattr(logging.getLogger(read_server.__name__), "propagate", True)


class TestPosturePublication:
    """AC-002: file-read-mcp publishes the posture on /health with no path or Secret."""

    def test_health_body_carries_the_security_block(self, client: TestClient) -> None:
        assert_health_block_carries_contract(client, server_key="file_read")

    def test_published_check_ids_cover_file_read_s_own_rules(
        self, client: TestClient
    ) -> None:
        assert _READ_CHECK_IDS <= set(_published_checks(client))

    def test_shipped_config_produces_a_validated_posture(self) -> None:
        assert_posture_validated_and_ready(read_server._security_posture)

    def test_block_carries_no_allowed_dir_or_token(self, client: TestClient) -> None:
        cfg = read_server._cfg
        assert_block_carries_no_config_values(
            client, [cfg.auth_token, *cfg.allowed_dirs]
        )


class TestFingerprintView:
    """The view row 47 defines is scalars and counts only (REQ-009)."""

    def test_view_carries_counts_instead_of_list_values(self) -> None:
        view = read_server._read_security_view(read_server._cfg)
        assert_view_carries_counts(
            view,
            count_key="allowed_dirs_count",
            expected_count=len(read_server._cfg.allowed_dirs),
        )

    def test_fingerprint_is_64_lowercase_hex(self) -> None:
        assert_fingerprint_is_64_lowercase_hex(read_server._security_posture)

    def test_fingerprint_changes_when_a_security_setting_changes(self) -> None:
        original = read_server._security_posture.fingerprint
        cfg = read_server._cfg
        patched = dataclasses.replace(cfg, max_read_bytes=cfg.max_read_bytes + 1)

        assert_fingerprint_changes(
            read_server._build_security_posture(patched), original
        )


class TestBindGate:
    """AC-003: file-read-mcp does not bind HTTP when validation fails."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        assert_bind_gate_allows(read_server._enforce_posture_gate)

    def test_empty_allowed_dirs_makes_the_posture_unvalidated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, allowed_dirs=[])
        assert_posture_unvalidated_with_failed_check(
            posture,
            check_id="server.allowed_dirs_configured",
            reason_code="allowlist_empty",
        )

    def test_missing_allowed_dir_is_a_startup_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, allowed_dirs=["/nonexistent/allowed/dir"])

        assert (
            _failed_checks(posture)["server.allowed_dirs_exist"]
            == "allowed_dir_invalid"
        )

    def test_non_positive_byte_limit_is_a_startup_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, max_read_bytes=0)
        assert_failed_check_reason(
            posture, check_id="server.max_read_bytes", reason_code="config_invalid"
        )

    def test_gate_refuses_bind_and_logs_reason_codes(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        _let_the_module_log(monkeypatch)
        _posture_with(monkeypatch, allowed_dirs=[])
        assert_gate_refuses_bind(
            read_server._enforce_posture_gate,
            caplog.records,
            expected=["server.allowed_dirs_configured:allowlist_empty"],
            forbidden=["/opt/llm"],
            refusal_scope=True,
        )

    def test_health_returns_503_when_the_posture_is_not_validated(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        _posture_with(monkeypatch, allowed_dirs=[])
        assert_health_503_unvalidated(client.get("/health"))
