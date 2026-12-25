"""tests/mcp_servers/github/test_github_server_auth.py

Bearer authentication and fail-closed startup of github-mcp (REQ-003, REQ-004, REQ-006).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from mcp_servers.github.github_models_config import DEFAULT_PER_PAGE, GitHubConfig

from tests.mcp_servers._server_auth_contract import (
    assert_non_empty_token_imports,
    assert_requests_require_the_token,
    assert_unset_variable_fails_fast,
    run_python_with_token,
)

_REPO = Path(__file__).resolve().parents[3]
_MODULE = "mcp_servers.github.github_server"
_ENV_VAR = "MCP_GITHUB_AUTH_TOKEN"
_TOKEN = "unit-test-token"


class TestRealAppAuthentication:
    def test_requests_require_the_token(self) -> None:
        assert_requests_require_the_token(_MODULE, _ENV_VAR, _TOKEN)


class TestFailClosedStartup:
    def test_empty_token_refuses_to_start(self) -> None:
        proc = run_python_with_token(
            ["-c", f"import {_MODULE}"], env_var=_ENV_VAR, token=""
        )
        assert proc.returncode != 0
        assert "RuntimeError" in proc.stderr
        assert "github-mcp: auth_token is empty" in proc.stderr

    def test_unset_variable_fails_fast(self) -> None:
        assert_unset_variable_fails_fast(_MODULE, _ENV_VAR)

    def test_non_empty_token_imports(self) -> None:
        assert_non_empty_token_imports(_MODULE, _ENV_VAR, _TOKEN)


class TestGitHubConfigAuthToken:
    def test_default_is_empty(self) -> None:
        assert GitHubConfig.from_dict({}).auth_token == ""

    def test_env_reference_is_resolved(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(_ENV_VAR, "abc")
        cfg = GitHubConfig.from_dict({"auth_token": "${ENV:" + _ENV_VAR + "}"})
        assert cfg.auth_token == "abc"

    def test_unset_reference_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(_ENV_VAR, raising=False)
        with pytest.raises(ValueError):
            GitHubConfig.from_dict({"auth_token": "${ENV:" + _ENV_VAR + "}"})

    def test_shipped_toml_uses_the_agent_variable(self) -> None:
        text = (_REPO / "config" / "github_mcp_server.toml").read_text(encoding="utf-8")
        assert tomllib.loads(text)["auth_token"] == "${ENV:" + _ENV_VAR + "}"
        agent = (_REPO / "config" / "agent.toml").read_text(encoding="utf-8")
        assert "${ENV:" + _ENV_VAR + "}" in agent


class TestGitHubConfigFromDictTypeValidation:
    def test_missing_keys_return_defaults(self) -> None:
        cfg = GitHubConfig.from_dict({})
        assert cfg.allowed_repos == []
        assert cfg.path_denylist == []
        assert cfg.protected_branches == []
        assert cfg.max_file_size_kb == 0
        assert cfg.default_per_page == DEFAULT_PER_PAGE
        assert cfg.max_per_page == 100
        assert cfg.allow_global_search is False
        assert cfg.max_file_read_size_kb == 0

    def test_zero_max_file_read_size_is_accepted_as_unlimited(self) -> None:
        """`0` is a value meaning unlimited, not a rejection (AC-4, AC-6)."""
        cfg = GitHubConfig.from_dict({"max_file_read_size_kb": 0})
        assert cfg.max_file_read_size_kb == 0

    def test_non_boolean_allow_global_search_raises(self) -> None:
        with pytest.raises(ValueError):
            GitHubConfig.from_dict({"allow_global_search": "true"})

    @pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
    def test_invalid_max_file_read_size_kb_raises(self, value: float) -> None:
        with pytest.raises(ValueError):
            GitHubConfig.from_dict({"max_file_read_size_kb": value})

    def test_wrong_type_max_file_size_kb_raises(self) -> None:
        with pytest.raises(ValueError):
            GitHubConfig.from_dict({"max_file_size_kb": "not-an-int"})

    def test_wrong_type_allowed_repos_raises(self) -> None:
        with pytest.raises(ValueError):
            GitHubConfig.from_dict({"allowed_repos": "o/r"})
