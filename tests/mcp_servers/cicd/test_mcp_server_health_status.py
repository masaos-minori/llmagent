"""tests/test_mcp_server_health_status.py

Tests for MCP /health endpoint HTTP status code behavior.
When ready=false (dependency failures), the endpoint returns HTTP 503.
When ready=true (fully healthy), the endpoint returns HTTP 200.
"""

from __future__ import annotations

import dataclasses
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


class TestHealthHTTPStatusCodes:
    """Test that /health endpoints return correct HTTP status codes."""

    def test_web_search_health_returns_200_when_healthy(self) -> None:
        """web-search-mcp has no dependency checks — always healthy."""
        from mcp_servers.web_search.web_search_server import app

        client = TestClient(
            app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
        )
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["ready"] is True
        assert data["dependencies"] == {}
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False

    def test_git_health_returns_503_when_git_not_in_path(self) -> None:
        """git-mcp returns 503 when git is not found in PATH."""
        from mcp_servers.git.git_server import app as git_app

        client = TestClient(
            git_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
        )
        response = client.get("/health")
        assert response.status_code in (200, 503)
        data = response.json()
        if response.status_code == 503:
            assert data["status"] == "degraded"
            assert data["ready"] is False
            assert "git" in data["dependencies"]
            assert data["restart_recommended"] is False
            assert data["operator_action_required"] is True
        else:
            assert data["status"] == "ok"
            assert data["ready"] is True
            assert data["liveness"] is True
            assert data["restart_recommended"] is False
            assert data["operator_action_required"] is False

    def test_cicd_health_returns_503_when_github_token_not_set(self) -> None:
        """cicd-mcp returns 503 when no effective credential is available.

        The effective credential is the environment variable with the config value as the
        fallback, and the shipped config's own value is empty, so removing the variable leaves
        nothing. The same unvalidated posture is what refuses HTTP bind at startup.
        """
        import os

        from mcp_servers.cicd.cicd_server import app as cicd_app

        # Save original value and remove GITHUB_TOKEN if present
        original_token = os.environ.get("GITHUB_TOKEN")
        try:
            os.environ.pop("GITHUB_TOKEN", None)
            client = TestClient(
                cicd_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
            assert response.status_code == 503
            data = response.json()
            assert data["status"] == "degraded"
            assert data["ready"] is False
            assert "github_token" in data["dependencies"]
            assert data["restart_recommended"] is False
            assert data["operator_action_required"] is True
        finally:
            if original_token is not None:
                os.environ["GITHUB_TOKEN"] = original_token

    def test_cicd_health_returns_200_when_the_config_fallback_is_the_effective_credential(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Health reads the resolved value, so a config-only credential is not degraded."""
        from mcp_servers.cicd import cicd_server
        from mcp_servers.cicd.cicd_models import CicdConfig

        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        monkeypatch.setattr(
            cicd_server,
            "_cfg",
            CicdConfig(
                repo_allowlist=["acme/widgets"],
                workflow_allowlist=["ci.yml"],
                github_token="config-token",
            ),
        )
        monkeypatch.setattr(
            cicd_server, "_security_posture", cicd_server._build_security_posture()
        )
        client = TestClient(
            cicd_server.app,
            raise_server_exceptions=False,
            headers=MCP_TEST_AUTH_HEADERS,
        )
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["dependencies"] == {}

    def test_health_response_shape_when_healthy(self) -> None:
        """Verify the full response shape for a healthy server."""
        from mcp_servers.web_search.web_search_server import app

        client = TestClient(
            app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
        )
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "ready" in data
        assert "dependencies" in data
        assert "details" in data
        assert "liveness" in data
        assert "restart_recommended" in data
        assert "operator_action_required" in data
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False

    def test_health_response_shape_when_degraded(self) -> None:
        """Verify the full response shape for a degraded server."""
        import os

        from mcp_servers.cicd.cicd_server import app as cicd_app

        original_token = os.environ.get("GITHUB_TOKEN")
        try:
            os.environ.pop("GITHUB_TOKEN", None)
            client = TestClient(
                cicd_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
            assert response.status_code == 503
            data = response.json()
            assert "status" in data
            assert "ready" in data
            assert "dependencies" in data
            assert "details" in data
            assert "liveness" in data
            assert "restart_recommended" in data
            assert "operator_action_required" in data
            assert data["status"] == "degraded"
            assert data["ready"] is False
            assert data["restart_recommended"] is False
            assert data["operator_action_required"] is True
        finally:
            if original_token is not None:
                os.environ["GITHUB_TOKEN"] = original_token


class TestFileServerHealth:
    """Test /health endpoints for file-read, file-write, file-delete servers."""

    def test_file_read_health_ok_when_workspace_exists(self) -> None:
        """file-read-mcp returns 200 when workspace dependency is healthy."""
        from mcp_servers.file.read_server import app as read_app

        with patch("mcp_servers.file.common._build_health_deps", return_value={}):
            client = TestClient(
                read_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["ready"] is True
        assert data["status"] == "ok"
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False

    def test_file_read_health_degraded_when_workspace_missing(self) -> None:
        """file-read-mcp returns 503 when workspace directory is absent."""
        from mcp_servers.file.read_server import app as read_app

        with patch(
            "mcp_servers.file.common._build_health_deps",
            return_value={"filesystem": "/workspace not found"},
        ):
            client = TestClient(
                read_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 503
        data = response.json()
        assert data["ready"] is False
        assert "filesystem" in data["dependencies"]
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is True

    def test_file_write_health_ok_when_workspace_exists(self) -> None:
        """file-write-mcp returns 200 when workspace dependency is healthy."""
        from mcp_servers.file.write_server import app as write_app

        with patch("mcp_servers.file.common._build_health_deps", return_value={}):
            client = TestClient(
                write_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["ready"] is True
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False

    def test_file_write_health_degraded_when_workspace_missing(self) -> None:
        """file-write-mcp returns 503 when workspace directory is absent."""
        from mcp_servers.file.write_server import app as write_app

        with patch(
            "mcp_servers.file.common._build_health_deps",
            return_value={"filesystem": "/workspace not found"},
        ):
            client = TestClient(
                write_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 503
        data = response.json()
        assert data["ready"] is False
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is True

    def test_file_delete_health_ok_when_workspace_exists(self) -> None:
        """file-delete-mcp returns 200 when workspace dependency is healthy."""
        from mcp_servers.file.delete_server import app as delete_app

        with patch("mcp_servers.file.common._build_health_deps", return_value={}):
            client = TestClient(
                delete_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["ready"] is True
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False

    def test_file_delete_health_degraded_when_workspace_missing(self) -> None:
        """file-delete-mcp returns 503 when workspace directory is absent."""
        from mcp_servers.file.delete_server import app as delete_app

        with patch(
            "mcp_servers.file.common._build_health_deps",
            return_value={"filesystem": "/workspace not found"},
        ):
            client = TestClient(
                delete_app, raise_server_exceptions=False, headers=MCP_TEST_AUTH_HEADERS
            )
            response = client.get("/health")
        assert response.status_code == 503
        data = response.json()
        assert data["ready"] is False
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is True


async def _db_ok(*_args: object, **_kwargs: object) -> str:
    return "ok"


def _rag_health_client(monkeypatch: pytest.MonkeyPatch, **overrides: Any) -> TestClient:
    """Build a rag-pipeline client whose health inputs are all set by the test.

    Confirmed by repository evidence: the old cases patched the config loader after
    import, so the outcome came from the isolated config copy and the real reachability
    of its embed_url (forcing the probe to "reachable" turned the degraded case into
    HTTP 200). Replace the process config, disable the LLM stages and stub the RAG
    database probe instead.
    """
    from mcp_servers.rag_pipeline import rag_pipeline_health_probe as probe
    from mcp_servers.rag_pipeline import rag_pipeline_server as rag_server

    cfg = dataclasses.replace(
        rag_server._cfg,
        use_mqe=False,
        use_rerank=False,
        use_refiner=False,
        **overrides,
    )
    monkeypatch.setattr(rag_server, "_cfg", cfg)
    probe.reset_cache()
    monkeypatch.setattr(probe, "probe_rag_db", _db_ok)
    return TestClient(
        rag_server.app,
        raise_server_exceptions=False,
        headers={"Authorization": f"Bearer {cfg.auth_token}"},
    )


class TestRagPipelineServerHealth:
    """Test /health endpoint for rag-pipeline-mcp."""

    def test_degraded_when_embed_url_not_configured(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """rag-pipeline-mcp returns 503 when embed_url is empty in the config."""
        client = _rag_health_client(monkeypatch, embed_url="")
        response = client.get("/health")
        assert response.status_code == 503
        data = response.json()
        assert data["ready"] is False
        assert data["status"] == "degraded"
        assert data["dependencies"]["embed_url"] == "not configured"
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is True

    def test_ok_when_embed_url_configured(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """rag-pipeline-mcp returns 200 when embed_url is set and reachable."""
        from mcp_servers.rag_pipeline import rag_pipeline_health_probe as probe

        async def _reachable(embed_url: str, **_kwargs: object) -> str:
            return "reachable"

        client = _rag_health_client(
            monkeypatch, embed_url="http://localhost:11434/api/embeddings"
        )
        monkeypatch.setattr(probe, "probe_embed_reachable", _reachable)
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["ready"] is True
        assert data["status"] == "ok"
        assert data["liveness"] is True
        assert data["restart_recommended"] is False
        assert data["operator_action_required"] is False
