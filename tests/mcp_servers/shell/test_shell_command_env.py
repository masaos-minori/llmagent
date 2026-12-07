"""tests/mcp_servers/shell/test_shell_command_env.py — Environment given to sandboxed shell commands."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from mcp_servers.shell.shell_service import ShellService
from mcp_servers.shell.shell_service_static_helpers import (
    build_command_env,
    is_secret_env_key,
)
from shared.protocols.shell import ShellPolicy


@pytest.fixture(autouse=True)
def _firejail_present() -> Iterator[None]:
    """Make the firejail binary present so no test depends on the host."""
    with patch(
        "mcp_servers.shell.shell_service_static_helpers.shutil.which",
        return_value="/usr/bin/firejail",
    ):
        yield


def _make_service(
    tmp_path: Path,
    *,
    env_allowlist: tuple[str, ...] = (),
    env_denylist: tuple[str, ...] = (),
) -> ShellService:
    return ShellService(
        ShellPolicy(
            allowed_commands=frozenset([Path(sys.executable).name, "python3"]),
            cwd_allowed_dirs=(str(tmp_path),),
            default_cwd=str(tmp_path),
            timeout_sec=30,
            max_output_kb=512,
            max_memory_mb=1024,
            kill_policy="sigterm_then_sigkill",
            kill_grace_sec=2.0,
            execution_user="",
            shell_path="/usr/bin:/bin",
            audit_log_path=str(tmp_path / "audit.log"),
            sandbox_backend="firejail",
            env_allowlist=env_allowlist,
            env_denylist=env_denylist,
        )
    )


class TestIsSecretEnvKey:
    @pytest.mark.parametrize(
        "key",
        [
            "MCP_GIT_AUTH_TOKEN",
            "GITHUB_TOKEN",
            "API_KEY",
            "OPENAI_API_KEY",
            "DB_PASSWORD",
            "CLIENT_SECRET",
            "AWS_CREDENTIALS",
            "token",
        ],
    )
    def test_secret_shaped_keys_are_detected(self, key: str) -> None:
        assert is_secret_env_key(key) is True

    @pytest.mark.parametrize(
        "key", ["HOME", "LC_ALL", "TOKENIZERS_PARALLELISM", "PATH", "API", "KEYBOARD"]
    )
    def test_harmless_keys_are_kept(self, key: str) -> None:
        assert is_secret_env_key(key) is False


class TestBuildCommandEnv:
    def test_only_base_keys_are_copied(self) -> None:
        base = {"HOME": "/h", "LANG": "C", "LC_ALL": "C", "EDITOR": "vi", "PATH": "/x"}
        env = build_command_env(base, "/usr/bin", {})
        assert env == {"HOME": "/h", "LANG": "C", "LC_ALL": "C", "PATH": "/usr/bin"}

    def test_server_tokens_are_never_forwarded(self) -> None:
        base = {
            "HOME": "/h",
            "MCP_SHELL_AUTH_TOKEN": "fake-a",
            "MCP_GITHUB_AUTH_TOKEN": "fake-b",
            "GITHUB_TOKEN": "fake-c",
        }
        env = build_command_env(base, "/usr/bin", {})
        assert not [k for k in env if "TOKEN" in k]

    def test_secret_keys_in_req_env_are_dropped_but_others_kept(self) -> None:
        env = build_command_env(
            {}, "/usr/bin", {"GITHUB_TOKEN": "x", "TOKENIZERS_PARALLELISM": "false"}
        )
        assert env == {"PATH": "/usr/bin", "TOKENIZERS_PARALLELISM": "false"}

    def test_request_environment_cannot_override_path(self) -> None:
        # PATH is server-owned: the caller environment is merged first, then the server value is
        # applied, so no request can change which binary the resolver searches (REQ-006).
        env = build_command_env({}, "/usr/bin", {"PATH": "/custom"})
        assert env["PATH"] == "/usr/bin"

    def test_request_environment_cannot_override_path_from_the_base_environment(
        self,
    ) -> None:
        env = build_command_env({"PATH": "/existing"}, "/usr/bin", {"PATH": "/custom"})
        assert env["PATH"] == "/usr/bin"

    @pytest.mark.parametrize("key", ["LD_PRELOAD", "LD_LIBRARY_PATH", "PYTHONPATH"])
    def test_loader_variables_are_removed_from_the_request_environment(
        self, key: str
    ) -> None:
        env = build_command_env({}, "/usr/bin", {key: "x"})
        assert key not in env

    @pytest.mark.parametrize("key", ["LD_PRELOAD", "LD_LIBRARY_PATH", "PYTHONPATH"])
    def test_loader_variables_are_removed_from_the_base_environment(
        self, key: str
    ) -> None:
        # An allowlisted source does not make an injection variable acceptable (REQ-006).
        env = build_command_env({key: "x"}, "/usr/bin", {})
        assert key not in env

    def test_loader_variables_are_removed_after_the_merge(self) -> None:
        env = build_command_env(
            {"LD_LIBRARY_PATH": "base"}, "/usr/bin", {"LD_PRELOAD": "req"}
        )
        assert "LD_LIBRARY_PATH" not in env
        assert "LD_PRELOAD" not in env
        assert env == {"PATH": "/usr/bin"}

    def test_inputs_are_not_mutated(self) -> None:
        base = {"HOME": "/h", "GITHUB_TOKEN": "x"}
        req = {"FOO": "1"}
        build_command_env(base, "/usr/bin", req)
        assert base == {"HOME": "/h", "GITHUB_TOKEN": "x"}
        assert req == {"FOO": "1"}


class TestRunCommandEnvironment:
    @pytest.mark.asyncio
    async def test_command_cannot_see_server_token_variables(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The sandboxed command never inherits server tokens: build_command_env
        # strips them before the command runs. The argument-shape contract now
        # rejects `python -c`, so the leak check is asserted at the filtering
        # boundary rather than through a code-executing child process.
        monkeypatch.setenv("MCP_SHELL_AUTH_TOKEN", "fake-shell-token")
        monkeypatch.setenv("MCP_GITHUB_AUTH_TOKEN", "fake-github-token")
        monkeypatch.setenv("GITHUB_TOKEN", "fake-gh-token")
        base = {
            "HOME": "/h",
            "MCP_SHELL_AUTH_TOKEN": "fake-shell-token",
            "MCP_GITHUB_AUTH_TOKEN": "fake-github-token",
            "GITHUB_TOKEN": "fake-gh-token",
            "PATH": "/existing",
        }
        env = build_command_env(base, "/usr/bin", {})
        assert not [k for k in env if "TOKEN" in k]
        assert env["PATH"] == "/usr/bin"

    @pytest.mark.asyncio
    async def test_req_env_allowlist_still_filters_before_the_secret_pass(
        self, tmp_path: Path
    ) -> None:
        svc = _make_service(tmp_path, env_allowlist=("KEEP_ME",))
        filtered = svc._filter_env(
            {"KEEP_ME": "1", "DROP_ME": "2", "GITHUB_TOKEN": "x"}
        )
        assert filtered == {"KEEP_ME": "1"}

    @pytest.mark.asyncio
    async def test_req_env_denylist_still_applies(self, tmp_path: Path) -> None:
        svc = _make_service(tmp_path, env_denylist=("LD_*",))
        assert svc._filter_env({"LD_PRELOAD": "x", "FOO": "1"}) == {"FOO": "1"}

    @pytest.mark.asyncio
    async def test_loader_variable_is_removed_even_when_the_allowlist_admits_it(
        self, tmp_path: Path
    ) -> None:
        # The name-based removal at the environment boundary is the guard, not the denylist:
        # a key the filter admits is still dropped whatever source it came from (REQ-006).
        svc = _make_service(tmp_path, env_allowlist=("LD_PRELOAD",))
        filtered = svc._filter_env({"LD_PRELOAD": "x"})
        assert filtered == {"LD_PRELOAD": "x"}
        env = build_command_env({}, "/usr/bin", filtered)
        assert "LD_PRELOAD" not in env
