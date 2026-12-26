"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_health_posture.py

Security Posture publication and the HTTP bind gate for
scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py (REQ-002, REQ-003, REQ-010).

The posture is built once at module import from the already loaded config, so a probe-time
config failure in `_check_health_deps()` does not change it.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from mcp_servers.rag_pipeline import rag_pipeline_server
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
    assert_warning_check_keeps_validated,
    failed_check_reasons,
)

_RAG_CHECK_IDS = {
    "server.embed_url_configured",
    "server.llm_url_configured",
    "server.rag_db_path_configured",
    "server.sqlite_vec_available",
    "server.top_k_bounds",
    "server.min_score_valid",
    "server.refiner_limits",
}


@pytest.fixture
def client() -> TestClient:
    """TestClient for the real rag-pipeline app with the test-suite Bearer token."""
    return TestClient(rag_pipeline_server.app, headers=MCP_TEST_AUTH_HEADERS)


@pytest.fixture(autouse=True)
def _stub_embed_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep /health network-free: the shipped embed_url points at an unreachable host."""

    async def _reachable(embed_url: str, **_kwargs: object) -> str:
        return "reachable"

    monkeypatch.setattr(
        "mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_embed_reachable",
        _reachable,
    )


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
    """Rebuild the posture with patched config values, then restore them."""
    cfg = rag_pipeline_server._cfg
    patched = dataclasses.replace(
        cfg, **cast("dict[str, Any]", overrides)
    )  # the DTO is frozen
    with monkeypatch.context() as scoped:
        scoped.setattr(rag_pipeline_server, "_cfg", patched)
        posture = rag_pipeline_server._build_security_posture()
    monkeypatch.setattr(rag_pipeline_server, "_security_posture", posture)
    return posture


class TestPosturePublication:
    """AC-002: rag-pipeline-mcp publishes the posture on /health with no path or Secret."""

    def test_health_body_carries_the_security_block(self, client: TestClient) -> None:
        assert_health_block_carries_contract(client, server_key="rag_pipeline")

    def test_published_check_ids_cover_rag_s_own_rules(
        self, client: TestClient
    ) -> None:
        assert _RAG_CHECK_IDS <= set(_published_checks(client))

    def test_disabled_refiner_limits_are_published_as_not_applicable(
        self, client: TestClient
    ) -> None:
        assert _published_checks(client)["server.refiner_limits"] == "not_applicable"

    def test_shipped_config_produces_a_validated_posture(self) -> None:
        assert_posture_validated_and_ready(rag_pipeline_server._security_posture)

    def test_block_carries_no_path_url_or_token(self, client: TestClient) -> None:
        cfg = rag_pipeline_server._cfg
        assert_block_carries_no_config_values(
            client,
            [
                cfg.auth_token,
                cfg.rag_db_path,
                cfg.sqlite_vec_so,
                cfg.llm_url,
                cfg.embed_url,
                cfg.mqe_prompt_template,
            ],
        )


class TestFingerprintView:
    """The view row 46 defines hashes paths and hosts as presence booleans only (REQ-009)."""

    def test_view_carries_presence_booleans_instead_of_path_values(self) -> None:
        view = rag_pipeline_server._cfg.non_secret_view()

        assert view["rag_db_path_present"] is bool(rag_pipeline_server._cfg.rag_db_path)
        assert view["sqlite_vec_so_present"] is bool(
            rag_pipeline_server._cfg.sqlite_vec_so
        )
        strings = [value for value in view.values() if isinstance(value, str)]

        assert strings == [rag_pipeline_server.RAG_PIPELINE_OWN_CONFIG_FILE]

    def test_fingerprint_is_64_lowercase_hex(self) -> None:
        assert_fingerprint_is_64_lowercase_hex(rag_pipeline_server._security_posture)

    def test_fingerprint_changes_when_a_security_setting_changes(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        original = rag_pipeline_server._security_posture.fingerprint
        cfg = rag_pipeline_server._cfg
        monkeypatch.setattr(
            rag_pipeline_server,
            "_cfg",
            dataclasses.replace(cfg, rag_top_k=cfg.rag_top_k + 1),
        )

        assert_fingerprint_changes(
            rag_pipeline_server._build_security_posture(), original
        )

    def test_posture_fingerprint_is_computed_from_the_dto_view(self) -> None:
        from shared.security.posture_contract import compute_config_fingerprint

        cfg = rag_pipeline_server._cfg
        assert rag_pipeline_server._security_posture.fingerprint == (
            compute_config_fingerprint(cfg.non_secret_view())
        )


class TestBindGate:
    """AC-003: rag-pipeline-mcp does not bind HTTP when validation fails."""

    def test_validated_posture_does_not_block_bind(self) -> None:
        assert_bind_gate_allows(rag_pipeline_server._enforce_posture_gate)

    def test_missing_extension_makes_the_posture_unvalidated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, sqlite_vec_so="/nonexistent/vec0.so")
        assert_posture_unvalidated_with_failed_check(
            posture,
            check_id="server.sqlite_vec_available",
            reason_code="dependency_unreachable",
        )

    def test_reversed_top_k_bounds_is_a_startup_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        posture = _posture_with(monkeypatch, rag_top_k=99)
        assert_failed_check_reason(
            posture, check_id="server.top_k_bounds", reason_code="config_invalid"
        )

    def test_empty_auth_token_is_a_warning_and_stays_validated(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Documented design: the server keeps the empty-token accept-all path and only
        # reports common.auth_token as a warning; Agent startup is what rejects it.
        posture = _posture_with(monkeypatch, auth_token="")
        assert_warning_check_keeps_validated(posture, check_id="common.auth_token")

    def test_gate_refuses_bind_and_logs_reason_codes(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        _posture_with(monkeypatch, sqlite_vec_so="/nonexistent/vec0.so")
        assert_gate_refuses_bind(
            rag_pipeline_server._enforce_posture_gate,
            caplog.records,
            expected=["server.sqlite_vec_available:dependency_unreachable"],
            forbidden=["/nonexistent/vec0.so"],
        )

    def test_health_returns_503_when_the_posture_is_not_validated(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        _posture_with(monkeypatch, sqlite_vec_so="/nonexistent/vec0.so")
        assert_health_503_unvalidated(client.get("/health"), expect_dependencies=True)


class TestEmbedOutageDoesNotBlockStartup:
    """AC-006: an unreachable embedding service does not affect startup posture."""

    def test_unreachable_embed_service_keeps_the_posture_validated(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        async def _unreachable(embed_url: str, **_kwargs: object) -> str:
            return "unreachable"

        monkeypatch.setattr(
            "mcp_servers.rag_pipeline.rag_pipeline_health_probe.probe_embed_reachable",
            _unreachable,
        )
        posture = rag_pipeline_server._build_security_posture()

        assert posture.validated is True
        assert "server.embed_url_configured" not in failed_check_reasons(posture)
        rag_pipeline_server._enforce_posture_gate()
        assert _security_block(client)["validated"] is True


class TestLifespanGate:
    """REQ-001: the lifespan gate refuses a failed posture on the test-client path."""

    def test_failed_posture_refuses_a_test_client_start(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _posture_with(monkeypatch, sqlite_vec_so="/nonexistent/vec0.so")

        with pytest.raises(RuntimeError, match="security posture failed"):
            with TestClient(rag_pipeline_server.app):
                pass

    def test_validated_posture_starts_through_the_lifespan(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from unittest.mock import AsyncMock, MagicMock

        svc = MagicMock()
        svc.start = AsyncMock()
        svc.stop = AsyncMock()
        monkeypatch.setattr(rag_pipeline_server, "_service", svc)

        with TestClient(rag_pipeline_server.app):
            svc.start.assert_awaited_once()
        svc.stop.assert_awaited_once()


class TestDependencyValuesLeakNothing:
    """REQ-007: the readiness dependency values are fixed states, never paths or hosts."""

    @pytest.mark.parametrize("state", ["unreadable", "missing_table", "load_failed"])
    def test_a_database_failure_value_carries_no_path(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        state: str,
    ) -> None:
        from unittest.mock import AsyncMock

        probe = "mcp_servers.rag_pipeline.rag_pipeline_health_probe"
        monkeypatch.setattr(f"{probe}.probe_rag_db", AsyncMock(return_value=state))
        monkeypatch.setattr(
            f"{probe}.probe_embed_reachable", AsyncMock(return_value="unreachable")
        )
        monkeypatch.setattr(
            f"{probe}.probe_llm_reachable", AsyncMock(return_value="unreachable")
        )
        cfg = rag_pipeline_server._cfg

        text = json.dumps(client.get("/health").json(), ensure_ascii=False)

        for value in (cfg.rag_db_path, cfg.sqlite_vec_so, cfg.llm_url, cfg.embed_url):
            assert not value or value not in text
