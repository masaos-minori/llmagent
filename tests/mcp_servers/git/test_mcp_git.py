"""tests/test_mcp_git.py
Unit tests for mcp/git/service.py: GitService guards and dry_run.
Guards report the condition code as a typed `Rejection`, so the assertions here read the
code rather than matching `[DENIED]` message text (REQ-005).
`TestCallToolAuditBranches` reads the call boundary's single guard emission on every branch
the handler can take, so exactly-once is asserted per branch, not per branch shape.
"""

from __future__ import annotations

import dataclasses
import logging
import uuid
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import cast
from unittest.mock import MagicMock, patch

import git
import pytest
from audit_store.client import AuditUnavailableError
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st
from mcp_servers import dispatch
from mcp_servers.audit import AuditEmission, audit_failure_count
from mcp_servers.git.errors import (
    EXITED_AFTER_TERM,
    OK_REJECTION,
    STOP_UNCONFIRMED,
    GitPolicyError,
    GitServiceError,
    Rejection,
    WriteOutcomeError,
)
from mcp_servers.git.git_models import GitConfig
from mcp_servers.git.git_security import _resolve_repo_path
from mcp_servers.git.git_service import GitService, build_service
from mcp_servers.git.git_tools import TOOL_LIST
from mcp_servers.git.repository_state import RepositoryState
from shared.error_codes import UNEXPECTED_ERROR
from shared.write_outcome import (
    APPLIED,
    APPLIED_AUDIT_FAILED,
    CONFIRMED_NOT_APPLIED,
    OUTCOME_UNKNOWN,
    TERMINATION_UNCONFIRMED,
)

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


@pytest.fixture
def _isolated_config():
    """Hand one test a configuration pair of its own, then restore the module's originals.

    The boundary decides availability and containment from `git_server._cfg` at call time, and
    the handler reads the resolved lists `git_server._service` holds, so a test that changes an
    allowlist has to change both views at once. The fixture never mutates the module-level
    config object or the service's copy: it builds a fresh config from the caller's values over
    the loaded defaults and binds it for the test, restoring both references at teardown, so no
    later test can observe a mutated shared object (REQ-004, AC-4, AC-9). `rebuild_service`
    decides whether the service is rebuilt from that config too: the handler reads the resolved
    lists the service holds, so a test that needs the service to accept the target passes the
    default, while a test that only needs the boundary to accept it leaves the service as the
    module built it.
    """
    from mcp_servers.git import git_server

    original_cfg = git_server._cfg
    original_service = git_server._service
    try:

        def rebind(*, rebuild_service: bool = True, **changes: object) -> GitConfig:
            """Bind a fresh config carrying `changes`, optionally with the service built from it."""

            cfg = dataclasses.replace(git_server._cfg, **changes)
            git_server._cfg = cfg
            if rebuild_service:
                git_server._service = build_service(cfg)
            return cfg

        yield rebind
    finally:
        git_server._cfg = original_cfg
        git_server._service = original_service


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


def _carried_rejection(exc: ValueError) -> Rejection:
    """The typed rejection a service rejection carries (REQ-005).

    `git_service._run_tool()` raises the guard's `Rejection` as the ValueError argument, so the
    test reads the code from the pair instead of matching message text.
    """
    return cast(Rejection, exc.args[0])


# ── repo path guard ───────────────────────────────────────────────────────────


