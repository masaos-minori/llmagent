"""tests/mcp_servers/shell/test_shell_server_auth.py

Bearer authentication and fail-closed startup of shell-mcp.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from mcp_servers.shell.shell_models import ShellConfig

from tests.mcp_servers._server_auth_contract import (
    assert_non_empty_token_imports,
    assert_requests_require_the_token,
    assert_unset_variable_fails_fast,
    run_python_with_token,
)

_REPO = Path(__file__).resolve().parents[3]
_MODULE = "mcp_servers.shell.shell_server"
_ENV_VAR = "MCP_SHELL_AUTH_TOKEN"
_TOKEN = "unit-test-token"

pytestmark = pytest.mark.usefixtures("firejail_on_path")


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
        assert "shell-mcp: auth_token is empty" in proc.stderr

    def test_unset_variable_fails_fast(self) -> None:
        assert_unset_variable_fails_fast(_MODULE, _ENV_VAR)

    def test_non_empty_token_imports(self) -> None:
        assert_non_empty_token_imports(_MODULE, _ENV_VAR, _TOKEN)


class TestShellConfigAuthToken:
    def test_default_is_empty(self) -> None:
        assert ShellConfig.from_dict({}).auth_token == ""

    def test_env_reference_is_resolved(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(_ENV_VAR, "abc")
        cfg = ShellConfig.from_dict({"auth_token": "${ENV:" + _ENV_VAR + "}"})
        assert cfg.auth_token == "abc"

    def test_unset_reference_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(_ENV_VAR, raising=False)
        with pytest.raises(ValueError):
            ShellConfig.from_dict({"auth_token": "${ENV:" + _ENV_VAR + "}"})

    def test_shipped_toml_uses_the_agent_variable(self) -> None:
        text = (_REPO / "config" / "shell_mcp_server.toml").read_text(encoding="utf-8")
        assert tomllib.loads(text)["auth_token"] == "${ENV:" + _ENV_VAR + "}"
        agent = (_REPO / "config" / "agent.toml").read_text(encoding="utf-8")
        assert "${ENV:" + _ENV_VAR + "}" in agent
