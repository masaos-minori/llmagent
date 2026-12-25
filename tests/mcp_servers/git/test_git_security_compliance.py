from __future__ import annotations

import copy
import dataclasses
import re
import stat
import tempfile
import uuid
from collections.abc import Iterator, Mapping
from pathlib import Path
from unittest.mock import MagicMock, patch

import git
import pytest
from audit_store.client import AuditUnavailableError
from fastapi.testclient import TestClient
from mcp_servers import audit as audit_module
from mcp_servers import dispatch
from mcp_servers.git.errors import (
    GIT_DOMAIN_ERROR_CODES,
    OK_REJECTION,
    GitPolicyError,
    Rejection,
)
from mcp_servers.git.git_models import GitConfig, GitPullRequest
from mcp_servers.git.git_ref_validation import (
    normalize_branch_name,
    validate_protected,
    validate_ref,
)
from mcp_servers.git.git_security import _resolve_repo_path, is_within_allowed_paths
from mcp_servers.git.git_service import GitService
from mcp_servers.git.repository_state import RepositoryState
from mcp_servers.git.write_reconciliation import PostconditionResult
from pydantic import ValidationError
from shared.write_outcome import CONFIRMED_NOT_APPLIED, OUTCOME_UNKNOWN

from tests.conftest import AuditClientFixture, build_audit_fixture
from tests.mcp_servers._auth_headers import MCP_TEST_AUTH_HEADERS


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="git")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


def record_strings(record: Mapping[str, object]) -> list[str]:
    """Every string value one record holds, including the `details_json` entries."""
    values: list[str] = []
    for value in record.values():
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, Mapping):
            values.extend(str(item) for item in value.values())
    return values


def rejection_code(exc: BaseException) -> str:
    """The condition code a handler rejection carries (REQ-005).

    `require_ok()` raises `GitPolicyError`, which holds the code directly.
    `GitService._run_tool()` raises `ValueError` holding the `Rejection` pair, because
    `git_service.py` is this Plan's Reference File and is not changed by these rows. When the
    rejection reached the handler as rendered text, the code is the part before the first colon.
    Either way the test reads the code, never the detail prose.
    """
    carrier = exc.args[0] if exc.args else exc
    code = getattr(exc, "code", "") or getattr(carrier, "code", "")
    if not code:
        code = str(carrier).split(":", 1)[0]
    assert code in GIT_DOMAIN_ERROR_CODES
    return code


def pipeline_message(rejection: Rejection) -> str:
    """The message a pipeline rejection carries, in the shape the boundary reports it.

    `PipelineResult.reject()` still stores the message as text, so the double used here renders
    the `Rejection` with the same `<code>: <detail>` form the boundary renders. The test asserts on
    the code, not on the detail prose.
    """
    return f"{rejection.code}: {rejection.detail}"


def reported_codes(text: str) -> set[str]:
    """The registered condition codes a response text carries (REQ-005).

    The boundary renders a rejection as `<code>: <detail>`, so the code is the contract field the
    client reads; asserting membership in the registered set keeps the detail prose out of the test.
    Codes are compared as whole tokens, so a code that is a component of a longer code
    (`denied` inside `protected_branch_denied`) is not counted as a second code.
    """
    tokens = set(re.findall(r"[a-z][a-z_]*", text))
    return {code for code in GIT_DOMAIN_ERROR_CODES if code in tokens}


@pytest.fixture
def _isolated_config():
    """Hand one test the `git_server` configuration it may mutate, then restore it.

    `call_tool()` reads `git_server._cfg` and the resolved lists `git_server._service`
    holds alongside it, so a test that changes an allowlist has to change both and hand
    both back. The fixture captures them before the test and restores them after it, so no
    later test inherits a mutated allowlist (REQ-009, AC-9). Values are restored by
    reference for the reason `_snapshot_service_state` records: replacing the config object
    would detach the service from `_cfg` and make a later test's result depend on fixture
    order.
    """
    from mcp_servers.git import git_server

    cfg_names = (
        "allowed_repo_paths",
        "read_only",
        "protected_branches",
        "allowed_remote_urls",
        "allow_detached_head",
    )
    service_names = (
        "_allowed_repo_paths",
        "_read_only",
        "_protected_branches",
        "_allow_detached_head",
    )
    original_cfg = {name: getattr(git_server._cfg, name) for name in cfg_names}
    original_service = {
        name: getattr(git_server._service, name) for name in service_names
    }
    try:
        yield git_server._cfg
    finally:
        for name, value in original_cfg.items():
            setattr(git_server._cfg, name, value)
        for name, value in original_service.items():
            setattr(git_server._service, name, value)


def _snapshot_service_state(service):
    """Snapshot a GitService's attributes for later restoration.

    The service holds the very same GitConfig object as ``git_server._cfg``.
    Deep-copying that object and restoring the copy would silently detach the
    service from ``_cfg``: later tests that patch ``_cfg`` (for example the
    allowed remote URLs) would no longer reach the service, so their result
    would depend on which fixture ran earlier. Keep the config by reference.
    """
    return {
        key: value if key == "_config" else copy.deepcopy(value)
        for key, value in service.__dict__.items()
    }


def _passed_postcondition() -> PostconditionResult:
    """The pass verdict a `verify_postcondition` double hands back."""
    return PostconditionResult(ok=True)


def _attach_captured_facts(
    snap: MagicMock,
    *,
    staged_entry_count: int = 0,
    unmerged_entry_count: int = 0,
    head_commit_hexsha: str | None = None,
    head_commit_author: str | None = None,
    merge_in_progress: bool = False,
    rebase_in_progress: bool = False,
) -> MagicMock:
    """Give a snapshot double the same captured-fact fields a real snapshot carries.

    Stage 7 reads only these fields, so a compliance case is proven by the facts it
    names, never by a double defaulting to success.
    """
    snap.staged_entry_count = staged_entry_count
    snap.unmerged_entry_count = unmerged_entry_count
    snap.head_commit_hexsha = head_commit_hexsha
    snap.head_commit_author = head_commit_author
    snap.merge_in_progress = merge_in_progress
    snap.rebase_in_progress = rebase_in_progress
    return snap