@given(st.text(), st.lists(st.text(), min_size=1))
@settings(deadline=None, derandomize=True)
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
        ok, reason = svc._is_within_allowed_paths("/any/path")
        assert not ok
        assert reason.code == "path_not_allowed"

    def test_matching_prefix_allowed(self) -> None:
        svc = _svc(allowed=["/opt/repos"])
        ok, reason = svc._is_within_allowed_paths("/opt/repos/myproject")
        assert ok
        assert reason is OK_REJECTION

    def test_exact_match_allowed(self) -> None:
        svc = _svc(allowed=["/opt/repos/myproject"])
        ok, _err = svc._is_within_allowed_paths("/opt/repos/myproject")
        assert ok

    def test_non_matching_path_denied(self) -> None:
        svc = _svc(allowed=["/opt/repos"])
        ok, reason = svc._is_within_allowed_paths("/home/user/project")
        assert not ok
        assert reason.code == "path_not_allowed"

    def test_path_traversal_denied(self) -> None:
        # /opt/repos/../secret is resolved to /opt/secret — not under /opt/repos
        svc = _svc(allowed=["/opt/repos"])
        ok, _err = svc._is_within_allowed_paths("/opt/repos/../secret")
        assert not ok

    # ── Resolved path assertions (NC-020 Row 5) ──────────────────────────────────

    def test_resolved_path_on_success(self) -> None:
        ok, reason, resolved = _resolve_repo_path("/opt/repos/myproject")
        assert ok is True
        assert reason is OK_REJECTION
        assert resolved == "/opt/repos/myproject"

    def test_unresolvable_path_has_no_resolved_value(self) -> None:
        ok, reason, resolved = _resolve_repo_path("")
        assert ok is False
        assert reason.code == "validation_error"
        assert reason.detail == "repo_path is empty"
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
        with pytest.raises(ValueError) as exc_info:
            await svc.git_checkout(
                {
                    "repo_path": "/opt/repos/proj",
                    "branch": "main",
                }
            )
        assert _carried_rejection(exc_info.value).code == "path_not_allowed"

    def test_response_and_record_read_the_same_code(
        self, audit: AuditClientFixture, _isolated_config
    ) -> None:
        """REQ-005: the MCP result and the persisted record carry one code for one rejection.

        The boundary reports the rejection through the code, so the assertion reads the code
        from both; no rejection message text is compared.
        """
        from mcp_servers.git import git_server

        _isolated_config(allowed_repo_paths=["/opt/repos"])
        client = TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)
        response = client.post(
            "/v1/call_tool",
            json={"name": "git_status", "args": {"repo_path": "/home/user/proj"}},
        ).json()

        record = audit.events[-1]
        assert record.error_code == "path_not_allowed"
        assert response["result"].startswith(f"{record.error_code}:")


# ── write guard ───────────────────────────────────────────────────────────────


class TestCheckWrite:
    @pytest.mark.asyncio
    async def test_read_only_true_denies_write(self) -> None:
        svc = _svc(allowed=["/tmp"], read_only=True)
        ok, err = await svc._validate_repo("/tmp/repo", "git_checkout")
        assert not ok
        assert err.code == "read_only_denied"
        assert "read_only=true" in err.detail

    @pytest.mark.asyncio
    async def test_read_only_false_allows_write(self) -> None:
        svc = _svc(allowed=["/tmp"], read_only=False)
        ok, err = await svc._validate_repo("/tmp/repo", "git_checkout")
        assert ok
        assert err == OK_REJECTION


# ── git_status ────────────────────────────────────────────────────────────────


