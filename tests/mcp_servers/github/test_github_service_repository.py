"""tests/mcp_servers/github/test_github_service_repository.py

Same-named companion module for scripts/mcp_servers/github/github_service_repository.py
(testgap001 REQ-007): it imports `RepositoryOps` directly and pins this module's
own boundary — the class place in the ops/security inheritance chain, the
per_page clamping shared by the list/search paths, the default-branch fallback
of `create_branch`, the branch-to-sha kwarg mapping of `list_commits`, and the
commit-detail file count — so a rename or local behavior change is caught at the
module itself, not only through the dispatch-level tests.

Marker: characterization. The pins record observed operation behavior.

All GitHub clients are MagicMock: no real API call is made.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from mcp_servers import dispatch
from mcp_servers.github.github_models_config import (
    GitHubAuthorizationError,
    GitHubConfig,
)
from mcp_servers.github.github_models_repository import (
    CreateBranchRequest,
    GetCommitRequest,
    ListBranchesRequest,
    ListCommitsRequest,
    SearchCodeRequest,
    SearchRepositoriesRequest,
)
from mcp_servers.github.github_service_dispatch import GitHubService
from mcp_servers.github.github_service_repository import RepositoryOps
from mcp_servers.github.github_service_security import GitHubSecurityGuards

from tests.conftest import AuditClientFixture, build_audit_fixture

pytestmark = pytest.mark.characterization

_STAMP = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, so the
    completion audit record of the branch write is observable."""
    fixture = build_audit_fixture(service="github")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def completion_events(
    fixture: AuditClientFixture, tool_name: str
) -> list[dict[str, object]]:
    """Completion-phase audit records for one operation."""
    return [
        dataclasses.asdict(event)
        for event in fixture.events
        if event.tool_name == tool_name
        and dataclasses.asdict(event)["details_json"].get("phase") == "completion"
    ]


def _ops(**cfg: object) -> RepositoryOps:
    raw: dict[str, object] = {"allowed_repos": ["org/repo"]}
    raw.update(cfg)
    return RepositoryOps(gh=MagicMock(), cfg=GitHubConfig.from_dict(raw))


def _search_repo(index: int) -> SimpleNamespace:
    return SimpleNamespace(
        full_name=f"found/repo{index}",
        description=f"d{index}",
        html_url=f"https://github.com/found/repo{index}",
        stargazers_count=index,
        forks_count=index * 2,
        language="Python",
        updated_at=_STAMP,
    )


def _branch(name: str) -> MagicMock:
    # `name` is a reserved MagicMock constructor argument, so the attribute is
    # assigned after construction.
    branch = MagicMock(commit=MagicMock(sha=f"sha-{name}"), protected=name == "main")
    branch.name = name
    return branch


def _commit(sha: str, message: str = "subject\nbody") -> MagicMock:
    author = MagicMock(date=_STAMP)
    author.name = "author"
    return MagicMock(
        sha=sha,
        html_url=f"https://github.com/org/repo/c/{sha}",
        commit=MagicMock(message=message, author=author),
    )


class TestModuleSurface:
    """`RepositoryOps` place in the ops/security inheritance chain."""

    def test_repository_ops_derives_from_the_security_guards(self) -> None:
        assert issubclass(RepositoryOps, GitHubSecurityGuards)

    def test_github_service_inherits_the_repository_ops(self) -> None:
        assert issubclass(GitHubService, RepositoryOps)

    def test_operation_surface(self) -> None:
        operations = {
            name
            for name in vars(RepositoryOps)
            if not name.startswith("_") and callable(getattr(RepositoryOps, name))
        }
        assert operations == {
            "create_branch",
            "get_commit",
            "list_branches",
            "list_commits",
            "search_code",
            "search_repositories",
        }


