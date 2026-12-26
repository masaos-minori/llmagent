"""tests/mcp_servers/git/test_git_rejection_rendering.py

A guard rejection is answered as `<code>: <detail>`, audited with the same code, and leaves
no pending dedup row.

Source: issues/done/20261226-010724_gitreject001_render-git-pipeline-rejections.md
(REQ-001, REQ-002).
"""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import git
import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch
from mcp_servers.git import git_server
from mcp_servers.git.errors import GitPolicyError, Rejection
from mcp_servers.git.git_models import GitConfig
from mcp_servers.git.git_ref_validation import require_ok
from mcp_servers.git.git_service import build_service
from shared.mcp_dedup import DedupStore, DedupStoreConfig

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS

pytestmark = pytest.mark.contract


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    fixture = build_audit_fixture(service="git")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


@pytest.fixture
def ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A durable dedup store, so the row of a rejected call can be read back."""
    db_path = tmp_path / "mcp_dedup.sqlite"
    store = DedupStore(str(db_path))
    config = DedupStoreConfig(
        db_path=str(db_path),
        retention_days=14,
        pending_timeout_minutes=10,
        lease_seconds=30,
        max_attempts=3,
    )
    monkeypatch.setattr(dispatch, "_dedup_store", store)
    monkeypatch.setattr(dispatch, "_dedup_config", config)
    monkeypatch.setattr(dispatch, "_dedup_disabled", False)
    try:
        yield db_path
    finally:
        store.close()


@pytest.fixture
def repo(tmp_path: Path) -> git.Repo:
    repo = git.Repo.init(str(tmp_path / "repo"), initial_branch="main")
    with repo.config_writer() as config:
        config.set_value("user", "name", "tester")
        config.set_value("user", "email", "tester@example.com")
    readme = tmp_path / "repo" / "README.md"
    readme.write_text("# test")
    repo.index.add([str(readme)])
    repo.index.commit("initial")
    (tmp_path / "repo" / "new.txt").write_text("new")
    return repo


@pytest.fixture
def client(repo: git.Repo, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    cfg = GitConfig(
        allowed_repo_paths=[str(Path(repo.working_dir).parent.resolve())],
        read_only=False,
        protected_branches=["main"],
    )
    monkeypatch.setattr(git_server, "_cfg", cfg)
    monkeypatch.setattr(git_server, "_service", build_service(cfg))
    return TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("git_add", {"paths": ["new.txt"]}),
        ("git_commit", {"message": "change"}),
    ],
)
def test_a_pipeline_rejection_is_rendered_and_audited_by_code(
    client: TestClient,
    repo: git.Repo,
    audit: AuditClientFixture,
    ledger: Path,
    tool: str,
    args: dict[str, object],
) -> None:
    response = client.post(
        "/v1/call_tool",
        json={"name": tool, "args": {"repo_path": repo.working_dir, **args}},
        headers={"X-Idempotency-Key": uuid.uuid4().hex},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["is_error"] is True
    assert body["result"] == "protected_branch_denied: 'main' is a protected branch"
    (event,) = audit.events
    assert (event.outcome, event.error_code) == ("rejected", "protected_branch_denied")
    conn = sqlite3.connect(ledger)
    try:
        rows = list(conn.execute("SELECT status, result_code FROM dedup_call_state"))
    finally:
        conn.close()
    assert rows == [("failed", "validation_error")]


async def test_a_require_ok_rejection_closes_the_row_as_validation_error(
    ledger: Path,
) -> None:
    async def handler(_args: dict[str, object]) -> str:
        require_ok((False, Rejection("refspec_not_allowed", "refspec form")))
        return ""

    context = dispatch.ExecutionContext(
        request_id="",
        session_id="",
        idempotency_key="key-require-ok",
        execution_mode="applied",
    )
    with pytest.raises(GitPolicyError):
        await dispatch.dispatch_tool(
            {"git_add": handler}, "git_add", {}, context=context
        )

    conn = sqlite3.connect(ledger)
    try:
        rows = list(conn.execute("SELECT status, result_code FROM dedup_call_state"))
    finally:
        conn.close()
    assert rows == [("failed", "validation_error")]


async def test_a_read_only_rejection_from_the_service_is_typed(
    repo: git.Repo,
) -> None:
    service = build_service(
        GitConfig(allowed_repo_paths=[str(Path(repo.working_dir).parent.resolve())])
    )

    with pytest.raises(GitPolicyError) as excinfo:
        await service._run_tool(
            "git_add", cast("str", repo.working_dir), lambda _r, _s: ""
        )

    assert excinfo.value.code == "read_only_denied"