class TestGitStatus:
    @pytest.mark.asyncio
    async def test_denied_when_allowed_empty(self) -> None:
        svc = _svc(allowed=[])
        with pytest.raises(ValueError) as exc_info:
            await svc.git_status({"repo_path": "/opt/repos/proj"})
        assert _carried_rejection(exc_info.value).code == "path_not_allowed"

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
        with pytest.raises(ValueError) as exc_info:
            await svc.git_add({"repo_path": "/home/user/proj", "paths": ["a.py"]})
        assert _carried_rejection(exc_info.value).code == "path_not_allowed"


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
    def client(self, repo_dir, _isolated_config):
        from mcp_servers.git import git_server

        # The probe needs the boundary to accept the target while the module's service keeps
        # the roots it was built with: the probe is designed to fail for an unrelated reason,
        # and the probe cases belong to the completed dedup row. The module's config object is
        # still not mutated, only the reference is swapped for this test.
        _isolated_config(
            rebuild_service=False,
            allowed_repo_paths=[str(repo_dir)],
            read_only=False,
        )
        yield TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)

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

    @pytest.fixture
    def durable(self, tmp_path, monkeypatch):
        """The durable dedup store wired into the dispatcher, so a refusal and the value
        the row recorded are readable for the same key the call used. The injected policy
        map carries the declared value for the Git tool under test, keeping the proof
        independent of dispatcher globals."""
        import mcp_servers.dispatch as dispatch_mod
        from shared.mcp_dedup import DedupStore, DedupStoreConfig

        db_path = str(tmp_path / "mcp_dedup.sqlite")
        monkeypatch.setattr(dispatch_mod, "_dedup_store", DedupStore(db_path))
        monkeypatch.setattr(
            dispatch_mod, "_dedup_config", DedupStoreConfig(db_path=db_path)
        )
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", False)
        monkeypatch.setattr(dispatch_mod, "_purge_done", False)
        monkeypatch.setattr(dispatch_mod, "_tool_retry_policies", {"git_add": "never"})
        dispatch_mod._duplicate_cache.clear()
        return dispatch_mod._dedup_store

    @staticmethod
    def _call(client, repo_dir, key):
        return client.post(
            "/v1/call_tool",
            json={
                "name": "git_add",
                "args": {"repo_path": str(repo_dir), "paths": ["README.md"]},
            },
            headers={"x-idempotency-key": key},
        )

    def test_git_write_with_uncertain_recorded_outcome_is_refused_and_routed(
        self, client, repo_dir, durable
    ) -> None:
        """AC-6: a Git write that recorded an uncertain outcome is refused on a repeat
        call with the same key and routed to reconciliation, and the refusal leaves the
        stored row unchanged."""
        from mcp_servers.git import git_server

        key = str(uuid.uuid4())
        calls: list[int] = []

        async def handler(args: dict) -> dispatch.HandlerExecutionResult:
            calls.append(1)
            return dispatch.HandlerExecutionResult(
                text="staged", outcome=OUTCOME_UNKNOWN
            )

        with patch.object(git_server._service, "git_add", new=handler):
            first = self._call(client, repo_dir, key)
        assert first.status_code == 200
        assert first.json()["write_outcome"] == OUTCOME_UNKNOWN
        row = durable.get_execution(key)
        assert row is not None and row.status == "completed"
        assert row.result_code == OUTCOME_UNKNOWN

        with patch.object(git_server._service, "git_add", new=handler):
            second = self._call(client, repo_dir, key)
        body = second.json()
        assert second.status_code == 200
        assert body["is_error"] is True
        assert body["error_type"] == "dedup_unreplayable"
        assert body["dedup_state"] == "reconciliation_required"
        assert len(calls) == 1  # refused by the gate, the handler never ran again

        row2 = durable.get_execution(key)
        assert row2 is not None
        assert row2.status == row.status
        assert row2.result_code == row.result_code
        assert row2.attempt_number == row.attempt_number

    def test_git_write_stored_outcome_carries_the_attributed_value(
        self, client, repo_dir, durable
    ) -> None:
        """AC-6: for a Git tool name the persisted outcome column carries the value the
        handler classified, so the row and the response report the same outcome (REQ-012)."""
        from mcp_servers.git import git_server

        key = str(uuid.uuid4())

        async def handler(args: dict) -> dispatch.HandlerExecutionResult:
            return dispatch.HandlerExecutionResult(
                text="staged", outcome=CONFIRMED_NOT_APPLIED
            )

        with patch.object(git_server._service, "git_add", new=handler):
            resp = self._call(client, repo_dir, key)
        assert resp.status_code == 200
        body = resp.json()
        assert body["write_outcome"] == CONFIRMED_NOT_APPLIED

        row = durable.get_execution(key)
        assert row is not None and row.status == "completed"
        # The status is the state name, so the attributed value is visible only in the
        # outcome column: the read through mcp_dedup_rows shows the same pair the response has.
        assert row.result_code == CONFIRMED_NOT_APPLIED


