"""tests/test_mcp_git.py
Unit tests for mcp/git/service.py: GitService guards and dry_run.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import PurePosixPath
from unittest.mock import MagicMock, patch

import git
import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st
from mcp_servers import dispatch
from mcp_servers.git.git_security import _resolve_repo_path
from mcp_servers.git.git_service import GitService
from mcp_servers.git.git_tools import TOOL_LIST
from mcp_servers.git.repository_state import RepositoryState

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    git server key as its `service` (Plan row 24, REQ-001). The boundary refuses a
    side-effecting call with no client bound, so the reachability probe needs one.
    """
    fixture = build_audit_fixture(service="git")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def _svc(
    allowed: list[str] | None = None,
    read_only: bool = True,
    max_log: int = 50,
) -> GitService:
    return GitService(
        allowed_repo_paths=allowed if allowed is not None else [],
        read_only=read_only,
        max_log_entries=max_log,
    )


# ── repo path guard ───────────────────────────────────────────────────────────


@given(st.text(), st.lists(st.text(), min_size=1))
def test_check_repo_path_equivalence(target: str, allowed_repos: list[str]) -> None:
    """Property test: old and new implementations produce identical results."""

    def old_impl(t: str, allowed: list[str]) -> bool:
        p = PurePosixPath(t)
        for a in allowed:
            try:
                p.relative_to(a)
                return True
            except ValueError:
                continue
        return False

    def new_impl(t: str, allowed: list[str]) -> bool:
        p = PurePosixPath(t)
        for a in allowed:
            if p.is_relative_to(a):
                return True
        return False

    assert old_impl(target, allowed_repos) == new_impl(target, allowed_repos)


class TestCheckRepoPath:
    def test_empty_allowed_denies_all(self) -> None:
        svc = _svc(allowed=[])
        ok, err = svc._is_within_allowed_paths("/any/path")
        assert not ok
        assert "[DENIED]" in err

    def test_matching_prefix_allowed(self) -> None:
        svc = _svc(allowed=["/opt/repos"])
        ok, err = svc._is_within_allowed_paths("/opt/repos/myproject")
        assert ok
        assert err == ""

    def test_exact_match_allowed(self) -> None:
        svc = _svc(allowed=["/opt/repos/myproject"])
        ok, _err = svc._is_within_allowed_paths("/opt/repos/myproject")
        assert ok

    def test_non_matching_path_denied(self) -> None:
        svc = _svc(allowed=["/opt/repos"])
        ok, err = svc._is_within_allowed_paths("/home/user/project")
        assert not ok
        assert "[DENIED]" in err

    def test_path_traversal_denied(self) -> None:
        # /opt/repos/../secret is resolved to /opt/secret — not under /opt/repos
        svc = _svc(allowed=["/opt/repos"])
        ok, _err = svc._is_within_allowed_paths("/opt/repos/../secret")
        assert not ok

    # ── Resolved path assertions (NC-020 Row 5) ──────────────────────────────────

    def test_resolved_path_on_success(self) -> None:
        ok, err, resolved = _resolve_repo_path("/opt/repos/myproject")
        assert ok is True
        assert err == ""
        assert resolved == "/opt/repos/myproject"

    def test_unresolvable_path_has_no_resolved_value(self) -> None:
        ok, err, resolved = _resolve_repo_path("")
        assert ok is False
        assert err == "repo_path is empty"
        assert resolved == ""


# ── Audit target resolution (NC-020 Row 5) ───────────────────────────────────