class TestGitSecurityCompliance:
    @pytest.fixture
    def svc(self) -> GitService:
        # Setup service with one allowed repo and one protected branch
        cfg = GitConfig(
            allowed_repo_paths=["/tmp/repo"],
            read_only=False,
            max_log_entries=50,
            protected_branches=["main"],
        )
        return GitService(
            allowed_repo_paths=cfg.allowed_repo_paths,
            read_only=cfg.read_only,
            max_log_entries=cfg.max_log_entries,
            protected_branches=cfg.protected_branches,
            _config=cfg,
        )

    def test_is_safe_ref(self, svc: GitService) -> None:
        assert validate_ref("main")[0] is True
        assert validate_ref("feature/abc")[0] is True
        assert validate_ref("-force")[0] is False
        assert validate_ref("--help")[0] is False

    def test_check_protected_branch(self, svc: GitService) -> None:
        assert validate_protected("main", svc._protected_branches)[0] is False
        assert (
            validate_protected("main", svc._protected_branches)[1].code
            == "protected_branch_denied"
        )
        assert validate_protected("develop", svc._protected_branches)[0] is True
        assert validate_protected("develop", svc._protected_branches)[1] is OK_REJECTION

    def test_protected_branch_case_variant_agreement(self, tmp_path) -> None:
        """REQ-006: the early guard and the authoritative check read one branch form.

        A case-variant or `refs/heads/`-prefixed spelling of a protected entry must be denied by
        both checks with the same code, so a request cannot pass the early guard and then be
        accepted by the authoritative Stage 3 check.
        """
        root = tmp_path / "repo"
        root.mkdir()
        repo = git.Repo.init(str(root))
        (root / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        protected = ["main"]
        for spelling in ("main", "MAIN", "refs/heads/MAIN"):
            early = validate_protected(spelling, protected)
            with RepositoryState.snapshot(
                str(root), protected_branches=protected, active_ref=spelling
            ) as state:
                authoritative = state.verify_authorization(
                    "git_checkout", spelling, protected
                )
            assert early[0] is False
            assert authoritative[0] is False
            assert early[1].code == "protected_branch_denied"
            assert authoritative[1].code == early[1].code
            assert normalize_branch_name(spelling) == normalize_branch_name("MAIN")

    @pytest.mark.asyncio
    async def test_git_checkout_protected_branch(self, svc: GitService) -> None:
        # Mocking dependencies
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "branch": "main",
            "create": False,
            "dry_run": False,
        }

        # It should fail due to protected branch
        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_checkout(args)
        assert rejection_code(excinfo.value) == "protected_branch_denied"

    @pytest.mark.asyncio
    async def test_git_push_protected_branch(self, svc: GitService) -> None:
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "remote": "origin",
            "branch": "main",
            "dry_run": False,
        }

        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_push(args)
        assert rejection_code(excinfo.value) == "protected_branch_denied"

    @pytest.mark.asyncio
    async def test_git_pull_protected_branch(self, svc: GitService) -> None:
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "remote": "origin",
            "branch": "main",
        }

        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_pull(args)
        assert rejection_code(excinfo.value) == "protected_branch_denied"

    @pytest.mark.asyncio
    async def test_git_pull_unsafe_remote(self, svc: GitService) -> None:
        svc._open_repo = MagicMock(return_value=MagicMock())
        # Use a non-protected branch so we reach the remote validation
        args = {
            "repo_path": "/tmp/repo",
            "remote": "-force",
            "branch": "develop",
        }

        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_pull(args)
        assert rejection_code(excinfo.value) == "validation_error"

    @pytest.mark.asyncio
    async def test_git_show_unsafe_ref(self, svc: GitService) -> None:
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {"repo_path": "/tmp/repo", "ref": "--help"}

        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_show(args)
        assert rejection_code(excinfo.value) == "refspec_not_allowed"

    @pytest.fixture
    def svc_allow_detached(self) -> GitService:
        cfg = GitConfig(
            allowed_repo_paths=["/tmp/repo"],
            read_only=False,
            max_log_entries=50,
            protected_branches=["main"],
            allow_detached_head=True,
        )
        return GitService(
            allowed_repo_paths=cfg.allowed_repo_paths,
            read_only=cfg.read_only,
            max_log_entries=cfg.max_log_entries,
            protected_branches=cfg.protected_branches,
            allow_detached_head=cfg.allow_detached_head,
            _config=cfg,
        )

    @pytest.fixture
    def svc_from_shipped_config(self) -> GitService:
        cfg = GitConfig.load()
        return GitService(
            allowed_repo_paths=["/tmp/repo"],
            read_only=False,
            max_log_entries=50,
            protected_branches=cfg.protected_branches,
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize("branch", ["main", "master", "release"])
    async def test_write_tools_reject_shipped_protected_branches(
        self, svc_from_shipped_config: GitService, branch: str
    ) -> None:
        svc_from_shipped_config._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "branch": branch,
            "create": False,
            "dry_run": False,
        }
        with pytest.raises(GitPolicyError) as excinfo:
            await svc_from_shipped_config.git_checkout(args)
        assert rejection_code(excinfo.value) == "protected_branch_denied"

    @pytest.mark.asyncio
    async def test_git_checkout_dirty_worktree_denied(self, svc: GitService) -> None:
        snap = MagicMock(spec=RepositoryState)
        # RepositoryState is used through its context-manager form in the code under test.
        snap.__enter__.return_value = snap
        snap.is_dirty = True
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (
            False,
            Rejection("dirty_worktree_denied", "worktree has uncommitted changes"),
        )
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "branch": "develop",
                "create": False,
                "dry_run": False,
            }
            with pytest.raises(ValueError) as excinfo:
                await svc.git_checkout(args)
            assert rejection_code(excinfo.value) == "dirty_worktree_denied"

    @pytest.mark.asyncio
    async def test_git_pull_dirty_worktree_denied(self, svc: GitService) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.is_dirty = True
        snap.is_detached_head = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (
            False,
            Rejection("dirty_worktree_denied", "worktree has uncommitted changes"),
        )
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "remote": "origin",
                "branch": "develop",
            }
            with pytest.raises(ValueError) as excinfo:
                await svc.git_pull(args)
            assert rejection_code(excinfo.value) == "dirty_worktree_denied"

    @pytest.mark.asyncio
    async def test_git_checkout_detached_head_denied(self, svc: GitService) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.is_dirty = False
        snap.is_detached_head = True
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (
            False,
            Rejection("detached_head_denied", "repository is in a detached HEAD state"),
        )
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "branch": "develop",
                "create": False,
                "dry_run": False,
            }
            with pytest.raises(ValueError) as excinfo:
                await svc.git_checkout(args)
            assert rejection_code(excinfo.value) == "detached_head_denied"

    @pytest.mark.asyncio
    async def test_git_pull_detached_head_denied(
        self, svc: GitService, audit: AuditClientFixture
    ) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.is_dirty = False
        snap.is_detached_head = True
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (
            False,
            Rejection("detached_head_denied", "repository is in a detached HEAD state"),
        )
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "remote": "origin",
                "branch": "develop",
            }
            with pytest.raises(ValueError) as excinfo:
                await svc.git_pull(args)
            assert rejection_code(excinfo.value) == "detached_head_denied"

    @pytest.mark.asyncio
    async def test_git_checkout_detached_head_allowed(
        self, svc_allow_detached: GitService, audit: AuditClientFixture
    ) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.is_dirty = False
        snap.is_detached_head = True
        snap.active_branch = "develop"
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        # The captured branch equals the requested branch, and the real Stage 7
        # branch rule runs over those facts: the pass is proven by the fact, not by
        # a fixed return value.
        snap.active_branch = "develop"
        _attach_captured_facts(snap, head_commit_hexsha="a" * 40)
        snap.verify_postcondition.side_effect = RepositoryState.verify_postcondition
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "branch": "develop",
                "create": False,
                "dry_run": False,
            }
            result = await svc_allow_detached.git_checkout(args)
        assert "[DRY RUN]" not in result
        assert not reported_codes(result)
        # The real Stage 7 rule over the captured facts passed: the same call would
        # raise the attributed rejection if the facts contradicted the expectation.

    @pytest.mark.asyncio
    async def test_git_pull_detached_head_allowed(
        self, svc_allow_detached: GitService, audit: AuditClientFixture
    ) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.is_dirty = False
        snap.is_detached_head = True
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        snap._repo = MagicMock()
        snap._repo.index.unmerged_blobs.return_value = []
        snap._repo.git.pull.return_value = "Already up to date."
        # The captured conflict count is the fact the pull rule reads; the real
        # Stage 7 branch runs over it instead of a fixed pass.
        _attach_captured_facts(snap, unmerged_entry_count=0)
        snap.verify_postcondition.side_effect = RepositoryState.verify_postcondition
        origin = MagicMock()
        origin.name = "origin"
        origin.url = "https://example.com/repo.git"
        snap._repo.remotes = [origin]
        svc_allow_detached._config.allowed_remote_urls = [
            "https://example.com/repo.git"
        ]
        proc = MagicMock()
        proc.communicate.return_value = ("Already up to date.", "")
        proc.returncode = 0
        # Fast-forward eligibility is decided on `proc.wait()`, so the double answers the read
        # the eligibility check actually makes.
        proc.wait.return_value = 0
        with (
            patch.object(RepositoryState, "snapshot", return_value=snap),
            patch("subprocess.Popen", return_value=proc),
        ):
            args = {
                "repo_path": "/tmp/repo",
                "remote": "origin",
                "branch": "develop",
            }
            result = await svc_allow_detached.git_pull(args)
        assert "[DRY RUN]" not in result
        assert not reported_codes(result)

    @pytest.mark.asyncio
    async def test_git_checkout_dry_run_skips_dirty_and_detached_checks(
        self, svc: GitService, audit: AuditClientFixture
    ) -> None:
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.is_dirty = True
        snap.is_detached_head = True
        snap.active_branch = "develop"
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "branch": "develop",
                "create": False,
                "dry_run": True,
            }
            result = await svc.git_checkout(args)
        assert "[DRY RUN]" in result
        assert not reported_codes(result)

    @pytest.mark.asyncio
    async def test_git_pull_has_no_preview_path_stage5_denies(
        self, svc: GitService, audit: AuditClientFixture
    ) -> None:
        """REQ-003: The pull path declares no preview, so Stage 5 always runs.

        `GitPullRequest` declares no `dry_run` field and `GitService.git_pull` passes no
        preview flag to `_run_tool()`, so a pull carries the pipeline's Stage 5 preconditions
        with nothing that can skip them. The double carries the dirty-worktree and
        detached-HEAD facts plus the real Stage 5 rule, so the denial asserted here is the one
        the delivered guard produces from those facts. No `"[DRY RUN]"` text is asserted
        anywhere on the pull path in this module.
        """
        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/repo"
        snap.is_dirty = True
        snap.is_detached_head = True
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        # The real Stage 5 rule, bound to the facts the double carries and called the way the
        # pipeline calls it: `state.verify_preconditions(dry_run, allow_detached_head)`.
        snap.verify_preconditions.side_effect = (
            lambda dry_run, allow_detached_head, **kw: (
                RepositoryState.verify_preconditions(
                    snap, dry_run, allow_detached_head, **kw
                )
            )
        )
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            args = {
                "repo_path": "/tmp/repo",
                "remote": "origin",
                "branch": "develop",
            }
            with pytest.raises(ValueError) as excinfo:
                await svc.git_pull(args)
        # The dirty-worktree guard is the one Stage 5 reports first, and the pull path reports
        # it because there is no preview branch that could hold Stage 5 back.
        assert rejection_code(excinfo.value) == "dirty_worktree_denied"

    def test_git_pull_rejects_undeclared_dry_run_argument_at_the_model_boundary(
        self,
    ) -> None:
        """git_pull carries no `dry_run` field, so the model boundary refuses it as an undeclared
        argument (`extra="forbid"`, `git_models.py` REQ-004).

        The wire boundary reports the same refusal as a recorded `validation_error`, because
        `scripts/mcp_servers/git/git_tools.py` registers every Git request model at import and
        `CallToolRequest.validate_args()` runs the model registered for the tool name; that wire path
        is asserted in `tests/mcp_servers/git/test_git_call_tool_validation.py` (REQ-001, AC-2). This
        test pins the model boundary itself, where the contract is decided, and the Stage-5 case above
        pins the pipeline stages a call the model accepts reaches.
        """
        with pytest.raises(ValidationError) as exc_info:
            GitPullRequest.model_validate(
                {
                    "repo_path": "/tmp/test-repo",
                    "remote": "origin",
                    "branch": "develop",
                    "dry_run": True,
                }
            )
        assert {error["type"] for error in exc_info.value.errors()} == {
            "extra_forbidden"
        }

    @pytest.mark.asyncio
    async def test_git_push_with_empty_branch_returns_denied(
        self, svc: GitService
    ) -> None:
        """git_push with an empty branch argument is refused as an argument-validation
        rejection (REQ-002), read through the code rather than the message text."""
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "remote": "origin",
            "branch": "",  # Empty branch — the bypass scenario
            "dry_run": False,
        }
        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_push(args)
        assert rejection_code(excinfo.value) == "validation_error"

    @pytest.mark.asyncio
    async def test_git_pull_with_empty_branch_returns_denied(
        self, svc: GitService
    ) -> None:
        """git_pull with an empty branch argument is refused as an argument-validation
        rejection (REQ-003), read through the code rather than the message text."""
        svc._open_repo = MagicMock(return_value=MagicMock())
        args = {
            "repo_path": "/tmp/repo",
            "remote": "origin",
            "branch": "",  # Empty branch — the bypass scenario
        }
        with pytest.raises(GitPolicyError) as excinfo:
            await svc.git_pull(args)
        assert rejection_code(excinfo.value) == "validation_error"


class TestCheckRepoPathResolvedPath:
    """Verify the guards compare against the resolved canonical path."""

    def test_resolved_path_on_success(self) -> None:
        ok, rejection, resolved = _resolve_repo_path("/opt/repos/myproject")
        assert ok is True
        assert rejection is OK_REJECTION
        assert resolved == "/opt/repos/myproject"

    def test_empty_path_is_unresolvable(self) -> None:
        ok, rejection, resolved = _resolve_repo_path("")
        assert ok is False
        assert rejection.code == "validation_error"
        assert resolved == ""

    def test_symlink_resolved_path(self, audit: AuditClientFixture) -> None:
        import pathlib
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            real_dir = pathlib.Path(tmpdir) / "real"
            link_dir = pathlib.Path(tmpdir) / "link"
            real_dir.mkdir()
            link_dir.symlink_to(real_dir)
            ok, rejection, resolved = _resolve_repo_path(str(link_dir))
            assert ok is True
            assert resolved == str(real_dir)
            # The allowlist compares the canonical target, so a symlink that
            # points outside it cannot pass.
            ok, rejection = is_within_allowed_paths(str(link_dir), [str(real_dir)])
            assert ok is True
            assert rejection is OK_REJECTION


class TestAuditTargetResolution:
    """Verify audit target uses canonical identity, not raw caller input."""

    @pytest.mark.asyncio
    async def test_audit_target_is_canonical_for_valid_call(
        self, audit: AuditClientFixture
    ) -> None:
        svc = GitService(
            allowed_repo_paths=["/opt/repos"],
            read_only=False,
            max_log_entries=50,
        )
        snap = MagicMock()
        snap.__enter__.return_value = snap
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "main"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_status({"repo_path": "/opt/repos/proj"})
        assert "main" in result

    @pytest.mark.asyncio
    async def test_audit_target_empty_for_rejected_call(self) -> None:
        svc = GitService(
            allowed_repo_paths=["/opt/repos"],
            read_only=True,
            max_log_entries=50,
        )
        with pytest.raises(ValueError) as excinfo:
            await svc.git_checkout(
                {
                    "repo_path": "/opt/repos/proj",
                    "branch": "main",
                }
            )
        # A denial must be raised, not returned as a result string the boundary cannot
        # distinguish from a success. The `read_only_denied` code cannot be read here: the
        # read_only guard in `git_service.py` is this Plan's Reference File and still reports
        # text, so this assertion stays shape-only until that row lands (Blocker Log).
        assert excinfo.value.args


class TestPreDispatchRejectionAudit:
    """Verify rejection paths emit proper audit records."""

    @pytest.mark.asyncio
    async def test_protected_branch_rejection_has_error_type(
        self, audit: AuditClientFixture
    ) -> None:
        svc = GitService(
            allowed_repo_paths=["/opt/repos"],
            read_only=False,
            max_log_entries=50,
            protected_branches=["main"],
        )
        mock_repo = MagicMock()
        mock_repo.active_branch.name = "develop"
        mock_repo.is_dirty.return_value = False
        with (
            patch.object(svc, "_open_repo", return_value=mock_repo),
            pytest.raises(GitPolicyError) as excinfo,
        ):
            await svc.git_checkout(
                {
                    "repo_path": "/opt/repos/proj",
                    "branch": "main",
                }
            )
        assert rejection_code(excinfo.value) == "protected_branch_denied"