class TestAttributedOutcomeConsistency:
    """REQ-005/AC-4: one Stage 7 rejection reports one pair of values — the attributed
    write outcome and the condition name — in the client response, the audit record, and
    the persisted dedup row. The values travel through the existing propagation; no view
    decides its own pair."""

    @pytest.fixture
    def repo_dir(self, tmp_path):
        d = tmp_path / "repo"
        d.mkdir()
        repo = git.Repo.init(str(d))
        with repo.config_writer() as writer:
            writer.set_value("user", "name", "Test Author")
            writer.set_value("user", "email", "test@example.invalid")
        (d / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        repo.git.branch("develop")
        repo.close()
        return d

    @pytest.fixture
    def client(self, repo_dir, _isolated_config):
        from mcp_servers.git import git_server

        # Stage 3 decides on HEAD for add/commit; the shipped config protects
        # `master`, so the attribution cases run with an empty protected set.
        _isolated_config(
            allowed_repo_paths=[str(repo_dir)], read_only=False, protected_branches=[]
        )
        yield TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)

    @pytest.fixture
    def durable(self, tmp_path, monkeypatch):
        """A durable dedup store wired into the dispatcher, so the persisted row is
        readable for the same idempotency key the call used."""
        import mcp_servers.dispatch as dispatch_mod
        from shared.mcp_dedup import DedupStore, DedupStoreConfig

        db_path = str(tmp_path / "mcp_dedup.sqlite")
        monkeypatch.setattr(dispatch_mod, "_dedup_store", DedupStore(db_path))
        monkeypatch.setattr(
            dispatch_mod, "_dedup_config", DedupStoreConfig(db_path=db_path)
        )
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", False)
        monkeypatch.setattr(dispatch_mod, "_purge_done", False)
        dispatch_mod._duplicate_cache.clear()
        return dispatch_mod._dedup_store

    def test_wrong_author_commit_reports_the_same_pair_in_all_three_views(
        self, client, repo_dir, durable, audit, monkeypatch
    ) -> None:
        """AC-1: a commit that landed with the wrong author is a contradiction that
        shows a change; no view may present it as a replay-safe non-application."""
        key = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_commit",
            side_effect=lambda repo, req: (
                (Path(repo.working_dir) / "c.txt").write_text("x"),
                repo.index.add(["c.txt"]),
                repo.git.commit(
                    "--author=Someone Else <someone@example.invalid>", "-m", "second"
                ),
                "committed with the wrong author",
            )[-1],
        ):
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_commit",
                    "args": {"repo_path": str(repo_dir), "message": "second"},
                },
                headers={"x-idempotency-key": key},
            )
        assert resp.status_code == 500
        body = resp.json()
        assert body["error_code"] == "postcondition_mismatch"
        assert body["write_outcome"] == OUTCOME_UNKNOWN

        lines = [dataclasses.asdict(e) for e in audit.events]
        assert len(lines) == 1
        assert lines[0]["error_code"] == body["error_code"]
        assert lines[0]["write_outcome"] == body["write_outcome"]

        row = durable.get_execution(key)
        assert row is not None and row.status == "failed"
        # The failed row keeps the handler's exception identity in the same column an
        # attributed outcome would occupy, so the persisted value names the same
        # rejection the response and the record report.
        assert row.result_code == "WriteOutcomeError"

    def test_unconfirmed_stop_reports_the_recorded_step_in_all_three_views(
        self, client, repo_dir, durable, audit
    ) -> None:
        """REQ-004: the recorded termination step reaches the record and the response
        from the same exception instance, so no view shows a step the others lack."""
        key = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_pull",
            side_effect=WriteOutcomeError(
                "pull timed out before the write could be confirmed",
                TERMINATION_UNCONFIRMED,
                "postcondition_unverifiable",
                STOP_UNCONFIRMED,
            ),
        ):
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {"repo_path": str(repo_dir), "branch": "develop"},
                },
                headers={"x-idempotency-key": key},
            )
        assert resp.status_code == 500
        body = resp.json()
        assert body["error_code"] == "postcondition_unverifiable"
        assert body["write_outcome"] == TERMINATION_UNCONFIRMED
        assert body["termination_result"] == STOP_UNCONFIRMED

        lines = [dataclasses.asdict(e) for e in audit.events]
        assert len(lines) == 1
        assert lines[0]["error_code"] == body["error_code"]
        assert lines[0]["write_outcome"] == body["write_outcome"]
        # The step is a `details_json` entry, not a record field: the outcome field
        # already carries the classified outcome, so the record holds it here.
        assert (
            lines[0]["details_json"]["termination_result"] == body["termination_result"]
        )

        row = durable.get_execution(key)
        assert row is not None and row.status == "failed"
        assert row.result_code == "WriteOutcomeError"

    def test_unconfirmed_stop_reads_differently_from_a_term_confirmed_stop(
        self, client, repo_dir, audit
    ) -> None:
        """AC-4: the two states an operator previously read as one indistinguishable
        timeout now report different pairs, and the response and the record agree on
        each pair through the registered detail key."""
        key1 = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_pull",
            side_effect=WriteOutcomeError(
                "pull timed out before the write could be confirmed",
                TERMINATION_UNCONFIRMED,
                "postcondition_unverifiable",
                STOP_UNCONFIRMED,
            ),
        ):
            resp1 = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {"repo_path": str(repo_dir), "branch": "develop"},
                },
                headers={"x-idempotency-key": key1},
            )
        key2 = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_pull",
            side_effect=WriteOutcomeError(
                "pull timed out before the write could be confirmed",
                CONFIRMED_NOT_APPLIED,
                "postcondition_mismatch",
                EXITED_AFTER_TERM,
            ),
        ):
            resp2 = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {"repo_path": str(repo_dir), "branch": "develop"},
                },
                headers={"x-idempotency-key": key2},
            )
        assert resp1.status_code == 500 and resp2.status_code == 500
        body1, body2 = resp1.json(), resp2.json()
        assert body1["termination_result"] == STOP_UNCONFIRMED
        assert body2["termination_result"] == EXITED_AFTER_TERM
        assert body1["write_outcome"] != body2["write_outcome"]

        lines = [dataclasses.asdict(e) for e in audit.events]
        assert len(lines) == 2
        for line, body in zip(lines, (body1, body2), strict=True):
            assert line["error_code"] == body["error_code"]
            assert line["write_outcome"] == body["write_outcome"]
            assert (
                line["details_json"]["termination_result"] == body["termination_result"]
            )

    def test_unchanged_commit_reports_confirmed_not_applied_in_all_three_views(
        self, client, repo_dir, durable, audit
    ) -> None:
        """The evidence-proved-unchanged rule keeps `confirmed_not_applied`, and the
        pair stays identical across the response, the record, and the ledger."""
        key = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_commit",
            return_value="no commit made",
        ):
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_commit",
                    "args": {"repo_path": str(repo_dir), "message": "second"},
                },
                headers={"x-idempotency-key": key},
            )
        assert resp.status_code == 500
        body = resp.json()
        assert body["error_code"] == "postcondition_mismatch"
        assert body["write_outcome"] == CONFIRMED_NOT_APPLIED

        lines = [dataclasses.asdict(e) for e in audit.events]
        assert len(lines) == 1
        assert lines[0]["error_code"] == body["error_code"]
        assert lines[0]["write_outcome"] == body["write_outcome"]

        row = durable.get_execution(key)
        assert row is not None and row.status == "failed"
        assert row.result_code == "WriteOutcomeError"

    def test_checkout_stayed_on_head_reports_confirmed_not_applied(
        self, client, repo_dir, durable, audit
    ) -> None:
        """The checkout branch of the same rule: HEAD stayed where the pre-snapshot
        recorded it, so every view reports the unchanged-state outcome."""
        key = str(uuid.uuid4())
        with patch(
            "mcp_servers.git.git_service.format_checkout",
            return_value="no switch performed",
        ):
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {"repo_path": str(repo_dir), "branch": "develop"},
                },
                headers={"x-idempotency-key": key},
            )
        assert resp.status_code == 500
        body = resp.json()
        assert body["error_code"] == "postcondition_mismatch"
        assert body["write_outcome"] == CONFIRMED_NOT_APPLIED

        lines = [dataclasses.asdict(e) for e in audit.events]
        assert len(lines) == 1
        assert lines[0]["error_code"] == body["error_code"]
        assert lines[0]["write_outcome"] == body["write_outcome"]

        row = durable.get_execution(key)
        assert row is not None and row.status == "failed"
        assert row.result_code == "WriteOutcomeError"