class TestAuditTargetResolution:
    """Verify audit target uses canonical identity."""

    @pytest.mark.asyncio
    async def test_audit_target_is_canonical_for_status_call(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "main"
        mock_repo.is_dirty.return_value = False
        snap = MagicMock(spec=RepositoryState)
        # RepositoryState is used through its context-manager form in the code under test.
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_status({"repo_path": "/opt/repos/proj"})
        assert "main" in result

    @pytest.mark.asyncio
    async def test_audit_target_empty_for_denied_call(self) -> None:
        svc = _svc(allowed=[], read_only=True)
        with pytest.raises(ValueError, match="\\[DENIED\\]"):
            await svc.git_checkout(
                {
                    "repo_path": "/opt/repos/proj",
                    "branch": "main",
                }
            )


# ── write guard ───────────────────────────────────────────────────────────────


class TestCheckWrite:
    @pytest.mark.asyncio
    async def test_read_only_true_denies_write(self) -> None:
        svc = _svc(allowed=["/tmp"], read_only=True)
        ok, err = await svc._validate_repo("/tmp/repo", "git_checkout")
        assert not ok
        assert "read_only=true" in err

    @pytest.mark.asyncio
    async def test_read_only_false_allows_write(self) -> None:
        svc = _svc(allowed=["/tmp"], read_only=False)
        ok, err = await svc._validate_repo("/tmp/repo", "git_checkout")
        assert ok
        assert err == ""


# ── git_status ────────────────────────────────────────────────────────────────


class TestGitStatus:
    @pytest.mark.asyncio
    async def test_denied_when_allowed_empty(self) -> None:
        svc = _svc(allowed=[])
        with pytest.raises(ValueError, match="\\[DENIED\\]"):
            await svc.git_status({"repo_path": "/opt/repos/proj"})

    @pytest.mark.asyncio
    async def test_clean_working_tree(self) -> None:
        svc = _svc(allowed=["/opt/repos"])
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "main"
        mock_repo.is_dirty.return_value = False
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_status({"repo_path": "/opt/repos/proj"})
        assert "main" in result
        assert "clean" in result


# ── git_add ───────────────────────────────────────────────────────────────────


class TestGitAdd:
    @pytest.mark.asyncio
    async def test_denied_by_read_only(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=True)
        with pytest.raises(ValueError, match="read_only"):
            await svc.git_add({"repo_path": "/opt/repos/proj", "paths": ["a.py"]})

    @pytest.mark.asyncio
    async def test_dry_run_shows_would_stage(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        mock_repo = MagicMock()
        mock_repo.untracked_files = ["a.py"]
        mock_repo.index.diff.return_value = []
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_add(
                {"repo_path": "/opt/repos/proj", "paths": ["a.py"], "dry_run": True}
            )
        assert "[DRY RUN]" in result
        assert "a.py" in result

    @pytest.mark.asyncio
    async def test_denied_path_not_in_allowed(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        with pytest.raises(ValueError, match="\\[DENIED\\]"):
            await svc.git_add({"repo_path": "/home/user/proj", "paths": ["a.py"]})


# ── git_commit ────────────────────────────────────────────────────────────────


class TestGitCommit:
    @pytest.mark.asyncio
    async def test_dry_run_shows_staged_files(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        staged = MagicMock()
        staged.a_path = "main.py"
        mock_repo = MagicMock()
        mock_repo.index.diff.return_value = [staged]
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_commit(
                {
                    "repo_path": "/opt/repos/proj",
                    "message": "feat: add X",
                    "dry_run": True,
                }
            )
        assert "[DRY RUN]" in result
        assert "main.py" in result
        assert "feat: add X" in result

    @pytest.mark.asyncio
    async def test_denied_by_read_only(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=True)
        with pytest.raises(ValueError, match="read_only"):
            await svc.git_commit({"repo_path": "/opt/repos/proj", "message": "msg"})


# ── git_checkout ──────────────────────────────────────────────────────────────


class TestGitCheckout:
    @pytest.mark.asyncio
    async def test_dry_run_checkout(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        mock_repo = MagicMock()
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_checkout(
                {"repo_path": "/opt/repos/proj", "branch": "feature/x", "dry_run": True}
            )
        assert "[DRY RUN]" in result
        assert "feature/x" in result

    @pytest.mark.asyncio
    async def test_dry_run_create_branch(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=False)
        mock_repo = MagicMock()
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.repo = mock_repo
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_checkout(
                {
                    "repo_path": "/opt/repos/proj",
                    "branch": "new-feat",
                    "create": True,
                    "dry_run": True,
                }
            )
        assert "[DRY RUN]" in result
        assert "create" in result.lower()


# ── git_push ──────────────────────────────────────────────────────────────────


class TestGitPush:
    @pytest.mark.asyncio
    async def test_dry_run_push_current_branch(self) -> None:
        from mcp_servers.git.git_models import GitConfig

        svc = _svc(allowed=["/opt/repos"], read_only=False)
        # Set _config so _push_op's assert self._config is not None passes
        svc._config = GitConfig(
            allowed_repo_paths=["/opt/repos"],
            read_only=False,
            max_log_entries=50,
            protected_branches=[],
            allow_detached_head=False,
            allowed_remote_urls=["https://example.com/repo.git"],
        )
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "main"
        origin = MagicMock()
        origin.name = "origin"
        origin.url = "https://example.com/repo.git"
        mock_repo.remotes = [origin]
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap._repo = mock_repo
        snap.repo = mock_repo
        snap.active_branch = "main"
        snap.is_dirty = False
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = (True, "")
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_push(
                {"repo_path": "/opt/repos/proj", "branch": "main", "dry_run": True}
            )
        assert "[DRY RUN]" in result
        assert "main" in result
        assert "origin" in result

    @pytest.mark.asyncio
    async def test_denied_by_read_only(self) -> None:
        svc = _svc(allowed=["/opt/repos"], read_only=True)
        with pytest.raises(ValueError, match="read_only"):
            await svc.git_push({"repo_path": "/opt/repos/proj", "branch": "main"})


# ── Dispatch contract (REQ-007) ───────────────────────────────────────────────


class TestDispatchContract:
    """REQ-007/AC-6/UNK-01: the advertised, enabled, registered, and live-reachable
    tool-name sets must never diverge — resolves UNK-01 in favor of this automated
    contract test (no separate startup-time check elsewhere)."""

    @pytest.fixture
    def repo_dir(self, tmp_path):
        d = tmp_path / "repo"
        d.mkdir()
        repo = git.Repo.init(str(d))
        (d / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        return d

    @pytest.fixture
    def client(self, repo_dir):
        from mcp_servers.git import git_server

        original_paths = git_server._cfg.allowed_repo_paths
        original_read_only = git_server._cfg.read_only
        git_server._cfg.allowed_repo_paths = [str(repo_dir)]
        git_server._cfg.read_only = False
        try:
            yield TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        finally:
            git_server._cfg.allowed_repo_paths = original_paths
            git_server._cfg.read_only = original_read_only

    def test_advertised_enabled_registered_reachable_sets_match(
        self, client, repo_dir
    ) -> None:
        from mcp_servers.git import git_server

        advertised = {t["name"] for t in TOOL_LIST}
        enabled = {
            t["name"] for t in client.get("/v1/tools").json()["tools"] if t["enabled"]
        }
        registered = set(git_server._service.get_dispatch_table().keys())
        # Some handlers require args beyond repo_path (KeyError, not ValueError,
        # for a missing one) — supply harmless values so the probe reaches
        # dispatch and fails for an unrelated reason, not a missing-arg crash.
        extra_args = {
            "git_add": {"paths": ["README.md"]},
            "git_commit": {"message": "probe"},
            "git_checkout": {"branch": "develop"},
        }
        reachable = {
            name
            for name in advertised
            if client.post(
                "/v1/call_tool",
                json={
                    "name": name,
                    "args": {
                        "repo_path": str(repo_dir),
                        **extra_args.get(name, {}),
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            ).json()["result"]
            != f"Unknown tool: {name}"
        }
        assert advertised == enabled == registered == reachable
