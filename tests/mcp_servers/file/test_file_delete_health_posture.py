"""tests/mcp_servers/file/test_file_delete_health_posture.py

Security Posture publication and the HTTP bind gate for
scripts/mcp_servers/file/delete_server.py (REQ-002, REQ-003, REQ-013).

The posture is built once at module import from the already loaded config, so a change made after
startup is not detected by this row; the existing log-and-continue behavior of the audit writer
remains the runtime behavior. FileDeleteConfig is
frozen, so a failing posture is produced with `dataclasses.replace()`.
"""

from __future__ import annotations

import dataclasses
import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mcp_servers.file import delete_server
from shared.security.posture_contract import SecurityPosture

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers._health_posture_contract import (
    assert_bind_gate_allows,
    assert_block_carries_no_config_values,
    assert_fingerprint_is_64_lowercase_hex,
    assert_gate_refuses_bind,
    assert_health_503_unvalidated,
    assert_health_block_carries_contract,
    assert_posture_unvalidated_with_failed_check,
    assert_posture_validated_and_ready,
)

_DELETE_CHECK_IDS = {
    "server.allowed_dirs_configured",
    "server.allowed_dirs_exist",
    "server.allowed_root_protected",
}


@pytest.fixture
def client() -> TestClient:
    """TestClient for the real file-delete app with the test-suite Bearer token."""
    return TestClient(delete_server.app, headers=MCP_TEST_AUTH_HEADERS)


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
    posture = delete_server._build_security_posture(
        dataclasses.replace(delete_server._cfg, **overrides)
    )
    monkeypatch.setattr(delete_server, "_security_posture", posture)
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
    monkeypatch.setattr(logging.getLogger(delete_server.__name__), "propagate", True)


class TestPosturePublication:
    """AC-002: file-delete-mcp publishes the posture on /health with no path or Secret."""

    def test_health_body_carries_the_security_block(self, client: TestClient) -> None:
        assert_health_block_carries_contract(client, server_key="file_delete")

    def test_published_check_ids_cover_file_delete_s_own_rules(
        self, client: TestClient
    ) -> None:
        published = set(_published_checks(client))

        assert _DELETE_CHECK_IDS <= published
        assert "server.audit_log_writable" not in published

    def test_shipped_config_produces_a_validated_posture(self) -> None:
        assert_posture_validated_and_ready(delete_server._security_posture)

    def test_block_carries_no_allowed_dir_or_token(self, client: TestClient) -> None:
        cfg = delete_server._cfg
        assert_block_carries_no_config_values(
            client, [cfg.auth_token, *cfg.allowed_dirs]
        )


class TestFingerprintView:
    """The view hashes non-secret counts and names only (REQ-009)."""

    def test_view_carries_counts_and_presence_flags(self) -> None:
        view = delete_server._delete_security_view(delete_server._cfg)

        assert view["allowed_dirs_count"] == len(delete_server._cfg.allowed_dirs)
        assert "audit_log_path_configured" not in view
        assert not any(isinstance(value, list) for value in view.values())

    def test_fingerprint_is_64_lowercase_hex(self) -> None:
        assert_fingerprint_is_64_lowercase_hex(delete_server._security_posture)

    def test_fingerprint_changes_when_the_allowed_dirs_count_changes(self) -> None:
        original = delete_server._security_posture.fingerprint
        cfg = delete_server._cfg
        patched = dataclasses.replace(cfg, allowed_dirs=[*cfg.allowed_dirs, "/tmp"])

        assert delete_server._build_security_posture(patched).fingerprint != original


class TestBindGate:
    """AC-003: file-delete-mcp does not bind HTTP when validation fails."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        assert_bind_gate_allows(delete_server._enforce_posture_gate)

    def test_empty_allowed_dirs_makes_the_posture_unvalidated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, allowed_dirs=[])
        assert_posture_unvalidated_with_failed_check(
            posture,
            check_id="server.allowed_dirs_configured",
            reason_code="allowlist_empty",
        )

    def test_root_allowed_dir_is_a_startup_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, allowed_dirs=["/"])

        assert (
            _failed_checks(posture)["server.allowed_root_protected"] == "config_invalid"
        )

    def test_gate_refuses_bind_and_logs_reason_codes(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        _let_the_module_log(monkeypatch)
        _posture_with(monkeypatch, allowed_dirs=[])
        assert_gate_refuses_bind(
            delete_server._enforce_posture_gate,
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