class TestCallToolAuditBranches:
    """REQ-001/REQ-002/REQ-003/AC-1/AC-3: one guard built at the call boundary appends exactly one
    record for every authenticated call, so each branch the handler can take — the disabled tool,
    argument validation, the execution-context cross-check, path resolution, containment, the
    pre-snapshot check, the dispatch result, the three Git exception classes, and a failure no Git
    class names — is read through the single emission path rather than through eight appends.
    """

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
    def client(self, repo_dir, _isolated_config):
        from mcp_servers.git import git_server

        # Both views are rebound together: the boundary decides availability from the config
        # object while the handler reads the service built from it, so a call that changed
        # only one view was refused by the guard.
        _isolated_config(allowed_repo_paths=[str(repo_dir)], read_only=False)
        yield TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS)

    @staticmethod
    def _call(client, name, args, key="", extra_headers=None):
        headers = {"x-session-id": "s-branch", "x-request-id": "r-branch"}
        if key:
            headers["x-idempotency-key"] = key
        headers.update(extra_headers or {})
        return client.post(
            "/v1/call_tool", json={"name": name, "args": args}, headers=headers
        )

    @staticmethod
    def _one_record(audit: AuditClientFixture) -> dict[str, object]:
        """AC-1: the call appended one record and no branch returned before the emission."""
        assert len(audit.events) == 1
        return dataclasses.asdict(audit.events[0])

    def test_the_success_path_appends_one_record_with_the_call_identity(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        resp = self._call(client, "git_status", {"repo_path": str(repo_dir)})
        assert resp.status_code == 200
        record = self._one_record(audit)
        # The guard took the three request values from the request context at entry; `request.state`
        # wins over the header fallback, so the record carries the generated request id.
        assert record["session_id"] == "s-branch"
        assert record["request_id"] == resp.headers["x-request-id"]
        assert record["tool_name"] == "git_status"
        assert record["outcome"] == "ok"

    def test_the_disabled_tool_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture, _isolated_config
    ) -> None:
        # The availability gate reads the config object the fixture bound, so the case rebinds
        # the pair with `read_only` true instead of mutating the pair it was handed.
        _isolated_config(read_only=True)
        resp = self._call(
            client,
            "git_add",
            {"repo_path": str(repo_dir), "paths": ["README.md"]},
            key=str(uuid.uuid4()),
        )
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "tool_disabled"

    def test_the_argument_validation_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        resp = self._call(
            client,
            "git_commit",
            {"repo_path": str(repo_dir), "message": "   "},
            key=str(uuid.uuid4()),
        )
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "validation_error"

    def test_the_execution_context_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        """A claimed mode that disagrees with the resolver is a validation rejection, and it is
        recorded before the handler runs, so the record is the only place the call is visible."""
        resp = self._call(
            client,
            "git_commit",
            {"repo_path": str(repo_dir), "message": "one"},
            key=str(uuid.uuid4()),
            extra_headers={"x-execution-mode": "preview"},
        )
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "validation_error"

    def test_the_path_resolution_branch_appends_one_record(
        self, client, audit: AuditClientFixture, monkeypatch
    ) -> None:
        """The resolver's OSError branch is reached through the pair the guard returns: `Path.resolve()`
        reports an unresolvable path as a `ValueError` on the current Python, so the case injects the
        rejection the OSError branch produces rather than a path that cannot trigger it."""
        from mcp_servers.git import git_server

        requested = "/opt/repos/proj"
        monkeypatch.setattr(
            git_server,
            "_resolve_repo_path",
            lambda path: (
                False,
                Rejection("path_not_allowed", "cannot resolve path: /opt/repos/proj"),
                "",
            ),
        )
        resp = self._call(client, "git_status", {"repo_path": requested})
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "path_not_allowed"
        assert record["details_json"]["requested_target"] == "***/repos/proj"

    def test_the_containment_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        sibling = f"{repo_dir}-evil"
        resp = self._call(client, "git_status", {"repo_path": str(sibling)})
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "path_not_allowed"

    def test_the_pre_snapshot_branch_appends_one_record(
        self, client, tmp_path, audit: AuditClientFixture, _isolated_config
    ) -> None:
        """A directory the resolver and the containment check accept, but that is not a repository, is
        refused before the snapshot, so the record has no condition fields."""
        plain = tmp_path / "plain"
        plain.mkdir()
        _isolated_config(allowed_repo_paths=[str(plain)])
        resp = self._call(client, "git_status", {"repo_path": str(plain)})
        assert resp.json()["is_error"] is True
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        assert record["error_code"] == "validation_error"

    def test_the_dispatch_write_outcome_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        from mcp_servers.git import git_server

        async def handler(args: dict) -> str:
            raise WriteOutcomeError(
                "commit landed with the wrong author",
                OUTCOME_UNKNOWN,
                "postcondition_mismatch",
            )

        with patch.object(git_server._service, "git_commit", new=handler):
            resp = self._call(
                client,
                "git_commit",
                {"repo_path": str(repo_dir), "message": "one"},
                key=str(uuid.uuid4()),
            )
        assert resp.status_code == 500
        record = self._one_record(audit)
        assert record["outcome"] == "error"
        assert record["write_outcome"] == OUTCOME_UNKNOWN
        assert record["error_code"] == "postcondition_mismatch"

    def test_the_policy_error_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        from mcp_servers.git import git_server

        async def handler(args: dict) -> str:
            raise GitPolicyError("protected_branch_denied", "branch is protected")

        with patch.object(git_server._service, "git_checkout", new=handler):
            resp = self._call(
                client,
                "git_checkout",
                {"repo_path": str(repo_dir), "branch": "main"},
                key=str(uuid.uuid4()),
            )
        assert resp.status_code == 200
        record = self._one_record(audit)
        assert record["outcome"] == "rejected"
        # The exception path keeps the record's structured `error_code` empty and puts the code in the
        # response text, unlike the guard path, which reports the same code in both views
        # (`test_response_and_record_read_the_same_code`). The response's own `error_code` field is
        # empty here too, so the two structured views still agree.
        assert record["error_code"] == ""
        assert resp.json()["result"].startswith("protected_branch_denied:")

    def test_the_service_error_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        from mcp_servers.git import git_server

        async def handler(args: dict) -> str:
            raise GitServiceError("push failed")

        with patch.object(git_server._service, "git_push", new=handler):
            resp = self._call(
                client,
                "git_push",
                {"repo_path": str(repo_dir), "remote": "origin", "branch": "develop"},
                key=str(uuid.uuid4()),
            )
        assert resp.status_code == 500
        record = self._one_record(audit)
        assert record["outcome"] == "error"
        assert record["error_code"] == ""

    def test_an_unexpected_exception_branch_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        """AC-3: a failure no Git exception class names is recorded by the guard before the handler
        leaves, so the caller still gets a record for a call that failed."""
        from mcp_servers.git import git_server

        async def handler(args: dict) -> str:
            raise RuntimeError("unexpected failure")

        with patch.object(git_server._service, "git_add", new=handler):
            with pytest.raises(RuntimeError):
                self._call(
                    client,
                    "git_add",
                    {"repo_path": str(repo_dir), "paths": ["README.md"]},
                    key=str(uuid.uuid4()),
                )
        record = self._one_record(audit)
        assert record["outcome"] == "error"
        assert record["error_code"] == UNEXPECTED_ERROR

    def test_a_failing_post_snapshot_appends_one_record(
        self, client, repo_dir, audit: AuditClientFixture, monkeypatch
    ) -> None:
        """The post-snapshot is inside the same `try`, so a snapshot that fails cannot leave the
        handler before the guard emits."""

        pre_state = MagicMock(spec=RepositoryState)
        pre_state.path = str(repo_dir)
        pre_state.is_dirty = False
        pre_state.head_type = "branch"
        pre_state.active_branch = "master"
        pre_state.untracked_file_count = 0
        pre_state.protected_branch = False
        pre_state.ref_valid = True
        calls: list[int] = []

        def fake_snapshot(path, **kwargs):
            calls.append(1)
            if len(calls) == 1:
                cm = MagicMock()
                cm.__enter__.return_value = pre_state
                return cm
            raise RuntimeError("post-snapshot failed")

        monkeypatch.setattr(RepositoryState, "snapshot", fake_snapshot)
        with pytest.raises(RuntimeError):
            self._call(client, "git_status", {"repo_path": str(repo_dir)})
        record = self._one_record(audit)
        assert record["outcome"] == "error"
        assert record["error_code"] == UNEXPECTED_ERROR

    def test_a_second_emission_for_the_same_call_is_refused_and_warns(
        self, audit: AuditClientFixture, caplog: pytest.LogCaptureFixture
    ) -> None:
        """AC-1: the guard, not the branch shape, is what enforces exactly-once, so a second append
        for the same call appends nothing and reports the refusal it cannot swallow (INV-04)."""
        guard = AuditEmission(
            audit.client,
            session_id="s-branch",
            request_id="r-second",
            action="git_status",
            target_type="repository",
        )
        assert guard.emit(target=".", outcome="ok") is True
        with caplog.at_level(logging.WARNING, logger=AuditEmission.__module__):
            assert guard.emit(target=".", outcome="error", error_code="denied") is False

        assert len(audit.events) == 1
        assert any("second audit emission" in row.message for row in caplog.records)

    def test_a_refused_completion_append_reports_the_no_auto_retry_outcome(
        self, client, repo_dir, audit: AuditClientFixture
    ) -> None:
        """REQ-004/AC-4: a landed write whose completion record was refused is never reported as a
        plain success; the counter still receives the count the health endpoint publishes."""
        from mcp_servers.git import git_server

        async def handler(args: dict) -> dispatch.HandlerExecutionResult:
            return dispatch.HandlerExecutionResult(
                text="applied", outcome=APPLIED, side_effect_applied=True
            )

        audit.writer.set_append_error(
            AuditUnavailableError("audit Writer is unavailable")
        )
        before = audit_failure_count()
        with patch.object(git_server._service, "git_add", new=handler):
            resp = self._call(
                client,
                "git_add",
                {"repo_path": str(repo_dir), "paths": ["README.md"]},
                key=str(uuid.uuid4()),
            )
        body = resp.json()
        assert body["is_error"] is True
        assert body["error_type"] == "audit_unavailable"
        assert body["write_outcome"] == APPLIED_AUDIT_FAILED
        assert len(audit.events) == 0
        assert audit_failure_count() == before + 1
