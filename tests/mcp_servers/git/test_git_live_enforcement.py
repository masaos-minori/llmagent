"""tests/mcp_servers/git/test_git_live_enforcement.py

Protected-branch enforcement and the written audit record on the running path: POST /v1/call_tool with the service built by
build_service() from a GitConfig, a real repository, and no mocked snapshot or pipeline.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import git
import orjson
import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.git import git_server
from mcp_servers.git.git_models import GitConfig
from mcp_servers.git.git_service import build_service

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """Capture the records the call boundary appends, off the real writer."""
    fixture = build_audit_fixture(service="git")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture()
def repo(tmp_path: Path) -> git.Repo:
    """A repository on `main` with one commit, a `dev` branch, and one unstaged file."""
    repo = git.Repo.init(str(tmp_path / "repo"), initial_branch="main")
    with repo.config_writer() as config:
        config.set_value("user", "name", "tester")
        config.set_value("user", "email", "tester@example.com")
    readme = tmp_path / "repo" / "README.md"
    readme.write_text("# test")
    repo.index.add([str(readme)])
    repo.index.commit("initial")
    repo.create_head("dev")
    (tmp_path / "repo" / "new.txt").write_text("new")
    return repo


@pytest.fixture()
def client(repo: git.Repo, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """The git app wired the way startup wires it, over `repo` with `main` protected."""
    cfg = GitConfig(
        allowed_repo_paths=[str(Path(repo.working_dir).parent.resolve())],
        read_only=False,
        protected_branches=["main"],
    )
    monkeypatch.setattr(git_server, "_cfg", cfg)
    monkeypatch.setattr(git_server, "_service", build_service(cfg))
    return TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)


def _call(client: TestClient, name: str, args: dict[str, object]) -> dict[str, object]:
    response = client.post(
        "/v1/call_tool",
        json={"name": name, "args": args},
        headers={"X-Idempotency-Key": uuid.uuid4().hex},
    )
    assert response.status_code == 200, response.text
    return cast("dict[str, object]", response.json())


def test_startup_service_holds_the_configured_protected_branches() -> None:
    assert git_server._service._protected_branches == list(
        git_server._cfg.protected_branches
    )


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("git_add", {"paths": ["new.txt"]}),
        ("git_commit", {"message": "change"}),
    ],
)
def test_write_on_protected_head_is_denied(
    client: TestClient, repo: git.Repo, tool: str, args: dict[str, object]
) -> None:
    head_before = repo.head.commit.hexsha

    body = _call(client, tool, {"repo_path": repo.working_dir, **args})

    assert body["is_error"] is True
    assert "protected_branch_denied" in str(body["result"])
    assert repo.head.commit.hexsha == head_before
    assert "new.txt" in repo.untracked_files


@pytest.mark.parametrize("tool", ["git_checkout", "git_pull", "git_push"])
def test_protected_destination_is_denied(
    client: TestClient, repo: git.Repo, tool: str
) -> None:
    repo.heads["dev"].checkout()

    body = _call(client, tool, {"repo_path": repo.working_dir, "branch": "main"})

    assert body["is_error"] is True
    assert "protected_branch_denied" in str(body["result"])
    assert repo.active_branch.name == "dev"


class TestAuditLogVerification:
    """ADR-012 INV-07 and INV-10, read from the record the call boundary appends."""

    @staticmethod
    def _record(
        client: TestClient, repo: git.Repo, audit: AuditClientFixture
    ) -> tuple[str, dict[str, object]]:
        repo.heads["dev"].checkout()
        body = _call(
            client, "git_add", {"repo_path": repo.working_dir, "paths": ["new.txt"]}
        )
        assert body["is_error"] is False, body
        (event,) = audit.events
        return event.target_id, event.details_json

    def test_audit_record_includes_repo_identity(
        self, client: TestClient, repo: git.Repo, audit: AuditClientFixture
    ) -> None:
        target, details = self._record(client, repo, audit)

        assert target == "repo"
        assert details["canonical_target"] == "repo"

    def test_audit_record_has_pre_condition(
        self, client: TestClient, repo: git.Repo, audit: AuditClientFixture
    ) -> None:
        _, details = self._record(client, repo, audit)

        assert orjson.loads(str(details["pre_condition"])) == {
            "path": "repo",
            "is_dirty": True,
            "head_type": "branch",
            "active_branch": "dev",
            "untracked_file_count": 1,
            "protected_branch": False,
            "ref_valid": True,
        }

    def test_audit_record_has_post_condition(
        self, client: TestClient, repo: git.Repo, audit: AuditClientFixture
    ) -> None:
        _, details = self._record(client, repo, audit)

        assert orjson.loads(str(details["post_condition"])) == {
            "path": "repo",
            "is_dirty": True,
            "head_type": "branch",
            "active_branch": "dev",
            "untracked_file_count": 0,
            "protected_branch": False,
            "ref_valid": True,
        }
