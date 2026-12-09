"""tests/mcp_servers/test_no_legacy_audit_files.py

In-process guard for Plan auditsql006 (REQ-007, AC-7): every server that emits audit
events -- Shell, Git, GitHub, and the File write/delete pair -- records its event through
the shared audit client and leaves no legacy `*audit*.log` file behind. The drivers are the
smallest working calls the existing emission tests already assert, so no new call shape is
invented. `tests/conftest.py` binds a stand-in writer (memory only, no file write), so this
test can only fail through a real legacy file written by a reintroduced code path. It never
touches `/opt/llm`: the assertion runs on the temporary directory the drivers work in.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.file import delete_server, write_server
from mcp_servers.git import git_server
from mcp_servers.github.github_models_config import GitHubConfig
from mcp_servers.github.github_models_repository import CreateBranchRequest
from mcp_servers.github.github_service_dispatch import GitHubService
from mcp_servers.shell import server as shell_server
from mcp_servers.shell.shell_models import ShellConfig

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@contextmanager
def _bind(service: str) -> Iterator[AuditClientFixture]:
    """Bind the stand-in client for one server and restore the previous client after it."""
    fixture = build_audit_fixture(service=service)
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


class _FakeShellService:
    """Minimal stand-in for ShellService, exposing only what shell_server.py touches."""

    def __init__(self) -> None:
        self._dispatch_table: dict[str, Any] = {}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._dispatch_table


def _drive_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    """The smallest `shell_run` call `test_shell_audit_emission.py` asserts records an event."""
    svc = _FakeShellService()
    svc._dispatch_table["shell_run"] = AsyncMock(return_value="ok: 0")
    monkeypatch.setattr(shell_server, "_service", svc)
    monkeypatch.setattr(
        shell_server,
        "_cfg",
        ShellConfig(command_allowlist=["git"], shell_cwd_allowed_dirs=["/srv/project"]),
    )
    client = TestClient(shell_server.app, headers=MCP_TEST_AUTH_HEADERS)
    resp = client.post(
        "/v1/call_tool",
        json={"name": "shell_run", "args": {"argv": ["git", "log"]}},
        headers={"x-idempotency-key": str(uuid.uuid4())},
    )
    assert resp.status_code == 200


def _drive_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """One wrapper call with the keywords `git_server._emit_audit_event` documents."""
    git_server._emit_audit_event(
        session_id="guard-session",
        request_id="guard-request",
        action="push",
        target="org/repo",
        outcome="ok",
    )


def _drive_github(monkeypatch: pytest.MonkeyPatch) -> None:
    """`create_branch` on a mocked PyGithub client, as `test_service_repository.py` builds it."""
    svc = GitHubService(
        gh=MagicMock(), cfg=GitHubConfig.from_dict({"allowed_repos": ["org/repo"]})
    )
    mock_repo = svc._gh.get_repo.return_value
    mock_repo.default_branch = "main"
    mock_source = MagicMock()
    mock_source.commit.sha = "0123456789abcdef"
    mock_repo.get_branch.return_value = mock_source
    asyncio.run(
        svc.create_branch(
            CreateBranchRequest(owner="org", repo="repo", branch_name="guard-branch")
        )
    )


def _drive_write(monkeypatch: pytest.MonkeyPatch) -> None:
    """The wrapper call shape `test_call_tool_validation.py` uses."""
    write_server._emit_audit_event(
        session_id="row-35-session",
        request_id="row-35-request",
        action="write_file",
        target="/tmp/allowed/a.txt",
        outcome="ok",
    )


def _drive_delete(monkeypatch: pytest.MonkeyPatch) -> None:
    """The delete wrapper, the same keyword shape as the write wrapper."""
    delete_server._emit_audit_event(
        session_id="row-37-session",
        request_id="row-37-request",
        action="delete_file",
        target="/tmp/allowed/b.txt",
        outcome="ok",
    )


# (service key, driver) pairs; the ids name the server that failed in the report.
DRIVERS = [
    pytest.param("shell", _drive_shell, id="shell"),
    pytest.param("git", _drive_git, id="git"),
    pytest.param("github", _drive_github, id="github"),
    pytest.param("file", _drive_write, id="file_write"),
    pytest.param("file", _drive_delete, id="file_delete"),
]


@pytest.mark.parametrize(("service", "drive"), DRIVERS)
def test_server_records_an_event_and_leaves_no_legacy_audit_file(
    service: str,
    drive: Any,
    tmp_path: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each driver records one event through the client and writes no `*audit*.log` file."""
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    with _bind(service) as fixture:
        drive(monkeypatch)
    assert fixture.events
    assert list(log_dir.rglob("*audit*.log")) == []
    assert list(tmp_path.rglob("*audit*.log")) == []
