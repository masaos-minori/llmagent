"""tests/mcp_servers/github/test_github_service_file.py

Same-named companion module for scripts/mcp_servers/github/github_service_file.py
(testgap001 REQ-007): it imports `FileOps` directly and pins this module's own
boundary — the class place in the ops/security inheritance chain, the
guard-before-API ordering of each operation, the `_sync` closure branch choices
(ref/branch kwargs, create vs update, the directory and decode guards), and the
response construction — so a rename or local behavior change is caught at the
module itself, not only through the dispatch-level tests.

Marker: characterization. The pins record observed operation behavior.

All GitHub clients are MagicMock: no real API call is made.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from mcp_servers import dispatch
from mcp_servers.github.github_models_config import (
    GitHubAuthorizationError,
    GitHubConfig,
    GitHubValidationError,
)
from mcp_servers.github.github_models_file import (
    CreateOrUpdateFileRequest,
    DeleteRepoFileRequest,
    GetFileContentsRequest,
    PushFile,
    PushFilesRequest,
)
from mcp_servers.github.github_service_dispatch import GitHubService
from mcp_servers.github.github_service_file import FileOps
from mcp_servers.github.github_service_security import GitHubSecurityGuards

from tests.conftest import AuditClientFixture, build_audit_fixture

pytestmark = pytest.mark.characterization


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, so the
    completion audit records of the write operations are observable."""
    fixture = build_audit_fixture(service="github")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, Any]]:
    """The recorded events as dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


def completion_events(
    fixture: AuditClientFixture, tool_name: str
) -> list[dict[str, Any]]:
    """Completion-phase audit records for one operation."""
    return [
        r
        for r in records(fixture)
        if r["tool_name"] == tool_name
        and r["details_json"].get("phase") == "completion"
    ]


def _ops(**cfg: object) -> FileOps:
    raw: dict[str, object] = {"allowed_repos": ["org/repo"]}
    raw.update(cfg)
    return FileOps(gh=MagicMock(), cfg=GitHubConfig.from_dict(raw))


def _file_content(
    *,
    path: str = "src/main.py",
    size: int = 11,
    sha: str = "abc123",
    raw: bytes = b"print('hi')",
) -> SimpleNamespace:
    return SimpleNamespace(path=path, size=size, sha=sha, decoded_content=raw)


class TestModuleSurface:
    """`FileOps` place in the ops/security inheritance chain."""

    def test_file_ops_derives_from_the_security_guards(self) -> None:
        assert issubclass(FileOps, GitHubSecurityGuards)

    def test_github_service_inherits_the_file_ops(self) -> None:
        assert issubclass(GitHubService, FileOps)

    def test_operation_surface(self) -> None:
        operations = {
            name
            for name in vars(FileOps)
            if not name.startswith("_") and callable(getattr(FileOps, name))
        }
        assert operations == {
            "create_or_update_file",
            "delete_repo_file",
            "get_file_contents",
            "push_files",
        }


class TestGetFileContents:
    """Read path: path guard first, directory/size/decode guards inside `_sync`."""

    @pytest.mark.asyncio
    async def test_success_maps_the_content_fields(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_contents.return_value = _file_content()
        resp = await ops.get_file_contents(
            GetFileContentsRequest(owner="org", repo="repo", path="src/main.py")
        )
        assert resp.path == "src/main.py"
        assert resp.content == "print('hi')"
        assert resp.sha == "abc123"
        assert resp.size == 11
        assert resp.encoding == "utf-8"

    @pytest.mark.asyncio
    async def test_ref_kwarg_is_passed_when_set_and_omitted_otherwise(self) -> None:
        ops = _ops()
        get_contents = ops._gh.get_repo.return_value.get_contents
        get_contents.return_value = _file_content()
        await ops.get_file_contents(
            GetFileContentsRequest(owner="org", repo="repo", path="p", ref="v1")
        )
        assert get_contents.call_args.kwargs == {"ref": "v1"}
        await ops.get_file_contents(
            GetFileContentsRequest(owner="org", repo="repo", path="p")
        )
        assert get_contents.call_args.kwargs == {}

    @pytest.mark.asyncio
    async def test_denylisted_path_rejects_before_the_api(self) -> None:
        ops = _ops(path_denylist=["secrets/*"])
        with pytest.raises(GitHubAuthorizationError, match="path_denylist"):
            await ops.get_file_contents(
                GetFileContentsRequest(owner="org", repo="repo", path="secrets/key.pem")
            )
        ops._gh.get_repo.assert_not_called()

    @pytest.mark.asyncio
    async def test_directory_listing_is_rejected_as_validation_error(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_contents.return_value = [_file_content()]
        with pytest.raises(
            GitHubValidationError, match="Path is a directory, not a file"
        ):
            await ops.get_file_contents(
                GetFileContentsRequest(owner="org", repo="repo", path="src")
            )

    @pytest.mark.asyncio
    async def test_read_size_guard_runs_before_decoding(self) -> None:
        ops = _ops(max_file_read_size_kb=1)
        big = _file_content(size=2048, raw=b"x" * 2048)
        ops._gh.get_repo.return_value.get_contents.return_value = big
        with pytest.raises(GitHubValidationError, match="max_file_read_size_kb"):
            await ops.get_file_contents(
                GetFileContentsRequest(owner="org", repo="repo", path="big.py")
            )

    @pytest.mark.asyncio
    async def test_non_utf8_content_is_rejected_as_validation_error(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_contents.return_value = _file_content(
            raw=b"\xff\xfe"
        )
        with pytest.raises(GitHubValidationError, match="does not decode as UTF-8"):
            await ops.get_file_contents(
                GetFileContentsRequest(owner="org", repo="repo", path="bin.dat")
            )


class TestCreateOrUpdateFile:
    """Write path: repo/branch/path/size guards, then create vs update branch."""

    @pytest.mark.asyncio
    async def test_no_sha_takes_the_create_branch_with_branch_kwarg(
        self, audit
    ) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.create_file.return_value = {"commit": SimpleNamespace(sha="c" * 40)}
        resp = await ops.create_or_update_file(
            CreateOrUpdateFileRequest(
                owner="org",
                repo="repo",
                path="a.txt",
                content="hi",
                message="m",
                branch="feature",
            )
        )
        assert resp.operation == "created"
        assert resp.commit_sha == "c" * 40
        assert repo.create_file.call_args.kwargs == {"branch": "feature"}
        assert repo.update_file.call_count == 0
        done = completion_events(audit, "create_or_update_file")
        assert len(done) == 1
        assert done[0]["details_json"]["commit"] == "c" * 8

    @pytest.mark.asyncio
    async def test_sha_takes_the_update_branch_and_passes_it_to_the_api(self) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.update_file.return_value = {"commit": SimpleNamespace(sha="u" * 40)}
        resp = await ops.create_or_update_file(
            CreateOrUpdateFileRequest(
                owner="org",
                repo="repo",
                path="a.txt",
                content="hi",
                message="m",
                branch="feature",
                sha="old-sha",
            )
        )
        assert resp.operation == "updated"
        assert repo.update_file.call_args.args == ("a.txt", "m", b"hi", "old-sha")
        assert repo.create_file.call_count == 0

    @pytest.mark.asyncio
    async def test_empty_branch_resolves_the_default_branch_for_the_guard(self) -> None:
        ops = _ops(protected_branches=["main"])
        ops._gh.get_repo.return_value.default_branch = "main"
        with pytest.raises(GitHubAuthorizationError, match="protected"):
            await ops.create_or_update_file(
                CreateOrUpdateFileRequest(
                    owner="org", repo="repo", path="a.txt", content="hi", message="m"
                )
            )

    @pytest.mark.asyncio
    async def test_denied_repo_rejects_before_the_api(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="not in allowed_repos"):
            await ops.create_or_update_file(
                CreateOrUpdateFileRequest(
                    owner="evil",
                    repo="repo",
                    path="a.txt",
                    content="hi",
                    message="m",
                    branch="dev",
                )
            )
        ops._gh.get_repo.assert_not_called()

    @pytest.mark.asyncio
    async def test_oversized_content_rejects_before_the_api(self) -> None:
        ops = _ops(max_file_size_kb=1)
        with pytest.raises(GitHubValidationError, match="max_file_size_kb"):
            await ops.create_or_update_file(
                CreateOrUpdateFileRequest(
                    owner="org",
                    repo="repo",
                    path="a.txt",
                    content="x" * 2048,
                    message="m",
                    branch="dev",
                )
            )
        ops._gh.get_repo.assert_not_called()


class TestPushFiles:
    """Multi-file push: blob-per-file, one tree, one commit, then the ref move."""

    @pytest.mark.asyncio
    async def test_push_builds_blobs_tree_commit_and_moves_the_ref(self, audit) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        branch_ref = SimpleNamespace(
            object=SimpleNamespace(sha="parent-sha"), edit=MagicMock()
        )
        repo.get_git_ref.return_value = branch_ref
        repo.get_git_commit.return_value = SimpleNamespace(
            sha="parent-sha", tree=MagicMock()
        )
        repo.create_git_blob.side_effect = [
            SimpleNamespace(sha="blob-a"),
            SimpleNamespace(sha="blob-b"),
        ]
        repo.create_git_tree.return_value = SimpleNamespace(tree_id="t")
        repo.create_git_commit.return_value = SimpleNamespace(sha="new-commit-sha")
        resp = await ops.push_files(
            PushFilesRequest(
                owner="org",
                repo="repo",
                branch="feature",
                message="batch",
                files=[
                    PushFile(path="a.txt", content="a"),
                    PushFile(path="b.txt", content="b"),
                ],
            )
        )
        assert resp.branch == "feature"
        assert resp.commit_sha == "new-commit-sha"
        assert resp.files_pushed == 2
        assert repo.get_git_ref.call_args.args == ("heads/feature",)
        assert repo.create_git_blob.call_count == 2
        branch_ref.edit.assert_called_once_with("new-commit-sha")
        done = completion_events(audit, "push_files")
        assert len(done) == 1
        assert done[0]["details_json"]["commit"] == "new-comm"

    @pytest.mark.asyncio
    async def test_protected_branch_rejects_before_the_api(self) -> None:
        ops = _ops(protected_branches=["main"])
        with pytest.raises(GitHubAuthorizationError, match="protected"):
            await ops.push_files(
                PushFilesRequest(
                    owner="org",
                    repo="repo",
                    branch="main",
                    message="m",
                    files=[PushFile(path="a.txt", content="a")],
                )
            )
        ops._gh.get_repo.assert_not_called()


class TestDeleteRepoFile:
    """Delete path: guards first, `delete_file` with the conflict-preventing sha."""

    @pytest.mark.asyncio
    async def test_success_maps_commit_sha_and_audits_completion(self, audit) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.delete_file.return_value = {"commit": SimpleNamespace(sha="d" * 40)}
        resp = await ops.delete_repo_file(
            DeleteRepoFileRequest(
                owner="org",
                repo="repo",
                path="a.txt",
                message="rm",
                sha="cur-sha",
                branch="dev",
            )
        )
        assert resp.path == "a.txt"
        assert resp.commit_sha == "d" * 40
        assert repo.delete_file.call_args.args == ("a.txt", "rm", "cur-sha")
        assert repo.delete_file.call_args.kwargs == {"branch": "dev"}
        done = completion_events(audit, "delete_repo_file")
        assert len(done) == 1
        assert done[0]["details_json"]["commit"] == "d" * 8

    @pytest.mark.asyncio
    async def test_empty_branch_is_audited_as_default(self, audit) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.default_branch = "dev"
        ops._gh.get_repo.return_value.delete_file.return_value = {
            "commit": SimpleNamespace(sha="d" * 40)
        }
        await ops.delete_repo_file(
            DeleteRepoFileRequest(
                owner="org", repo="repo", path="a.txt", message="rm", sha="s"
            )
        )
        done = completion_events(audit, "delete_repo_file")
        assert "(default)" in done[0]["details_json"]["pre_condition"]
