"""tests/mcp_servers/git/test_git_call_tool_validation.py

Wire-level unknown-field coverage for the Git tools (REQ-001, AC-1, AC-2): the request
models `scripts/mcp_servers/git/git_tools.py` registers under the `TOOL_LIST` names reject
an extra key on the wire, and a rejected call reaches neither the dedup ledger nor the
service handler. The model boundary itself is asserted in
`tests/mcp_servers/git/test_git_models.py`; this module proves the wire path that boundary
now enforces.

One case per shape: an unknown top-level field on a read tool and on a write tool, a
mistyped `message` on `git_commit` (the handwritten validator keeps its message because it
runs first, REQ-005), and the `dry_run`-on-`git_pull` case of AC-2.
"""

from __future__ import annotations

import dataclasses
import sqlite3
import uuid
from collections.abc import Iterator
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from mcp_servers import dispatch as dispatch_mod
from mcp_servers.git import git_server
from mcp_servers.git.git_models import GitConfig
from shared.mcp_dedup import DedupStore, DedupStoreConfig

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS, MCP_TEST_TOKEN

EXTRA_VALUE = "12345"
REPO = "/tmp/allowed/repo"


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service`. The boundary refuses a side-effecting call with no client
    bound, so the wire tests need one.
    """
    fixture = build_audit_fixture(service="git")
    previous = dispatch_mod.audit_client()
    dispatch_mod.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch_mod.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A TestClient over the git server with a config that keeps the write tools enabled.

    The rejected calls below answer at the argument boundary, so no repository is opened
    and no path rule needs to be satisfied; the config is set only so the availability gate
    does not answer first.
    """
    monkeypatch.setattr(
        git_server,
        "_cfg",
        GitConfig(
            allowed_repo_paths=["/tmp/allowed"],
            read_only=False,
            auth_token=MCP_TEST_TOKEN,
        ),
    )
    return TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)


class TestGitCallToolUnknownField:
    """A call rejected at the argument boundary: the response names the model and the
    field, never the value, and exactly one audit record carries the rejection."""

    def _post(
        self, client: TestClient, name: str, args: dict[str, Any]
    ) -> dict[str, Any]:
        resp = client.post(
            "/v1/call_tool",
            json={"name": name, "args": args},
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        return cast("dict[str, Any]", resp.json())

    def test_unknown_field_on_read_tool(
        self, client: TestClient, audit: AuditClientFixture
    ) -> None:
        data = self._post(
            client, "git_status", {"repo_path": REPO, "extra_key": EXTRA_VALUE}
        )
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("validation_error: ")
        assert "model GitStatusRequest" in result
        assert "extra_key" in result
        assert EXTRA_VALUE not in result

        call = records(audit)[0]
        assert len(records(audit)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"
        assert call["tool_name"] == "git_status"

    def test_unknown_field_on_write_tool(
        self, client: TestClient, audit: AuditClientFixture
    ) -> None:
        data = self._post(
            client,
            "git_commit",
            {"repo_path": REPO, "message": "fix bug", "extra_key": EXTRA_VALUE},
        )
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("validation_error: ")
        assert "model GitCommitRequest" in result
        assert "extra_key" in result
        assert EXTRA_VALUE not in result

        call = records(audit)[0]
        assert len(records(audit)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_mistyped_message_keeps_the_handwritten_message(
        self, client: TestClient, audit: AuditClientFixture
    ) -> None:
        # The handwritten `git_commit` validator runs before the registered model
        # (`scripts/mcp_servers/tool_validators.py:69-85`), so the pinned text is the
        # handwritten one, not the `model ...: invalid fields:` form (REQ-005).
        data = self._post(client, "git_commit", {"repo_path": REPO, "message": 12345})
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("validation_error: ")
        assert "message must not be blank" in result
        assert "invalid fields" not in result

        call = records(audit)[0]
        assert len(records(audit)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"

    def test_dry_run_on_git_pull_is_rejected(
        self, client: TestClient, audit: AuditClientFixture
    ) -> None:
        # AC-2: `GitPullRequest` declares no `dry_run` field and `git_pull` declares no
        # preview capability, so the argument is an undeclared one, not a preview request.
        data = self._post(
            client,
            "git_pull",
            {"repo_path": REPO, "remote": "origin", "branch": "main", "dry_run": False},
        )
        assert data["is_error"] is True
        result = data["result"]
        assert result.startswith("validation_error: ")
        assert "model GitPullRequest" in result
        assert "invalid fields: dry_run" in result

        call = records(audit)[0]
        assert len(records(audit)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"


class _StandInService:
    """Stand-in for the git service, exposing only get_dispatch_table.

    The handler entry point is the only path that runs a `git` subprocess, so a handler that
    is never awaited proves no subprocess ran for the rejected call.
    """

    def __init__(self, handler: AsyncMock) -> None:
        self.handler = handler
        self._table: dict[str, Any] = {"git_commit": handler}

    def get_dispatch_table(self) -> dict[str, Any]:
        return self._table


class TestRejectedCallOrdering:
    """AC-2: a rejected write call produces no dedup ledger row and no handler execution.

    Dedup reachability is asserted through the isolated store seam, following
    tests/mcp_servers/file/test_call_tool_validation.py. The boundary answers before path
    resolution, so the repository snapshot spy proves no `git` subprocess runs.
    """

    @pytest.fixture()
    def store(
        self, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
    ) -> Iterator[dict[str, Any]]:
        db_path = str(tmp_path / "mcp_dedup.sqlite")
        dedup_store = DedupStore(db_path)
        config = DedupStoreConfig(
            db_path=db_path,
            retention_days=14,
            pending_timeout_minutes=10,
        )
        dispatch_mod._duplicate_cache.clear()
        monkeypatch.setattr(dispatch_mod, "_dedup_store", dedup_store)
        monkeypatch.setattr(dispatch_mod, "_dedup_config", config)
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", False)
        monkeypatch.setattr(dispatch_mod, "_purge_done", False)
        monkeypatch.setattr(
            dispatch_mod,
            "_tool_retry_policies",
            {"git_commit": "same_logical_call_only"},
        )
        handler = AsyncMock(return_value="committed")
        monkeypatch.setattr(git_server, "_service", _StandInService(handler))
        # The snapshot is the first point that opens a repository: reaching it would mean a
        # `git` subprocess ran for a call the boundary refused.
        monkeypatch.setattr(
            git_server,
            "_validate_pre_snapshot_async",
            self._snapshot_spy,
        )
        state = {"store": dedup_store, "db_path": db_path, "handler": handler}
        yield state
        dedup_store.close()
        dispatch_mod._duplicate_cache.clear()

    def _snapshot_spy(self, path: str) -> Any:
        raise AssertionError(
            "the repository is not opened for a call rejected at the argument boundary"
        )

    def _ledger_rows(self, db_path: str) -> list[tuple[str, str]]:
        conn = sqlite3.connect(db_path)
        try:
            return [
                (str(r[0]), str(r[1]))
                for r in conn.execute("SELECT key, args_hash FROM dedup_call_state")
            ]
        finally:
            conn.close()

    def test_rejected_call_reaches_neither_ledger_nor_handler(
        self, client: TestClient, store: dict[str, Any], audit: AuditClientFixture
    ) -> None:
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "git_commit",
                "args": {
                    "repo_path": REPO,
                    "message": "fix bug",
                    "extra_key": EXTRA_VALUE,
                },
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_error"] is True
        assert "model GitCommitRequest" in data["result"]
        assert EXTRA_VALUE not in data["result"]
        assert store["handler"].await_count == 0
        assert self._ledger_rows(store["db_path"]) == []

        call = records(audit)[0]
        assert len(records(audit)) == 1
        assert call["outcome"] == "rejected"
        assert call["error_code"] == "validation_error"