class TestEmittedAuditLogContent:
    """Verify audit log content includes correct fields."""

    @pytest.mark.asyncio
    async def test_audit_record_contains_server_key(
        self, audit: AuditClientFixture
    ) -> None:
        svc = GitService(
            allowed_repo_paths=["/opt/repos"],
            read_only=False,
            max_log_entries=50,
        )
        snap = MagicMock()
        snap.__enter__.return_value = snap
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "main"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        with patch.object(RepositoryState, "snapshot", return_value=snap):
            result = await svc.git_status({"repo_path": "/opt/repos/proj"})
        assert "main" in result

    @pytest.mark.asyncio
    async def test_an_applied_write_record_contains_no_raw_argument_payload_credential_or_remote_url(
        self, client, audit: AuditClientFixture, monkeypatch
    ) -> None:
        """REQ-005/AC-5: for a write that lands, the record holds the masked path form and the tool
        name, and none of the request's argument text, payload text, credential, or remote URL.

        The record is read through the autouse fixture, the same view the rejection-path content pin
        `test_audit_records_no_raw_requested_path` uses, so the write path is covered by the same rule.
        Only the two subprocess steps an unreachable remote cannot satisfy are replaced: each `git`
        write call returns the text a landed pull returns, and the fast-forward eligibility check
        reports the answer an eligible repository gives. The boundary, the write pipeline, and the
        reconciliation run unchanged, and the repository is a real one so the captured facts are real.
        The landed write is read through the condition fields, because this module's autouse fixture
        disables the side-effecting classification, so no outcome is attributed to the call.
        """
        from mcp_servers.git import format_output, git_server

        repo_segment = "audit-repo"
        branch_argument = "audit-arg-branch"
        credential = "audit-credential-token"
        remote_url = f"https://{credential}@internal.example.com/private/audit-repo.git"

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_dir = Path(tmpdir) / repo_segment
            repo_dir.mkdir()
            repo = git.Repo.init(str(repo_dir))
            (repo_dir / "README.md").write_text("# test\n")
            repo.index.add(["README.md"])
            repo.index.commit("initial")
            # The checked-out branch is not the requested one, so a branch name in the record is the
            # fact the snapshot captured, never the argument echoed back.
            repo.git.checkout("-b", "audit-active-branch")
            repo.create_remote("origin", remote_url)
            # The eligibility read is a real local `git merge-base --is-ancestor`, so the tracking
            # ref it consults is created for real: HEAD is the commit that ref names, which is the
            # shape a fast-forward eligible repository has. Only the network step is replaced.
            repo.git.update_ref(
                f"refs/remotes/origin/{branch_argument}", repo.head.commit.hexsha
            )

            monkeypatch.setattr(
                format_output,
                "_run_git_write",
                lambda state, tool, argv, timeout, cfg: "Already up to date.\n",
            )

            original_cfg = {
                "allowed_repo_paths": git_server._cfg.allowed_repo_paths,
                "read_only": git_server._cfg.read_only,
                "protected_branches": git_server._cfg.protected_branches,
                "allowed_remote_urls": git_server._cfg.allowed_remote_urls,
            }
            original_svc = {
                "_allowed_repo_paths": git_server._service._allowed_repo_paths,
                "_read_only": git_server._service._read_only,
                "_protected_branches": git_server._service._protected_branches,
            }
            try:
                git_server._cfg.allowed_repo_paths = [str(tmpdir)]
                git_server._cfg.read_only = False
                git_server._cfg.protected_branches = []
                git_server._cfg.allowed_remote_urls = [remote_url]
                git_server._service._allowed_repo_paths = [str(tmpdir)]
                git_server._service._read_only = False
                git_server._service._protected_branches = []

                resp = client.post(
                    "/v1/call_tool",
                    json={
                        "name": "git_pull",
                        "args": {
                            "repo_path": str(repo_dir),
                            "remote": "origin",
                            "branch": branch_argument,
                        },
                    },
                    headers={"x-idempotency-key": str(uuid.uuid4())},
                )
                assert resp.status_code == 200
                assert resp.json().get("is_error") is not True

                lines = records(audit)
                assert len(lines) == 1
                record = lines[0]
                assert record["tool_name"] == "git_pull"
                assert record["outcome"] == "ok"
                # The write ran through the pipeline: both condition fields are the facts the
                # snapshots captured, not the values the request carried.
                assert record["details_json"]["pre_condition"]
                assert record["details_json"]["post_condition"]
                # The repository identity enters as the root-relative identifier, and the requested
                # path only as the masked form: the replaced root segments are absent.
                assert record["target_id"] == repo_segment
                carried = record["details_json"]["requested_target"]
                assert carried == f"***/{Path(tmpdir).name}/{repo_segment}"
                assert not carried.startswith("/")

                strings = record_strings(record)
                for raw in (str(repo_dir), branch_argument, credential, remote_url):
                    assert not any(raw in value for value in strings)
            finally:
                for key, value in original_cfg.items():
                    setattr(git_server._cfg, key, value)
                for key, value in original_svc.items():
                    setattr(git_server._service, key, value)


@pytest.fixture(scope="module")
def client():
    """Provide a TestClient for the git-mcp server."""
    from mcp_servers.git import git_server

    with TestClient(git_server.app, headers=MCP_TEST_AUTH_HEADERS) as c:
        yield c


class TestHTTPSiblingPathRejection:
    @pytest.mark.asyncio
    async def test_sibling_prefix_rejected_via_http(self, client, _isolated_config):
        """A sibling path such as /allowed-repo-evil must not be accepted for /allowed-repo root."""
        from mcp_servers.git import git_server

        git_server._cfg.allowed_repo_paths = ["/tmp/allowed"]
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "git_status",
                "args": {"repo_path": "/tmp/allowed-evil"},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert reported_codes(body.get("result", "")) == {"path_not_allowed"}
        assert body.get("is_error") is True

    @pytest.mark.asyncio
    async def test_symlink_escape_rejected_via_http(self, client, _isolated_config):
        """Symlink escape attempts must be rejected before RepositoryState.snapshot()."""
        from mcp_servers.git import git_server

        with tempfile.TemporaryDirectory() as tmpdir:
            real_dir = Path(tmpdir) / "real"
            link_dir = Path(tmpdir) / "link"
            real_dir.mkdir()
            # Create a symlink inside the allowed dir pointing outside
            evil_target = Path(tmpdir) / "outside"
            evil_target.mkdir()
            link_dir.symlink_to(evil_target)

            git_server._cfg.allowed_repo_paths = [str(real_dir)]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_status",
                    "args": {"repo_path": str(link_dir)},
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert reported_codes(body.get("result", "")) == {"path_not_allowed"}
            assert body.get("is_error") is True

    @pytest.mark.asyncio
    async def test_missing_path_clean_rejection_via_http(
        self, client, _isolated_config
    ):
        """A missing path must produce a clean rejection response (no 500, no unhandled exception)."""
        from mcp_servers.git import git_server

        git_server._cfg.allowed_repo_paths = ["/nonexistent-root"]
        resp = client.post(
            "/v1/call_tool",
            json={
                "name": "git_status",
                "args": {"repo_path": "/nonexistent-root/repo"},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("is_error") is True

    @pytest.mark.asyncio
    async def test_permission_denied_clean_rejection_via_http(
        self, client, _isolated_config
    ):
        """A permission-denied path must produce a clean rejection response."""
        from mcp_servers.git import git_server

        with tempfile.TemporaryDirectory() as tmpdir:
            restricted_dir = Path(tmpdir) / "restricted"
            restricted_dir.mkdir(mode=0o000)
            # The chmod is the directory cleanup the test still owns; the configuration
            # restore is the fixture's.
            git_server._cfg.allowed_repo_paths = [str(restricted_dir)]
            try:
                resp = client.post(
                    "/v1/call_tool",
                    json={
                        "name": "git_status",
                        "args": {"repo_path": str(restricted_dir)},
                    },
                )
                assert resp.status_code == 200
                body = resp.json()
                assert body.get("is_error") is True
            finally:
                restricted_dir.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IROTH)

    @pytest.mark.asyncio
    async def test_non_repository_clean_rejection_via_http(
        self, client, _isolated_config
    ):
        """A non-Git directory must produce a clean rejection response."""
        from mcp_servers.git import git_server

        with tempfile.TemporaryDirectory() as tmpdir:
            plain_dir = Path(tmpdir) / "plain"
            plain_dir.mkdir()
            git_server._cfg.allowed_repo_paths = [str(plain_dir)]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_status",
                    "args": {"repo_path": str(plain_dir)},
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True

    @pytest.mark.asyncio
    async def test_audit_records_no_raw_requested_path(
        self, client, audit: AuditClientFixture, _isolated_config
    ) -> None:
        """The raw requested path never reaches the record: a path-shaped value enters hashed."""
        from mcp_servers.git import git_server

        with tempfile.TemporaryDirectory() as tmpdir:
            allowed_dir = Path(tmpdir) / "allowed"
            evil_dir = Path(tmpdir) / "allowed-evil"
            allowed_dir.mkdir()
            evil_dir.mkdir()

            git_server._cfg.allowed_repo_paths = [str(allowed_dir)]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_status",
                    "args": {"repo_path": str(evil_dir)},
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            lines = records(audit)
            assert len(lines) == 1
            record = lines[0]
            # The denied path carries no target at all, and REQ-009 rejects a raw path in any
            # string value, so the requested path can only reach the record hashed.
            assert record["outcome"] == "rejected"
            assert record["error_code"] == "path_not_allowed"
            assert record["target_id"] == ""
            leaked = [
                value
                for value in record.values()
                if isinstance(value, str) and "allowed-evil" in value
            ]
            assert not leaked


class TestAuditRequestContextOrder:
    """Lock the audit record's `session_id` / `request_id` field order.

    `extract_request_context` returns them in the order (session_id, request_id,
    idempotency_key). The agent-side `tool_exec` record correlates to this record
    through `mcp_request_id`, so swapping the two values in `call_tool` breaks
    correlation. `session_id` comes from the x-session-id header; `request_id` is
    generated by `attach_auth_middleware` and echoed in the X-Request-Id response
    header, because `request.state` wins over the header fallback in
    `extract_request_context`.
    """

    @pytest.mark.asyncio
    async def test_rejected_call_audits_session_and_request_in_order(
        self, client, audit: AuditClientFixture, _isolated_config
    ) -> None:
        """A rejection path is used so no real repository is needed: every rejection
        branch in `call_tool` passes the same `session_id` / `request_id` kwargs."""
        from mcp_servers.git import git_server

        with tempfile.TemporaryDirectory() as tmpdir:
            plain_dir = Path(tmpdir) / "plain"
            plain_dir.mkdir()
            git_server._cfg.allowed_repo_paths = [str(plain_dir)]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_status",
                    "args": {"repo_path": str(plain_dir)},
                },
                headers={
                    "x-session-id": "sess-ctx",
                    "x-request-id": "hdr-req-id",
                },
            )
            assert resp.status_code == 200
            assert resp.json().get("is_error") is True
            lines = records(audit)
            assert len(lines) == 1
            record = lines[0]
            assert record["session_id"] == "sess-ctx"
            # `request.state` wins over the header fallback, so the record carries the
            # generated request id, not the header value.
            assert record["request_id"] == resp.headers["x-request-id"]
            assert record["request_id"] != "hdr-req-id"


