"""tests/mcp_servers/github/test_github_health_posture.py

Security Posture publication and the HTTP bind gate for
scripts/mcp_servers/github/github_server.py (REQ-002, REQ-003, REQ-007).

The posture is built once at module import from the already loaded config. The GitHub API
token stays a `dependencies` signal, so tests that assert a healthy payload patch
`_GITHUB_TOKEN` the same way tests/mcp_servers/github/test_github_server_endpoints.py does.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mcp_servers.github import github_server
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    HEALTH_REASON_CONFIG_MISSING,
    HEALTH_SCHEMA_VERSION,
    parse_health_body,
)
from shared.security.posture_contract import SecurityPosture

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS
from tests.mcp_servers._health_posture_contract import (
    assert_bind_gate_allows,
    assert_fingerprint_changes,
    assert_fingerprint_is_64_lowercase_hex,
    assert_gate_refuses_bind,
    assert_health_503_unvalidated,
    assert_health_block_carries_contract,
    assert_posture_unvalidated_with_failed_check,
    assert_posture_validated_and_ready,
    assert_view_carries_counts,
)

_GITHUB_CHECK_IDS = {
    "server.repo_allowlist",
    "server.force_push_policy",
    "server.pr_review_required",
    "server.protected_branches",
    "server.path_denylist",
    "server.max_file_size",
    "server.per_page_bounds",
}
_TOKEN_SENTINEL = "ghp_sentinel_token_must_not_appear_in_the_posture"


@pytest.fixture
def client() -> TestClient:
    """TestClient for the real github app with the test-suite Bearer token."""
    return TestClient(github_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _security_block(client: TestClient) -> dict[str, Any]:
    """Return the `security` block of a real /health response body."""
    body: dict[str, Any] = client.get("/health").json()
    block = body["security"]
    assert isinstance(block, dict)
    return block


def _published_check_ids(client: TestClient) -> set[str]:
    """Return the check ids the published block carries."""
    return {str(check["id"]) for check in _security_block(client)["checks"]}


def _posture_with(
    monkeypatch: pytest.MonkeyPatch, **overrides: object
) -> SecurityPosture:
    """Rebuild the posture with patched config values, then restore them."""
    cfg = github_server._cfg
    original = {name: getattr(cfg, name) for name in overrides}
    for name, value in overrides.items():
        setattr(cfg, name, value)
    try:
        posture = github_server._build_security_posture()
    finally:
        for name, value in original.items():
            setattr(cfg, name, value)
    monkeypatch.setattr(github_server, "_security_posture", posture)
    return posture


class TestPosturePublication:
    """AC-002: github-mcp publishes the posture on /health with no Secret in it."""

    def test_health_body_carries_the_security_block(self, client: TestClient) -> None:
        assert_health_block_carries_contract(client, server_key="github")

    def test_published_check_ids_cover_github_s_own_rules(
        self, client: TestClient
    ) -> None:
        published = _published_check_ids(client)

        assert _GITHUB_CHECK_IDS <= published

    def test_shipped_config_produces_a_validated_posture(self) -> None:
        assert_posture_validated_and_ready(github_server._security_posture)

    def test_block_carries_no_repo_name_token_or_denylist_entry(
        self, client: TestClient
    ) -> None:
        text = json.dumps(_security_block(client), ensure_ascii=False)
        cfg = github_server._cfg
        forbidden = [
            cfg.auth_token,
            cfg.llm_url,
            *cfg.allowed_repos,
            *cfg.path_denylist,
        ]

        assert all(value not in text for value in forbidden if value)

    def test_github_api_token_is_not_a_posture_input(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", _TOKEN_SENTINEL)
        text = json.dumps(_security_block(client), ensure_ascii=False)

        assert _TOKEN_SENTINEL not in text


class TestCapabilityBlock:
    """Token loss is reported as the optional capability `github.api` (REQ-006, T-06).

    The required capability `github.operations` stays `ok`, so a 503 body with no token still
    proves the required capability and does not block startup.
    """

    def test_token_loss_degrades_github_api_and_keeps_github_operations_ok(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", "")
        response = client.get("/health")
        body = response.json()

        assert response.status_code == 503
        assert body["capabilities"]["github.api"]["state"] == CAPABILITY_STATE_DEGRADED
        assert body["capabilities"]["github.api"]["reason_code"] == (
            HEALTH_REASON_CONFIG_MISSING
        )
        assert body["capabilities"]["github.operations"]["state"] == CAPABILITY_STATE_OK
        assert body["degraded_reasons"] == [HEALTH_REASON_CONFIG_MISSING]

    def test_with_the_token_both_capabilities_are_ok(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", _TOKEN_SENTINEL)
        response = client.get("/health")
        body = response.json()

        assert response.status_code == 200
        assert body["capabilities"]["github.api"]["state"] == CAPABILITY_STATE_OK
        assert body["capabilities"]["github.operations"]["state"] == CAPABILITY_STATE_OK
        assert body["degraded_reasons"] == []

    def test_the_existing_dependencies_entry_stays_and_the_block_round_trips(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The block is additive: the `dependencies` signal the tool gate uses is unchanged."""
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", "")
        body = client.get("/health").json()

        assert body["dependencies"]["github_token"] == "not_set"
        report = parse_health_body(body)
        assert report.health_schema_version == HEALTH_SCHEMA_VERSION
        assert report.capabilities["github.api"].state == CAPABILITY_STATE_DEGRADED
        assert report.capabilities["github.operations"].state == CAPABILITY_STATE_OK

    def test_the_block_names_the_state_and_never_the_token(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", _TOKEN_SENTINEL)
        text = json.dumps(client.get("/health").json(), ensure_ascii=False)

        assert _TOKEN_SENTINEL not in text


class TestWarningOnlySettingsStayStartable:
    """Row 09 keeps warning-only policy settings WARNING, so the gate does not fire."""

    def test_force_push_and_pr_review_warnings_keep_validated_true(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(
            monkeypatch, allow_force_push=True, require_pr_review=False
        )

        statuses = {check.check_id: check.status.value for check in posture.checks}
        assert statuses["server.force_push_policy"] == "warning"
        assert statuses["server.pr_review_required"] == "warning"
        assert posture.validated is True

    def test_gate_does_not_fire_for_warnings(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _posture_with(monkeypatch, allow_force_push=True)

        github_server._enforce_posture_gate()


class TestFingerprintView:
    """The view row 44 defines is scalars and counts only (REQ-009)."""

    def test_view_carries_counts_instead_of_list_values(self) -> None:
        view = github_server._github_security_view(github_server._cfg)

        assert view["llm_url_configured"] is bool(github_server._cfg.llm_url)
        assert_view_carries_counts(
            view,
            count_key="allowed_repos_count",
            expected_count=len(github_server._cfg.allowed_repos),
        )

    def test_fingerprint_is_64_lowercase_hex(self) -> None:
        assert_fingerprint_is_64_lowercase_hex(github_server._security_posture)

    def test_fingerprint_changes_when_a_security_setting_changes(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        original = github_server._security_posture.fingerprint
        cfg = github_server._cfg
        monkeypatch.setattr(cfg, "max_per_page", cfg.max_per_page + 1)

        assert_fingerprint_changes(github_server._build_security_posture(), original)


class TestBindGate:
    """AC-003: github-mcp does not bind HTTP when validation fails."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        assert_bind_gate_allows(github_server._enforce_posture_gate)

    def test_empty_repo_allowlist_makes_the_posture_unvalidated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, allowed_repos=[])
        assert_posture_unvalidated_with_failed_check(
            posture, check_id="server.repo_allowlist"
        )

    def test_empty_protected_branches_makes_the_posture_unvalidated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, protected_branches=[])

        assert posture.validated is False
        failed = {
            check.check_id for check in posture.checks if check.status.value == "failed"
        }
        assert "server.protected_branches" in failed

    def test_gate_refuses_bind_and_logs_reason_codes(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        _posture_with(monkeypatch, allowed_repos=[], protected_branches=[])
        assert_gate_refuses_bind(
            github_server._enforce_posture_gate,
            caplog.records,
            expected=[
                "server.repo_allowlist:allowlist_empty",
                "server.protected_branches:config_invalid",
            ],
        )

    def test_health_returns_503_when_the_posture_is_not_validated(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(github_server, "_GITHUB_TOKEN", "ghp_test_token")
        _posture_with(monkeypatch, allowed_repos=[])
        assert_health_503_unvalidated(client.get("/health"), expect_dependencies=True)