class TestSearchPaths:
    """Search mapping and the shared per_page clamp."""

    @pytest.mark.asyncio
    async def test_search_repositories_maps_fields_and_clamps_per_page(self) -> None:
        ops = _ops(allow_global_search=True, max_per_page=5)
        ops._gh.search_repositories.return_value = [
            _search_repo(i) for i in range(1, 151)
        ]
        resp = await ops.search_repositories(
            SearchRepositoriesRequest(query="k", per_page=30)
        )
        assert len(resp.results) == ops._max_per_page == 5
        first = resp.results[0]
        assert first.full_name == "found/repo1"
        assert first.url == "https://github.com/found/repo1"
        assert first.stars == 1
        assert first.updated_at == _STAMP.isoformat()
        assert ops._gh.search_repositories.call_args.kwargs["query"] == "k"

    @pytest.mark.asyncio
    async def test_search_code_maps_result_rows(self) -> None:
        ops = _ops(allow_global_search=True)
        hit = MagicMock(
            repository=MagicMock(full_name="found/repo"),
            path="src/a.py",
            html_url="https://hit",
            score=1.5,
        )
        ops._gh.search_code.return_value = [hit]
        resp = await ops.search_code(SearchCodeRequest(query="needle"))
        assert resp.query == "needle"
        assert resp.results[0].repository == "found/repo"
        assert resp.results[0].score == 1.5

    @pytest.mark.asyncio
    async def test_scoped_search_refuses_an_out_of_allowlist_qualifier(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="outside allowed_repos"):
            await ops.search_repositories(
                SearchRepositoriesRequest(query="repo:evil/x")
            )
        ops._gh.search_repositories.assert_not_called()


class TestBranchesAndCommits:
    """Branch listing, branch creation fallback, and commit listing kwargs."""

    @pytest.mark.asyncio
    async def test_list_branches_maps_name_sha_protection(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_branches.return_value = [
            _branch("main"),
            _branch("dev"),
        ]
        resp = await ops.list_branches(
            ListBranchesRequest(owner="org", repo="repo", per_page=1)
        )
        assert [b.name for b in resp.branches] == ["main"]
        assert resp.branches[0].sha == "sha-main"
        assert resp.branches[0].protected is True

    @pytest.mark.asyncio
    async def test_create_branch_without_from_branch_falls_back_to_the_default(
        self, audit
    ) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.default_branch = "main"
        repo.get_branch.return_value = MagicMock(commit=MagicMock(sha="s" * 40))
        resp = await ops.create_branch(
            CreateBranchRequest(owner="org", repo="repo", branch_name="new-branch")
        )
        assert resp.branch_name == "new-branch"
        assert resp.sha == "s" * 40
        repo.get_branch.assert_called_once_with("main")
        assert repo.create_git_ref.call_args.kwargs == {
            "ref": "refs/heads/new-branch",
            "sha": "s" * 40,
        }
        done = completion_events(audit, "create_branch")
        assert len(done) == 1  # completion record carries repo|branch identity only

    @pytest.mark.asyncio
    async def test_create_branch_from_named_source_skips_the_default_lookup(
        self,
    ) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.get_branch.return_value = MagicMock(commit=MagicMock(sha="src-sha"))
        await ops.create_branch(
            CreateBranchRequest(
                owner="org",
                repo="repo",
                branch_name="new-branch",
                from_branch="release/1",
            )
        )
        repo.get_branch.assert_called_once_with("release/1")

    @pytest.mark.asyncio
    async def test_create_branch_denied_repo_rejects_before_the_api(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="not in allowed_repos"):
            await ops.create_branch(
                CreateBranchRequest(owner="evil", repo="repo", branch_name="b")
            )
        ops._gh.get_repo.assert_not_called()

    @pytest.mark.asyncio
    async def test_list_commits_maps_branch_to_the_sha_kwarg_and_first_line_only(
        self,
    ) -> None:
        ops = _ops()
        get_commits = ops._gh.get_repo.return_value.get_commits
        get_commits.return_value = [_commit("c1", "subject\nbody")]
        resp = await ops.list_commits(
            ListCommitsRequest(owner="org", repo="repo", branch="dev", per_page=5)
        )
        assert get_commits.call_args.kwargs == {"sha": "dev"}
        commit = resp.commits[0]
        assert commit.message == "subject"
        assert commit.author == "author"
        assert commit.authored_at == _STAMP.isoformat()

    @pytest.mark.asyncio
    async def test_list_commits_without_branch_omits_the_sha_kwarg(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_commits.return_value = []
        await ops.list_commits(ListCommitsRequest(owner="org", repo="repo"))
        assert ops._gh.get_repo.return_value.get_commits.call_args.kwargs == {}

    @pytest.mark.asyncio
    async def test_get_commit_counts_the_changed_files(self) -> None:
        ops = _ops()
        commit = _commit("c2")
        commit.files = [MagicMock(), MagicMock()]
        ops._gh.get_repo.return_value.get_commit.return_value = commit
        resp = await ops.get_commit(
            GetCommitRequest(owner="org", repo="repo", sha="c2")
        )
        assert resp.commit.sha == "c2"
        assert resp.commit.files_changed == 2