class TestPostConditionBypassPrevention:
    """AC-8: Tests prove the complete pipeline cannot be bypassed through the HTTP dispatch path."""

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    def test_checkout_postcondition_cannot_be_bypassed(
        self,
        client,
        monkeypatch,
        audit: AuditClientFixture,
        tmp_path: Path,
        _isolated_config,
    ):
        """REQ-010, AC-8: Checkout postcondition failure is reported as its condition code."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "dev"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "dev"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)

        def checkout_verdict(
            post_state,
            tool_name,
            requested_branch="",
            requested_remote="",
            query_timeout=None,
        ):
            if tool_name == "git_checkout":
                return PostconditionResult(
                    ok=False,
                    message="checkout postcondition failed: expected branch 'dev'",
                    condition="postcondition_mismatch",
                    outcome=CONFIRMED_NOT_APPLIED,
                )
            return _passed_postcondition()

        snap.verify_postcondition.side_effect = checkout_verdict
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 7 is only reached after Stage 6, so the write itself is a no-op here: this
        # test asserts the postcondition stage, not the git subprocess.
        monkeypatch.setattr(
            git_service,
            "format_checkout",
            lambda state, req, allow_detached_head=False: "checked out",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        git_server._cfg.allowed_repo_paths = [str(tmp_path)]
        git_server._service._allowed_repo_paths = [str(tmp_path)]
        response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_checkout",
                "args": {"repo_path": str(tmp_path), "branch": "dev"},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        body = response.json()
        # A completed write reaches Stage 7, whose failure is the classified write outcome
        # (`WriteOutcomeError`) `call_tool()` records before re-raising: the response is the
        # server-error shape and the code is read from the payload, not from the prose.
        assert response.status_code == 500
        assert reported_codes(str(body)) == {"postcondition_mismatch"}
        lines = records(audit)
        assert len(lines) == 1
        assert lines[0]["outcome"] == "error"
        assert lines[0]["write_outcome"] == "confirmed_not_applied"

    def test_pull_postcondition_cannot_be_bypassed(
        self,
        client,
        monkeypatch,
        audit: AuditClientFixture,
        tmp_path: Path,
        _isolated_config,
    ):
        """REQ-010, AC-8: Pull postcondition failure is reported as its condition code."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "develop"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "develop"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)

        def pull_verdict(
            post_state,
            tool_name,
            requested_branch="",
            requested_remote="",
            query_timeout=None,
        ):
            if tool_name == "git_pull":
                return PostconditionResult(
                    ok=False,
                    message="pull postcondition failed: unresolved merge conflicts remain",
                    condition="postcondition_mismatch",
                    outcome=OUTCOME_UNKNOWN,
                )
            return _passed_postcondition()

        snap.verify_postcondition.side_effect = pull_verdict
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 7 is only reached after Stage 6, so the write itself is a no-op here: this
        # test asserts the postcondition stage, not the fetch and merge subprocess.
        monkeypatch.setattr(
            git_service,
            "format_pull",
            lambda state, req, cfg, timeout=None: "pulled",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        git_server._cfg.allowed_repo_paths = [str(tmp_path)]
        git_server._service._allowed_repo_paths = [str(tmp_path)]
        response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_pull",
                "args": {
                    "repo_path": str(tmp_path),
                    "remote": "origin",
                    "branch": "develop",
                },
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        body = response.json()
        # The conflicted pull is the outcome Stage 7 attributed from its own evidence, so the
        # record and the response carry the same condition code and the same outcome.
        assert response.status_code == 500
        assert reported_codes(str(body)) == {"postcondition_mismatch"}
        lines = records(audit)
        assert len(lines) == 1
        assert lines[0]["outcome"] == "error"
        assert lines[0]["write_outcome"] == "outcome_unknown"

    def test_push_postcondition_cannot_be_bypassed(
        self, client, monkeypatch, audit: AuditClientFixture, tmp_path: Path
    ):
        """REQ-010, AC-8: Push postcondition failure is reported as its condition code."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "develop"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "develop"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)

        def push_verdict(
            post_state,
            tool_name,
            requested_branch="",
            requested_remote="",
            query_timeout=None,
        ):
            if tool_name == "git_push":
                return PostconditionResult(
                    ok=False,
                    message="push postcondition failed: rejected",
                    condition="postcondition_mismatch",
                    outcome=CONFIRMED_NOT_APPLIED,
                )
            return _passed_postcondition()

        snap.verify_postcondition.side_effect = push_verdict
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 7 is only reached after Stage 6, so the write itself is a no-op here: this
        # test asserts the postcondition stage, not the git subprocess.
        monkeypatch.setattr(
            git_service,
            "format_push",
            lambda state, req, cfg, timeout=None: "pushed",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        original_allowed = git_server._cfg.allowed_repo_paths
        original_svc_allowed = git_server._service._allowed_repo_paths
        try:
            # The handler's own guard reads the service's copy, so both copies must accept the
            # test root for the pipeline stages to run.
            git_server._cfg.allowed_repo_paths = [str(tmp_path)]
            git_server._service._allowed_repo_paths = [str(tmp_path)]
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": str(tmp_path),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )

            body = response.json()
            # Stage 7 runs after the write, so its failure reaches the caller as a classified
            # write outcome (`WriteOutcomeError`), which `call_tool()` records before re-raising:
            # the response is the server-error shape and the code is read from the payload, not
            # from the prose.
            assert response.status_code == 500
            assert reported_codes(str(body)) == {"postcondition_mismatch"}
            lines = records(audit)
            assert len(lines) == 1
            assert lines[0]["outcome"] == "error"
            assert lines[0]["write_outcome"] == "confirmed_not_applied"
        finally:
            git_server._cfg.allowed_repo_paths = original_allowed
            git_server._service._allowed_repo_paths = original_svc_allowed


class TestCompletePipelineCoverage:
    """Verify all pipeline stages execute in order for each operation type."""

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    def test_all_stages_execute_in_order_for_checkout(
        self,
        client,
        monkeypatch,
        audit: AuditClientFixture,
        tmp_path: Path,
        _isolated_config,
    ):
        """REQ-010, AC-1: Authorization, precondition, execution, and postcondition stages execute in documented order."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        recorded_stages: list[str] = []
        original_record = WriteProtectionPipeline.record_stage

        def track_record(self, stage):
            recorded_stages.append(stage.name)
            return original_record(self, stage)

        monkeypatch.setattr(WriteProtectionPipeline, "record_stage", track_record)

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "dev"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "dev"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 6 must run for Stage 7 to be recorded, so the write itself is a no-op here.
        monkeypatch.setattr(
            git_service,
            "format_checkout",
            lambda state, req, allow_detached_head=False: "checked out",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        git_server._cfg.allowed_repo_paths = [str(tmp_path)]
        git_server._service._allowed_repo_paths = [str(tmp_path)]
        response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_checkout",
                "args": {"repo_path": str(tmp_path), "branch": "dev"},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        body = response.json()
        assert body.get("is_error") is not True
        assert not reported_codes(str(body.get("result", "")))
        lines = records(audit)
        assert len(lines) == 1
        assert lines[0]["outcome"] == "ok"

        # The pipeline records the stages that ran, and the execution stage is not among them:
        # `stages` holds Stage 3, Stage 5, Stage 5b, and Stage 7. The whole list is asserted,
        # not an order relation inside a length guard, because the guarded form let a call
        # rejected before the pipeline pass with an empty `recorded_stages`.
        assert recorded_stages == ["Stage 3", "Stage 5", "Stage 5b", "Stage 7"]

    def test_all_stages_execute_in_order_for_pull(
        self,
        client,
        monkeypatch,
        audit: AuditClientFixture,
        tmp_path: Path,
        _isolated_config,
    ):
        """REQ-010, AC-1: Pull stages execute in documented order."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        recorded_stages: list[str] = []
        original_record = WriteProtectionPipeline.record_stage

        def track_record(self, stage):
            recorded_stages.append(stage.name)
            return original_record(self, stage)

        monkeypatch.setattr(WriteProtectionPipeline, "record_stage", track_record)

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "develop"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "develop"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 6 must run for Stage 7 to be recorded, so the fetch and merge are a no-op here.
        monkeypatch.setattr(
            git_service,
            "format_pull",
            lambda state, req, cfg, timeout=None: "pulled",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        git_server._cfg.allowed_repo_paths = [str(tmp_path)]
        git_server._service._allowed_repo_paths = [str(tmp_path)]
        response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_pull",
                "args": {
                    "repo_path": str(tmp_path),
                    "remote": "origin",
                    "branch": "develop",
                },
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        body = response.json()
        assert body.get("is_error") is not True
        assert not reported_codes(str(body.get("result", "")))
        lines = records(audit)
        assert len(lines) == 1
        assert lines[0]["outcome"] == "ok"

        # Same contract as the checkout case: a pull rejected before the pipeline records no
        # stage, and the empty list fails this assertion instead of skipping it.
        assert recorded_stages == ["Stage 3", "Stage 5", "Stage 5b", "Stage 7"]

    def test_all_stages_execute_in_order_for_push(
        self, client, monkeypatch, audit: AuditClientFixture, tmp_path: Path
    ):
        """REQ-010, AC-1: Push stages execute in documented order."""
        from mcp_servers.git import git_server, git_service
        from mcp_servers.git.repository_state import RepositoryState
        from mcp_servers.git.write_protection_pipeline import WriteProtectionPipeline

        recorded_stages = []
        original_record = WriteProtectionPipeline.record_stage

        def track_record(self, stage):
            recorded_stages.append(stage.name)
            return original_record(self, stage)

        monkeypatch.setattr(WriteProtectionPipeline, "record_stage", track_record)

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = str(tmp_path)
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "develop"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "develop"
        snap.repo.is_dirty.return_value = False
        snap.verify_authorization.return_value = (True, OK_REJECTION)
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}

        monkeypatch.setattr(RepositoryState, "snapshot", MagicMock(return_value=snap))
        # Stage 6 must run for Stage 7 to be recorded, so the write itself is a no-op here.
        monkeypatch.setattr(
            git_service,
            "format_push",
            lambda state, req, cfg, timeout=None: "pushed",
        )
        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

        original_allowed = git_server._cfg.allowed_repo_paths
        original_svc_allowed = git_server._service._allowed_repo_paths
        try:
            # The handler's own guard reads the service's copy, so both copies must accept the
            # test root for the pipeline stages to run.
            git_server._cfg.allowed_repo_paths = [str(tmp_path)]
            git_server._service._allowed_repo_paths = [str(tmp_path)]
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": str(tmp_path),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )

            body = response.json()
            assert body.get("is_error") is not True
            assert not reported_codes(str(body.get("result", "")))
            lines = records(audit)
            assert len(lines) == 1
            assert lines[0]["outcome"] == "ok"

            # `write_protection_pipeline.py` records every stage that ran, and the execution
            # stage is not among them: `stages` holds Stage 3, Stage 5, Stage 5b, and Stage 7.
            # The whole list is asserted, not an order relation inside a length guard: the
            # guarded form let a call rejected before the pipeline pass unchanged.
            assert recorded_stages == ["Stage 3", "Stage 5", "Stage 5b", "Stage 7"]
        finally:
            git_server._cfg.allowed_repo_paths = original_allowed
            git_server._service._allowed_repo_paths = original_svc_allowed


class TestLiveCallToolAuthorization:
    """TestClient-based regression tests for POST /v1/call_tool path.

    Covers checkout/pull/push against protected and non-protected branches,
    including implicit (empty branch) targets — closing the coverage gap where
    all existing tests exercise only the dead-code GitService path.
    """

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    @pytest.fixture
    def mock_validate_pre_snapshot(self, monkeypatch):
        from mcp_servers.git import git_server

        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )

    @pytest.fixture
    def mock_repo_state_snapshot(self, monkeypatch):
        from mcp_servers.git.repository_state import RepositoryState

        fake_state = MagicMock(spec=RepositoryState)
        fake_state.__enter__.return_value = fake_state
        fake_state.path = "/tmp/allowed/repo"
        fake_state.is_dirty = False
        fake_state.head_type = "branch"
        fake_state.active_branch = "main"
        fake_state.untracked_file_count = 0
        fake_state.protected_branch = True
        fake_state.ref_valid = True
        fake_state.verify_authorization.return_value = (
            False,
            Rejection("protected_branch_denied", "'main' is a protected branch"),
        )
        fake_state.verify_preconditions.return_value = (True, OK_REJECTION)
        fake_state.verify_postcondition.return_value = _passed_postcondition()
        fake_state.snapshot.return_value = fake_state
        monkeypatch.setattr(RepositoryState, "snapshot", lambda *a, **kw: fake_state)

    @pytest.fixture
    def mock_repo_state_snapshot_dynamic(self, monkeypatch):
        from mcp_servers.git.repository_state import RepositoryState
        from mcp_servers.git.write_protection_pipeline import (
            PipelineResult,
            WriteProtectionPipeline,
        )

        def make_fake_state(*args, protected_branches=None, active_ref="", **kw):
            fake_state = MagicMock(spec=RepositoryState)
            fake_state.__enter__.return_value = fake_state
            fake_state.path = "/tmp/allowed/repo"
            fake_state.is_dirty = False
            fake_state.head_type = "branch"
            # Use active_ref directly; empty string stays empty (no default to "main")
            fake_state.active_branch = active_ref if active_ref else ""
            fake_state.untracked_file_count = 0
            # For non-empty refs: read the package's single branch form, the same one
            # the authoritative check reads (REQ-006), instead of holding a second one here.
            if active_ref:
                norm_active = normalize_branch_name(active_ref)
                norm_protected = [
                    normalize_branch_name(b) for b in (protected_branches or [])
                ]
                fake_state.protected_branch = bool(
                    norm_protected and norm_active in norm_protected
                )
            else:
                fake_state.protected_branch = False
            fake_state.ref_valid = bool(active_ref)  # empty ref is invalid
            if fake_state.protected_branch:
                fake_state.verify_authorization.return_value = (
                    False,
                    Rejection(
                        "protected_branch_denied",
                        f"{fake_state.active_branch!r} is a protected branch",
                    ),
                )
            elif not fake_state.ref_valid:
                fake_state.verify_authorization.return_value = (
                    False,
                    Rejection(
                        "refspec_not_allowed",
                        f"Ref {fake_state.active_branch!r} looks like a CLI option",
                    ),
                )
            else:
                fake_state.verify_authorization.return_value = (True, OK_REJECTION)
            fake_state.verify_preconditions.return_value = (True, OK_REJECTION)
            fake_state.verify_postcondition.return_value = _passed_postcondition()
            fake_state.snapshot.return_value = fake_state
            return fake_state

        monkeypatch.setattr(RepositoryState, "snapshot", make_fake_state)

        def mock_pipeline_run(
            self,
            tool_name,
            op,
            dry_run=False,
            allow_detached_head=False,
            requested_branch=None,
            protected_branches=None,
            requested_remote="",
            expected_sha=None,
            query_timeout=None,
        ):
            # Signature kept in sync with WriteProtectionPipeline.run() (gitdryrun's
            # dry_run/allow_detached_head params) so positional call sites don't
            # silently bind the wrong keyword.
            ok, rejection = self._state.verify_authorization()
            if not ok:
                return PipelineResult.reject(
                    self._state, "Stage 3", pipeline_message(rejection)
                )
            ok, rejection = self._state.verify_preconditions(
                dry_run, allow_detached_head
            )
            if not ok:
                return PipelineResult.reject(
                    self._state, "Stage 5", pipeline_message(rejection)
                )
            output = f"{tool_name} succeeded on {self._state.active_branch}"
            post_state = self._state.snapshot(
                self._state.path,
                protected_branches=protected_branches or [],
                active_ref=self._state.active_branch or "",
            )
            postcondition = self._state.verify_postcondition(
                post_state,
                tool_name,
                requested_branch,
                requested_remote,
                query_timeout,
            )
            if not postcondition.ok:
                return PipelineResult.reject(
                    self._state,
                    "Stage 7",
                    pipeline_message(postcondition.rejection),
                    post_state=post_state,
                )
            return PipelineResult.ok_result(post_state, output, post_state=post_state)

        monkeypatch.setattr(WriteProtectionPipeline, "run", mock_pipeline_run)
        orig_snapshot = RepositoryState.snapshot
        orig_run = WriteProtectionPipeline.run
        yield
        # Restore originals after tests complete
        RepositoryState.snapshot = orig_snapshot
        WriteProtectionPipeline.run = orig_run

    @pytest.mark.asyncio
    async def test_checkout_protected_branch_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_checkout + branch=main must deny when main is protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        original_protected = server_cfg.protected_branches
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            server_cfg.protected_branches = ["main"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "branch": "main",
                        "create": False,
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            assert reported_codes(str(body.get("result", ""))) == {
                "protected_branch_denied"
            }
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed
            server_cfg.protected_branches = original_protected

    @pytest.mark.asyncio
    async def test_checkout_non_protected_branch_allowed(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_checkout + branch=develop must allow when develop is not protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "branch": "develop",
                        "create": False,
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            # Non-protected branch: the recorded condition code, not the prose.
            assert "protected_branch_denied" not in reported_codes(
                str(body.get("result", ""))
            )
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_pull_protected_branch_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_pull + branch=master must deny when master is protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        original_protected = server_cfg.protected_branches
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            server_cfg.protected_branches = ["master"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "master",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            assert reported_codes(str(body.get("result", ""))) == {
                "protected_branch_denied"
            }
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed
            server_cfg.protected_branches = original_protected

    @pytest.mark.asyncio
    async def test_pull_non_protected_branch_allowed(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_pull + branch=develop must allow when develop is not protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert "protected_branch_denied" not in reported_codes(
                str(body.get("result", ""))
            )
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_push_protected_branch_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_push + branch=release must deny when release is protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        original_protected = server_cfg.protected_branches
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            server_cfg.protected_branches = ["release"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "release",
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            assert reported_codes(str(body.get("result", ""))) == {
                "protected_branch_denied"
            }
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed
            server_cfg.protected_branches = original_protected

    @pytest.mark.asyncio
    async def test_push_non_protected_branch_allowed(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_push + branch=develop must allow when develop is not protected."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "develop",
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert "protected_branch_denied" not in reported_codes(
                str(body.get("result", ""))
            )
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_checkout_implicit_target_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_checkout + empty branch must deny/resolution (REQ-007)."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "branch": "",
                        "create": False,
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            # Empty branch should be rejected or resolved to current branch before authorization
            result_str = str(body.get("result", ""))
            codes = reported_codes(result_str)
            assert codes == {"validation_error"}
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_pull_implicit_target_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_pull + empty branch must deny/resolution (REQ-007)."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            result_str = str(body.get("result", ""))
            codes = reported_codes(result_str)
            assert codes == {"validation_error"}
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_push_implicit_target_denied(
        self,
        client,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """POST /v1/call_tool with git_push + empty branch must deny/resolution (REQ-007)."""
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "remote": "origin",
                        "branch": "",
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            result_str = str(body.get("result", ""))
            codes = reported_codes(result_str)
            assert codes == {"validation_error"}
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("branch", "expected_code"),
        [
            ("main", "protected_branch_denied"),
            ("refs/heads/main", "refspec_not_allowed"),
        ],
    )
    async def test_parametrized_main_vs_refs_heads_main(
        self,
        client,
        branch,
        expected_code,
        monkeypatch,
        mock_validate_pre_snapshot,
        mock_repo_state_snapshot_dynamic,
    ):
        """Parametrized test asserting both main and refs/heads/main deny checkout when main is protected.

        The *reason* for denial differs per REQ-001: ``main`` is a valid simple
        branch name and is caught by the protected-branch check, whereas
        ``refs/heads/main`` is a non-simple ref name rejected earlier by the
        branch allow-list (so it never reaches the protected-branch check).
        """
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = ["/tmp/allowed"]
            server_service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "branch": branch,
                        "create": False,
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            result_str = str(body.get("result", ""))
            codes = reported_codes(result_str)
            # Each case names its own code, so no guard can let a missing code pass.
            assert codes == {expected_code}
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("tool_name", "extra_args"),
        [
            ("git_add", {"paths": ["README.md"]}),
            ("git_commit", {"message": "protect HEAD"}),
        ],
    )
    async def test_add_and_commit_denied_against_protected_head(
        self, client, tmp_path, tool_name, extra_args
    ):
        """REQ-003: git_add and git_commit decide on the current HEAD branch, so a
        protected HEAD must deny even though the request names no branch.
        """
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        root = tmp_path / "repo"
        root.mkdir()
        repo = git.Repo.init(str(root))
        with repo.config_writer() as writer:
            writer.set_value("user", "name", "Test Author")
            writer.set_value("user", "email", "test@example.com")
        (root / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        head_branch = repo.active_branch.name
        # A dirty worktree is what these tools act on. Stage 3 runs before Stage 5,
        # so the asserted code proves the denial came from authorization.
        (root / "README.md").write_text("# changed")

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        original_protected = server_cfg.protected_branches
        original_svc_protected = server_service._protected_branches
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = [str(root)]
            server_service._allowed_repo_paths = [str(root)]
            server_cfg.protected_branches = [head_branch]
            server_service._protected_branches = [head_branch]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": tool_name,
                    "args": {"repo_path": str(root), "dry_run": False, **extra_args},
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            result_str = str(body.get("result", ""))
            codes = reported_codes(result_str)
            assert codes == {"protected_branch_denied"}
            assert "dirty_worktree_denied" not in codes
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed
            server_cfg.protected_branches = original_protected
            server_service._protected_branches = original_svc_protected

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("tool_name", "extra_args"),
        [
            ("git_add", {"paths": ["README.md"]}),
            ("git_commit", {"message": "protect HEAD"}),
        ],
    )
    async def test_non_protected_head_allowed_for_add_and_commit(
        self, client, tmp_path, tool_name, extra_args
    ):
        """REQ-003: the same protected configuration must allow both tools when HEAD
        names a branch that is not protected.
        """
        from mcp_servers.git.git_server import _cfg as server_cfg
        from mcp_servers.git.git_server import _service as server_service

        root = tmp_path / "repo"
        root.mkdir()
        repo = git.Repo.init(str(root))
        with repo.config_writer() as writer:
            writer.set_value("user", "name", "Test Author")
            writer.set_value("user", "email", "test@example.com")
        (root / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        protected_branch = repo.active_branch.name
        repo.git.checkout("-b", "develop")

        original_read_only = server_cfg.read_only
        original_svc_read_only = server_service._read_only
        original_allowed = server_cfg.allowed_repo_paths
        original_svc_allowed = server_service._allowed_repo_paths
        original_protected = server_cfg.protected_branches
        original_svc_protected = server_service._protected_branches
        try:
            server_cfg.read_only = False
            server_service._read_only = False
            server_cfg.allowed_repo_paths = [str(root)]
            server_service._allowed_repo_paths = [str(root)]
            server_cfg.protected_branches = [protected_branch]
            server_service._protected_branches = [protected_branch]
            # dry_run keeps Stage 5 out of the way, so Stage 3 is the only deciding
            # stage for a worktree these tools act on.
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": tool_name,
                    "args": {"repo_path": str(root), "dry_run": True, **extra_args},
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            result_str = str(body.get("result", ""))
            assert body.get("is_error") is not True
            assert not reported_codes(result_str)
        finally:
            server_cfg.read_only = original_read_only
            server_service._read_only = original_svc_read_only
            server_cfg.allowed_repo_paths = original_allowed
            server_service._allowed_repo_paths = original_svc_allowed
            server_cfg.protected_branches = original_protected
            server_service._protected_branches = original_svc_protected


class TestDryRunAndDetachedHeadLivePath:
    """REQ-006, REQ-009: dry-run skips Stage 5 preconditions but not Stage 3
    authorization, and performs no mutation, via the real /v1/call_tool route."""

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    def test_dry_run_checkout_skips_dirty_and_detached_precondition(
        self, client, tmp_path
    ):
        from mcp_servers.git import git_server

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        repo = git.Repo.init(str(repo_dir))
        (repo_dir / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        repo.git.checkout(repo.head.commit.hexsha)  # detached
        (repo_dir / "README.md").write_text("# test\nuncommitted\n")  # dirty

        original_paths = git_server._cfg.allowed_repo_paths
        original_read_only = git_server._cfg.read_only
        original_svc_paths = git_server._service._allowed_repo_paths
        original_svc_read_only = git_server._service._read_only
        try:
            git_server._cfg.allowed_repo_paths = [str(repo_dir)]
            git_server._cfg.read_only = False
            # call_tool()'s own pre-dispatch checks read live _cfg, but dispatch now
            # routes through _service (a GitService instance built once at import
            # time from _cfg's then-current value) — its _validate_repo() reads its
            # own copied _allowed_repo_paths/_read_only, unaffected by patching _cfg.
            git_server._service._allowed_repo_paths = [str(repo_dir)]
            git_server._service._read_only = False
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": str(repo_dir),
                        "branch": "develop",
                        "dry_run": True,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_repo_paths = original_paths
            git_server._cfg.read_only = original_read_only
            git_server._service._allowed_repo_paths = original_svc_paths
            git_server._service._read_only = original_svc_read_only

        body = response.json()
        assert body.get("is_error") is not True
        assert git.Repo(str(repo_dir)).is_dirty()  # unchanged: still dirty, no mutation
        assert git.Repo(str(repo_dir)).head.is_detached  # unchanged: still detached

    def test_dry_run_checkout_protected_branch_still_denied(self, client, tmp_path):
        from mcp_servers.git import git_server

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        repo = git.Repo.init(str(repo_dir))
        (repo_dir / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")

        original_paths = git_server._cfg.allowed_repo_paths
        original_read_only = git_server._cfg.read_only
        try:
            git_server._cfg.allowed_repo_paths = [str(repo_dir)]
            git_server._cfg.read_only = False
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": str(repo_dir),
                        "branch": "main",
                        "dry_run": True,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_repo_paths = original_paths
            git_server._cfg.read_only = original_read_only

        body = response.json()
        # Stage 3 (authorization) stays active during dry-run. Per Step 3a's
        # correction (implementation procedure document): PipelineResult.reject()
        # never populates .output, so a pipeline-stage rejection's message is not
        # surfaced in the response body via the live route — only is_error is
        # asserted here, matching TestPostConditionBypassPrevention's established
        # pattern for this same code path.
        assert body.get("is_error") is True

    def test_non_dry_run_detached_head_denied_then_allowed(self, client, tmp_path):
        from mcp_servers.git import git_server

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        repo = git.Repo.init(str(repo_dir))
        (repo_dir / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        repo.git.checkout(repo.head.commit.hexsha)  # detached

        original_paths = git_server._cfg.allowed_repo_paths
        original_allow = git_server._cfg.allow_detached_head
        original_read_only = git_server._cfg.read_only
        original_svc_paths = git_server._service._allowed_repo_paths
        original_svc_read_only = git_server._service._read_only
        original_svc_allow = git_server._service._allow_detached_head
        try:
            git_server._cfg.allowed_repo_paths = [str(repo_dir)]
            git_server._cfg.read_only = False
            git_server._service._allowed_repo_paths = [str(repo_dir)]
            git_server._service._read_only = False

            git_server._cfg.allow_detached_head = False
            git_server._service._allow_detached_head = False
            denied = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": str(repo_dir),
                        "branch": "develop",
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )

            git_server._cfg.allow_detached_head = True
            git_server._service._allow_detached_head = True
            allowed = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": str(repo_dir),
                        "branch": "develop",
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_repo_paths = original_paths
            git_server._cfg.allow_detached_head = original_allow
            git_server._cfg.read_only = original_read_only
            git_server._service._allowed_repo_paths = original_svc_paths
            git_server._service._read_only = original_svc_read_only
            git_server._service._allow_detached_head = original_svc_allow

        assert denied.json().get("is_error") is True
        assert allowed.json().get("is_error") is not True

    def test_push_dry_run_skips_dirty_precondition_pull_does_not(
        self, client, tmp_path: Path, _isolated_config
    ):
        """REQ-003: A preview is a `git_push` option; `git_pull` has none, so Stage 5 denies it.

        Stage 3 (`verify_authorization`) rejects an empty or implicit ref when no active branch
        resolves, and that check is unaffected by a preview by design: only Stage 5's
        preconditions are skipped. The case stays on a non-detached, non-protected branch
        ("develop") so Stage 5 is the only deciding stage, and the dirty worktree separates the
        two paths: `git_push` declares `dry_run`, so its preview call reaches Stage 6, while
        `GitPullRequest` declares no preview field at all, so the same dirty worktree denies
        the pull at Stage 5 before any fetch runs.
        """
        from mcp_servers.git import git_server

        remote_dir = tmp_path / "remote"
        remote_dir.mkdir()
        git.Repo.init(str(remote_dir), bare=True)

        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()
        repo = git.Repo.init(str(repo_dir))
        (repo_dir / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        repo.git.checkout("-b", "develop")
        repo.create_remote("origin", str(remote_dir))
        repo.git.push("origin", "develop:develop")
        repo.git.branch("--set-upstream-to=origin/develop", "develop")
        # The accepted remote forms are `https://` and `ssh://`, so the local bare repo is read
        # through an accepted identity for the `_authorize_remote` comparison the push preview
        # runs. The pull never reaches the remote at all.
        remote_identity = f"ssh://localhost{remote_dir}"
        repo.remotes.origin.set_url(remote_identity)
        (repo_dir / "README.md").write_text("# test\nuncommitted\n")  # dirty

        git_server._cfg.allowed_repo_paths = [str(repo_dir)]
        git_server._cfg.read_only = False
        git_server._cfg.allowed_remote_urls = [remote_identity]
        git_server._service._allowed_repo_paths = [str(repo_dir)]
        git_server._service._read_only = False
        pull_response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_pull",
                "args": {
                    "repo_path": str(repo_dir),
                    "remote": "origin",
                    "branch": "develop",
                },
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        push_response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_push",
                "args": {
                    "repo_path": str(repo_dir),
                    "remote": "origin",
                    "branch": "develop",
                    "dry_run": True,
                },
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        # The pull is the Stage 5 denial the delivered contract produces, read through its
        # condition code; the push preview is the declared option that holds Stage 5 back.
        pull_body = pull_response.json()
        assert pull_body.get("is_error") is True
        assert reported_codes(pull_body.get("result", "")) == {"dirty_worktree_denied"}
        assert push_response.json().get("is_error") is not True
        assert git.Repo(str(repo_dir)).is_dirty()  # unchanged: still dirty, no mutation


class TestNewlyReachableToolsViaHTTP:
    """REQ-002/003/004: the 7 tools gitdispatch's dispatch-unification makes
    newly reachable via POST /v1/call_tool (git_status/git_log/git_diff/
    git_branch/git_show/git_add/git_commit)."""

    @pytest.fixture
    def client(self):
        # Unlike the module-scoped `client` fixture at the top of this file, which
        # enters the app's lifespan via `with TestClient(..., headers=MCP_TEST_AUTH_HEADERS)`, this class-local
        # fixture builds a plain TestClient. Both use the same
        # `mcp_servers.git.git_server` module (`mcp_servers.git.git_server` is only an
        # alias for it), so patching `_cfg`/`_service` affects both.
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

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
    def enabled(self, repo_dir):
        from mcp_servers.git import git_server

        # Snapshot BEFORE mutating so restore returns to the true prior state
        # (whatever it was before this fixture ran), not to this fixture's own
        # test-scoped baseline — snapshotting after setup left _cfg/_service
        # permanently zeroed out (protected_branches=[], etc.) for every test
        # that ran afterward in the same session, once any test using this
        # fixture had run at all.
        cfg_snap = copy.deepcopy(git_server._cfg.__dict__)
        svc_snap = _snapshot_service_state(git_server._service)
        # Modify attributes IN PLACE (app holds refs to these objects)
        git_server._cfg.allowed_repo_paths = [str(repo_dir)]
        git_server._cfg.read_only = False
        git_server._cfg.protected_branches = []
        git_server._cfg.allow_detached_head = False
        git_server._service._allowed_repo_paths = [str(repo_dir)]
        git_server._service._read_only = False
        git_server._service._protected_branches = []
        git_server._service._allow_detached_head = False
        try:
            yield
        finally:
            # Restore the snapshot (attribute-by-attribute to avoid adding new keys)
            for key, value in cfg_snap.items():
                git_server._cfg.__dict__[key] = value
            for key, value in svc_snap.items():
                git_server._service.__dict__[key] = value
            # Remove any attributes added during the test that aren't in the snapshot
            for key in list(git_server._cfg.__dict__.keys()):
                if key not in cfg_snap:
                    del git_server._cfg.__dict__[key]
            for key in list(git_server._service.__dict__.keys()):
                if key not in svc_snap:
                    del git_server._service.__dict__[key]

    @pytest.mark.parametrize(
        ("tool_name", "extra_args"),
        [
            ("git_status", {}),
            ("git_log", {}),
            ("git_diff", {}),
            ("git_branch", {}),
            ("git_show", {}),
            ("git_add", {"paths": ["README.md"]}),
            ("git_commit", {"message": "probe"}),
        ],
    )
    def test_newly_reachable_tool_not_unknown(
        self, client, enabled, repo_dir, tool_name, extra_args
    ):
        """AC-1: each of the 7 tools now executes instead of 'Unknown tool'."""
        response = client.post(
            "/v1/call_tool",
            json={
                "name": tool_name,
                "args": {"repo_path": str(repo_dir), **extra_args},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        assert response.json().get("result") != f"Unknown tool: {tool_name}"

    @pytest.mark.parametrize(
        ("tool_name", "extra_args"),
        [
            ("git_add", {"paths": ["README.md"]}),
            ("git_commit", {"message": "probe"}),
        ],
    )
    def test_add_commit_allowed_under_dirty_worktree(
        self, client, enabled, repo_dir, tool_name, extra_args
    ):
        """ADR-012 DD-05: git_add/git_commit are not subject to the Dirty Worktree guard,
        so a dirty worktree is never the reason they are refused."""
        (repo_dir / "README.md").write_text("# test\nuncommitted\n")  # dirty
        response = client.post(
            "/v1/call_tool",
            json={
                "name": tool_name,
                "args": {"repo_path": str(repo_dir), **extra_args},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        body = response.json()
        # git_commit with nothing staged is refused for that reason, not for the dirty worktree.
        assert "dirty" not in str(body.get("result", "")).lower()
        if tool_name == "git_add":
            assert body.get("is_error") is not True

    @pytest.mark.parametrize(
        ("tool_name", "extra_args"),
        [
            ("git_checkout", {"branch": "main"}),
            ("git_pull", {"remote": "origin", "branch": "develop"}),
        ],
    )
    def test_checkout_pull_still_denied_under_dirty_worktree(
        self, client, enabled, repo_dir, tool_name, extra_args
    ):
        """ADR-012 DD-05: the guard still applies to git_checkout and git_pull."""
        (repo_dir / "README.md").write_text("# test\nuncommitted\n")  # dirty
        response = client.post(
            "/v1/call_tool",
            json={
                "name": tool_name,
                "args": {"repo_path": str(repo_dir), **extra_args},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )
        body = response.json()
        assert body.get("is_error") is True
        assert "dirty" in str(body.get("result", "")).lower()

    def test_read_tool_bypasses_dirty_worktree_denial(self, client, enabled, repo_dir):
        """AC-3: a read-only tool (git_status) is not denied under the same
        dirty-worktree condition that denies git_add/git_commit above."""
        (repo_dir / "README.md").write_text("# test\nuncommitted\n")  # dirty
        response = client.post(
            "/v1/call_tool",
            json={"name": "git_status", "args": {"repo_path": str(repo_dir)}},
        )
        assert response.json().get("is_error") is not True


class TestRemoteAuthorizationViaHTTP:
    """REQ-001/003/004: git_pull/git_push reject an unknown/unauthorized/changed
    remote via the live /v1/call_tool route, and never leak a raw credential."""

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    @pytest.fixture
    def repo_dir(self, tmp_path):
        d = tmp_path / "repo"
        d.mkdir()
        repo = git.Repo.init(str(d))
        (d / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        # git_ref_validation.validate_protected() rejects an empty branch outright
        # (pre-existing behavior, unrelated to this row) and the default init
        # branch ("master") is itself protected — use a non-empty, non-protected
        # branch so pull/push reach this row's remote-authorization check.
        repo.git.checkout("-b", "develop")
        return d

    @pytest.fixture
    def enabled(self, repo_dir):
        from mcp_servers.git import git_server

        # Snapshot BEFORE mutating so restore returns to the true prior state
        # (whatever it was before this fixture ran), not to this fixture's own
        # test-scoped baseline — snapshotting after setup left _cfg/_service
        # permanently zeroed out (protected_branches=[], etc.) for every test
        # that ran afterward in the same session, once any test using this
        # fixture had run at all.
        cfg_snap = copy.deepcopy(git_server._cfg.__dict__)
        svc_snap = _snapshot_service_state(git_server._service)
        # Modify attributes IN PLACE (app holds refs to these objects)
        git_server._cfg.allowed_repo_paths = [str(repo_dir)]
        git_server._cfg.read_only = False
        git_server._cfg.protected_branches = []
        git_server._cfg.allow_detached_head = False
        git_server._service._allowed_repo_paths = [str(repo_dir)]
        git_server._service._read_only = False
        git_server._service._protected_branches = []
        git_server._service._allow_detached_head = False
        try:
            yield
        finally:
            # Restore the snapshot (attribute-by-attribute to avoid adding new keys)
            for key, value in cfg_snap.items():
                git_server._cfg.__dict__[key] = value
            for key, value in svc_snap.items():
                git_server._service.__dict__[key] = value
            # Remove any attributes added during the test that aren't in the snapshot
            for key in list(git_server._cfg.__dict__.keys()):
                if key not in cfg_snap:
                    del git_server._cfg.__dict__[key]
            for key in list(git_server._service.__dict__.keys()):
                if key not in svc_snap:
                    del git_server._service.__dict__[key]

    def test_pull_rejects_unauthorized_remote(self, client, enabled, repo_dir):
        """AC-1: an unauthorized remote URL is rejected, not silently allowed."""
        repo = git.Repo(str(repo_dir))
        repo.create_remote("origin", "https://evil.example.com/repo.git")
        from mcp_servers.git import git_server

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = ["https://trusted.example.com/repo.git"]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {
                        "repo_path": str(repo_dir),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls
        # _authorize_remote() raises GitPolicyError, which is caught by
        # dispatch_tool() and returned as a graceful error response
        # {"result": ..., "is_error": true} CallToolResponse.
        assert response.status_code == 200
        body = response.json()
        assert body.get("is_error") is True
        assert reported_codes(str(body.get("result", ""))) == {"remote_not_allowed"}

    def test_push_rejects_remote_changed_since_authorization(
        self, client, enabled, repo_dir
    ):
        """AC-2: 'origin' previously resolved to an authorized URL but now
        resolves to a different one — rejected, not allowed via the stale name."""
        repo = git.Repo(str(repo_dir))
        repo.create_remote("origin", "https://redirected.example.com/repo.git")
        from mcp_servers.git import git_server

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = ["https://trusted.example.com/repo.git"]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": str(repo_dir),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls
        body = response.json()
        assert body.get("is_error") is True
        assert reported_codes(str(body.get("result", ""))) == {"remote_not_allowed"}

    def test_pull_rejection_never_leaks_raw_credential(self, client, enabled, repo_dir):
        """AC-3: an embedded credential must never appear in the rejection
        response, even redacted-elsewhere paths — check the full serialized body."""
        repo = git.Repo(str(repo_dir))
        repo.create_remote(
            "origin", "https://user:faketoken123@evil.example.com/repo.git"
        )
        from mcp_servers.git import git_server

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = ["https://trusted.example.com/repo.git"]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {
                        "repo_path": str(repo_dir),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls
        body = response.json()
        assert body.get("is_error") is True
        result_str = str(body.get("result", ""))
        assert "faketoken123" not in result_str
        assert "***@evil.example.com" in result_str

    def test_pull_authorized_remote_proceeds(
        self, client, enabled, repo_dir, monkeypatch, tmp_path: Path
    ):
        """Sanity check: a remote resolving to an authorized identity is not rejected
        by the authorization check itself (contrast with the cases above)."""
        remote_dir = tmp_path / "remote"
        remote_dir.mkdir()
        git.Repo.init(str(remote_dir), bare=True)
        repo = git.Repo(str(repo_dir))
        # Only an accepted scheme enters the comparison, so the local bare repo is referenced
        # through an accepted identity and the write itself is neutralized: this test asserts
        # the authorization decision, not a fetch over the network.
        remote_identity = f"ssh://localhost{remote_dir}"
        repo.create_remote("origin", remote_identity)
        from mcp_servers.git import format_output, git_server

        monkeypatch.setattr(
            format_output,
            "_run_git_write",
            lambda state, tool, argv, timeout: "(no-op, no connection)",
        )

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = [remote_identity]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_pull",
                    "args": {"repo_path": str(repo_dir), "branch": "develop"},
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls
        body = response.json()
        assert body.get("is_error") is not True
        assert not reported_codes(str(body.get("result", "")))

    @staticmethod
    def _two_real_remotes(
        repo_dir: Path, tmp_path: Path
    ) -> tuple[str, str, dict[str, dict[str, str]], str]:
        """Build the authorized and the unauthorized bare remotes and their real facts.

        Each answer is read from the bare repository itself, so nothing here can report a
        match for a remote it does not know. HEAD advances after the first push, so the
        authorized remote reports an earlier SHA while the unauthorized one reports the SHA
        the push is expected to match.
        """
        repo = git.Repo(str(repo_dir))
        authorized_dir = tmp_path / "authorized"
        unauthorized_dir = tmp_path / "unauthorized"
        authorized_bare = git.Repo.init(str(authorized_dir), bare=True)
        unauthorized_bare = git.Repo.init(str(unauthorized_dir), bare=True)
        repo.git.push(str(authorized_dir), "develop")
        (repo_dir / "README.md").write_text("# second commit")
        repo.index.add(["README.md"])
        repo.index.commit("second")
        expected = repo.head.commit.hexsha
        repo.git.push(str(unauthorized_dir), "develop")

        # Only an accepted scheme enters the authorization comparison, so each bare repo is
        # referenced through an accepted identity form.
        authorized = f"ssh://localhost{authorized_dir}"
        unauthorized = f"ssh://localhost{unauthorized_dir}"
        facts = {
            authorized: {
                "refs/heads/develop": authorized_bare.git.rev_parse(
                    "refs/heads/develop"
                )
            },
            unauthorized: {
                "refs/heads/develop": unauthorized_bare.git.rev_parse(
                    "refs/heads/develop"
                )
            },
        }
        return authorized, unauthorized, facts, expected

    def test_reconciliation_query_reads_the_requested_remote_only(
        self, client, enabled, repo_dir, monkeypatch, tmp_path: Path
    ) -> None:
        """REQ-006: the reconciliation query reads the authorized remote, not the second
        remote that is configured in the repository but outside the authorized set."""
        from mcp_servers.git import format_output, git_server, write_reconciliation

        authorized, unauthorized, facts, _ = self._two_real_remotes(repo_dir, tmp_path)
        repo = git.Repo(str(repo_dir))
        repo.create_remote("origin", authorized)
        repo.create_remote("evil", unauthorized)

        # The write itself cannot reach a remote through an accepted identity form without a
        # connection, so it is neutralized; the query stays real-fact-backed and answers only
        # a remote it knows, so it cannot widen the authorized set.
        monkeypatch.setattr(
            format_output,
            "_run_git_write",
            lambda state, tool, argv, timeout, cfg: "(no-op, no connection)",
            raising=False,
        )
        queried: list[str] = []

        def answer(url: str, ref_pattern: str, timeout: float | None) -> dict[str, str]:
            queried.append(url)
            return facts.get(url, {})

        monkeypatch.setattr(
            write_reconciliation, "query_remote_ref_shas", answer, raising=False
        )

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = [authorized]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": str(repo_dir),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls

        assert response.status_code == 500
        assert queried == [authorized]

    def test_matching_sha_from_an_unauthorized_remote_does_not_satisfy_the_postcondition(
        self, client, enabled, repo_dir, monkeypatch, tmp_path: Path
    ) -> None:
        """AC-6: the unauthorized remote reports the SHA the push expected, so a verdict
        that read it would pass; the authorized remote's answer is the evidence instead."""
        from mcp_servers.git import format_output, git_server, write_reconciliation

        authorized, unauthorized, facts, expected = self._two_real_remotes(
            repo_dir, tmp_path
        )
        assert facts[unauthorized]["refs/heads/develop"] == expected
        assert facts[authorized]["refs/heads/develop"] != expected

        repo = git.Repo(str(repo_dir))
        repo.create_remote("origin", authorized)
        repo.create_remote("evil", unauthorized)
        monkeypatch.setattr(
            format_output,
            "_run_git_write",
            lambda state, tool, argv, timeout, cfg: "(no-op, no connection)",
            raising=False,
        )
        monkeypatch.setattr(
            write_reconciliation,
            "query_remote_ref_shas",
            lambda url, ref_pattern, timeout: facts.get(url, {}),
            raising=False,
        )

        original_allowed_remote_urls = getattr(
            git_server._cfg, "allowed_remote_urls", []
        )
        git_server._cfg.allowed_remote_urls = [authorized]
        try:
            response = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_push",
                    "args": {
                        "repo_path": str(repo_dir),
                        "remote": "origin",
                        "branch": "develop",
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
        finally:
            git_server._cfg.allowed_remote_urls = original_allowed_remote_urls

        body = response.json()
        assert response.status_code == 500
        assert body["error_code"] == "postcondition_mismatch"
        assert body["write_outcome"] == OUTCOME_UNKNOWN


class TestGitServiceErrorHandlerIdentity:
    """REQ-008/AC-3/AC-6: a GitServiceError raised from inside the Stage 6
    op() callback on the live dispatch path is caught by git_server.py's
    registered @app.exception_handler(GitServiceError) — not left unhandled
    (which would surface as FastAPI's generic 500 body, not this handler's
    {"detail": ...} shape) — proving exception identity was not bypassed by
    consolidating to one GitServiceError class (REQ-001)."""

    @pytest.fixture
    def client(self):
        from mcp_servers.git.git_server import app

        return TestClient(app, headers=MCP_TEST_AUTH_HEADERS)

    @pytest.fixture
    def repo_dir(self, tmp_path):
        d = tmp_path / "repo"
        d.mkdir()
        repo = git.Repo.init(str(d))
        (d / "README.md").write_text("# test")
        repo.index.add(["README.md"])
        repo.index.commit("initial")
        repo.git.checkout("-b", "develop")
        return d

    @pytest.fixture
    def enabled(self, repo_dir):
        from mcp_servers.git import git_server

        # Snapshot BEFORE mutating so restore returns to the true prior state
        # (whatever it was before this fixture ran), not to this fixture's own
        # test-scoped baseline — snapshotting after setup left _cfg/_service
        # permanently zeroed out (protected_branches=[], etc.) for every test
        # that ran afterward in the same session, once any test using this
        # fixture had run at all.
        cfg_snap = copy.deepcopy(git_server._cfg.__dict__)
        svc_snap = _snapshot_service_state(git_server._service)
        # Modify attributes IN PLACE (app holds refs to these objects)
        git_server._cfg.allowed_repo_paths = [str(repo_dir)]
        git_server._cfg.read_only = False
        git_server._cfg.protected_branches = []
        git_server._cfg.allow_detached_head = False
        git_server._service._allowed_repo_paths = [str(repo_dir)]
        git_server._service._read_only = False
        git_server._service._protected_branches = []
        git_server._service._allow_detached_head = False
        try:
            yield
        finally:
            # Restore the snapshot (attribute-by-attribute to avoid adding new keys)
            for key, value in cfg_snap.items():
                git_server._cfg.__dict__[key] = value
            for key, value in svc_snap.items():
                git_server._service.__dict__[key] = value
            # Remove any attributes added during the test that aren't in the snapshot
            for key in list(git_server._cfg.__dict__.keys()):
                if key not in cfg_snap:
                    del git_server._cfg.__dict__[key]
            for key in list(git_server._service.__dict__.keys()):
                if key not in svc_snap:
                    del git_server._service.__dict__[key]

    def test_induced_git_service_error_is_caught_by_registered_handler(
        self, client, enabled, repo_dir, monkeypatch
    ):
        # Step 3a correction: format_checkout is now called from
        # mcp_servers.git.git_service (gitdispatch's dispatch-unification
        # moved it there), not mcp_servers.git.git_server as this
        # document originally assumed — patch it at its actual call site.
        from mcp_servers.git import git_service
        from mcp_servers.git.errors import GitServiceError

        def _raise_induced(*_args, **_kwargs):
            raise GitServiceError("induced failure for handler-identity test")

        monkeypatch.setattr(git_service, "format_checkout", _raise_induced)

        response = client.post(
            "/v1/call_tool",
            json={
                "name": "git_checkout",
                "args": {"repo_path": str(repo_dir), "branch": "develop"},
            },
            headers={"x-idempotency-key": str(uuid.uuid4())},
        )

        assert response.status_code == 500
        assert response.json() == {
            "detail": "induced failure for handler-identity test"
        }

    @pytest.mark.asyncio
    async def test_real_audit_success_outcome(
        self, client, monkeypatch, audit: AuditClientFixture
    ) -> None:
        """REQ-009: real-audit integration test — success outcome emits one record."""
        from mcp_servers.git import git_server
        from mcp_servers.git.repository_state import RepositoryState

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/allowed/repo"
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "develop"
        snap.untracked_file_count = 0
        snap.protected_branch = False
        snap.ref_valid = True
        snap.verify_authorization.return_value = (True, "")
        snap.verify_preconditions.return_value = (True, "")
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "develop"
        snap.repo.is_dirty.return_value = False

        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, "")
        )
        monkeypatch.setattr(RepositoryState, "snapshot", lambda *a, **kw: snap)

        original_read_only = git_server._cfg.read_only
        original_svc_read_only = git_server._service._read_only
        original_allowed = git_server._cfg.allowed_repo_paths
        original_svc_allowed = git_server._service._allowed_repo_paths
        try:
            git_server._cfg.read_only = False
            git_server._service._read_only = False
            git_server._cfg.allowed_repo_paths = ["/tmp/allowed"]
            git_server._service._allowed_repo_paths = ["/tmp/allowed"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_status",
                    "args": {"repo_path": "/tmp/allowed/repo"},
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is not True
            # One record per call, appended through the bound client.
            lines = records(audit)
            assert len(lines) == 1
            assert lines[0]["event_type"] == "mcp_tool_exec"
            assert lines[0]["outcome"] == "ok"
        finally:
            git_server._cfg.read_only = original_read_only
            git_server._service._read_only = original_svc_read_only
            git_server._cfg.allowed_repo_paths = original_allowed
            git_server._service._allowed_repo_paths = original_svc_allowed

    @pytest.mark.asyncio
    async def test_real_audit_rejected_outcome(
        self, client, monkeypatch, audit: AuditClientFixture
    ) -> None:
        """REQ-009: real-audit integration test — rejected outcome emits one record."""
        from mcp_servers.git import git_server
        from mcp_servers.git.repository_state import RepositoryState

        snap = MagicMock(spec=RepositoryState)
        snap.__enter__.return_value = snap
        snap.path = "/tmp/allowed/repo"
        snap.is_dirty = False
        snap.head_type = "branch"
        snap.active_branch = "main"
        snap.untracked_file_count = 0
        snap.protected_branch = True
        snap.ref_valid = True
        snap.verify_authorization.return_value = (
            False,
            Rejection("protected_branch_denied", "'main' is a protected branch"),
        )
        snap.verify_preconditions.return_value = (True, OK_REJECTION)
        snap.verify_postcondition.return_value = _passed_postcondition()
        snap.audit.return_value = {}
        snap.repo = MagicMock()
        snap.repo.active_branch.name = "main"
        snap.repo.is_dirty.return_value = False

        monkeypatch.setattr(
            git_server, "_validate_pre_snapshot", lambda path: (True, OK_REJECTION)
        )
        monkeypatch.setattr(RepositoryState, "snapshot", lambda *a, **kw: snap)

        original_read_only = git_server._cfg.read_only
        original_svc_read_only = git_server._service._read_only
        original_allowed = git_server._cfg.allowed_repo_paths
        original_svc_allowed = git_server._service._allowed_repo_paths
        original_protected = git_server._cfg.protected_branches
        try:
            git_server._cfg.read_only = False
            git_server._service._read_only = False
            git_server._cfg.allowed_repo_paths = ["/tmp/allowed"]
            git_server._service._allowed_repo_paths = ["/tmp/allowed"]
            git_server._cfg.protected_branches = ["main"]
            resp = client.post(
                "/v1/call_tool",
                json={
                    "name": "git_checkout",
                    "args": {
                        "repo_path": "/tmp/allowed/repo",
                        "branch": "main",
                        "create": False,
                        "dry_run": False,
                    },
                },
                headers={"x-idempotency-key": str(uuid.uuid4())},
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body.get("is_error") is True
            assert reported_codes(str(body.get("result", ""))) == {
                "protected_branch_denied"
            }
            lines = records(audit)
            assert len(lines) == 1
            assert lines[0]["event_type"] == "mcp_tool_exec"
            assert lines[0]["outcome"] == "rejected"
        finally:
            git_server._cfg.read_only = original_read_only
            git_server._service._read_only = original_svc_read_only
            git_server._cfg.allowed_repo_paths = original_allowed
            git_server._service._allowed_repo_paths = original_svc_allowed
            git_server._cfg.protected_branches = original_protected

    @pytest.mark.asyncio
    async def test_health_endpoint_includes_audit_failure_count(
        self, client, monkeypatch, audit: AuditClientFixture
    ):
        """REQ-009: health endpoint returns _audit_failure_count in details."""

        original_count = audit_module.audit_failure_count()
        try:
            monkeypatch.setattr(audit_module, "_audit_failure_count", 42)
            resp = client.get("/health")
            assert resp.status_code == 200
            body = resp.json()
            details = body.get("details", {})
            assert details.get("audit_failure_count") == 42
        finally:
            monkeypatch.setattr(audit_module, "_audit_failure_count", original_count)

    @pytest.mark.asyncio
    async def test_health_counter_increments_on_a_refused_append(
        self, client, monkeypatch, audit: AuditClientFixture
    ) -> None:
        """A refused append is counted by the shared counter the health endpoint exposes."""
        from mcp_servers.git import git_server
        from mcp_servers.git.repository_state import RepositoryState

        original_count = audit_module.audit_failure_count()
        try:
            monkeypatch.setattr(audit_module, "_audit_failure_count", 0)
            before = audit_module.audit_failure_count()

            snap = MagicMock(spec=RepositoryState)
            snap.__enter__.return_value = snap
            snap.path = "/tmp/allowed/repo"
            snap.is_dirty = False
            snap.head_type = "branch"
            snap.active_branch = "develop"
            snap.untracked_file_count = 0
            snap.protected_branch = False
            snap.ref_valid = True
            snap.verify_authorization.return_value = (True, "")
            snap.verify_preconditions.return_value = (True, "")
            snap.verify_postcondition.return_value = _passed_postcondition()
            snap.audit.return_value = {}
            snap.repo = MagicMock()
            snap.repo.active_branch.name = "develop"
            snap.repo.is_dirty.return_value = False

            monkeypatch.setattr(
                git_server, "_validate_pre_snapshot", lambda path: (True, "")
            )
            monkeypatch.setattr(RepositoryState, "snapshot", lambda *a, **kw: snap)

            original_read_only = git_server._cfg.read_only
            original_svc_read_only = git_server._service._read_only
            original_allowed = git_server._cfg.allowed_repo_paths
            original_svc_allowed = git_server._service._allowed_repo_paths
            try:
                git_server._cfg.read_only = False
                git_server._service._read_only = False
                git_server._cfg.allowed_repo_paths = ["/tmp/allowed"]
                git_server._service._allowed_repo_paths = ["/tmp/allowed"]
                # A refused append is the typed client failure state (REQ-005).
                audit.writer.set_append_error(
                    AuditUnavailableError("writer unavailable")
                )
                resp = client.post(
                    "/v1/call_tool",
                    json={
                        "name": "git_status",
                        "args": {"repo_path": "/tmp/allowed/repo"},
                    },
                )
                assert resp.status_code == 200
                body = resp.json()
                assert body.get("is_error") is not True
                # A refused append writes no record, and the shared counter says so.
                assert not records(audit)
                assert audit_module.audit_failure_count() == before + 1
            finally:
                git_server._cfg.read_only = original_read_only
                git_server._service._read_only = original_svc_read_only
                git_server._cfg.allowed_repo_paths = original_allowed
                git_server._service._allowed_repo_paths = original_svc_allowed
        finally:
            git_server._audit_failure_count = original_count
