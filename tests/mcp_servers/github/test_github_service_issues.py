"""tests/mcp_servers/github/test_github_service_issues.py

Same-named companion module for scripts/mcp_servers/github/github_service_issues.py
(testgap001 REQ-007): it imports `IssuesOps` directly and pins this module's own
boundary — the class place in the ops/security inheritance chain, the per_page
clamping of the list/search paths, the search-query scoping boundary, the
repo-guard ordering of the write paths, and the response construction through
`issue_to_info` — so a rename or local behavior change is caught at the module
itself, not only through the dispatch-level tests.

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
from mcp_servers.github.github_models_issues import (
    AddIssueCommentRequest,
    CreateIssueRequest,
    GetIssueRequest,
    ListIssuesRequest,
    SearchIssuesRequest,
)
from mcp_servers.github.github_service_dispatch import GitHubService
from mcp_servers.github.github_service_issues import IssuesOps
from mcp_servers.github.github_service_security import GitHubSecurityGuards

from tests.conftest import AuditClientFixture, build_audit_fixture

pytestmark = pytest.mark.characterization

_STAMP = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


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


def _ops(**cfg: object) -> IssuesOps:
    raw: dict[str, object] = {"allowed_repos": ["org/repo"]}
    raw.update(cfg)
    return IssuesOps(gh=MagicMock(), cfg=GitHubConfig.from_dict(raw))


def _issue(number: int) -> MagicMock:
    return MagicMock(
        number=number,
        title=f"issue {number}",
        state="open",
        html_url=f"https://github.com/org/repo/issues/{number}",
        body="b",
        labels=[],
        assignees=[],
        created_at=_STAMP,
        updated_at=_STAMP,
    )


class TestModuleSurface:
    """`IssuesOps` place in the ops/security inheritance chain."""

    def test_issues_ops_derives_from_the_security_guards(self) -> None:
        assert issubclass(IssuesOps, GitHubSecurityGuards)

    def test_github_service_inherits_the_issues_ops(self) -> None:
        assert issubclass(GitHubService, IssuesOps)

    def test_operation_surface(self) -> None:
        operations = {
            name
            for name in vars(IssuesOps)
            if not name.startswith("_") and callable(getattr(IssuesOps, name))
        }
        assert operations == {
            "add_issue_comment",
            "create_issue",
            "get_issue",
            "list_issues",
            "search_issues",
        }


class TestListAndGetIssues:
    """Read paths: per_page clamping and the `issue_to_info` mapping."""

    @pytest.mark.asyncio
    async def test_list_issues_slices_to_the_requested_page_size(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_issues.return_value = [
            _issue(i) for i in range(1, 6)
        ]
        resp = await ops.list_issues(
            ListIssuesRequest(owner="org", repo="repo", state="open", per_page=2)
        )
        assert [issue.number for issue in resp.issues] == [1, 2]
        ops._gh.get_repo.return_value.get_issues.assert_called_once_with(state="open")

    @pytest.mark.asyncio
    async def test_per_page_is_clamped_to_the_configured_maximum(self) -> None:
        ops = _ops(max_per_page=5)
        ops._gh.get_repo.return_value.get_issues.return_value = [
            _issue(i) for i in range(1, 151)
        ]
        resp = await ops.list_issues(
            ListIssuesRequest(owner="org", repo="repo", state="open", per_page=10)
        )
        assert len(resp.issues) == ops._max_per_page == 5

    @pytest.mark.asyncio
    async def test_get_issue_maps_the_single_issue(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_issue.return_value = _issue(7)
        resp = await ops.get_issue(
            GetIssueRequest(owner="org", repo="repo", issue_number=7)
        )
        assert resp.issue.number == 7
        assert resp.issue.created_at == _STAMP.isoformat()
        ops._gh.get_repo.return_value.get_issue.assert_called_once_with(number=7)


class TestCreateIssue:
    """Write path: repo guard first, empty optionals collapse to API defaults."""

    @pytest.mark.asyncio
    async def test_empty_body_labels_and_assignees_collapse(self, audit) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.create_issue.return_value = _issue(9)
        resp = await ops.create_issue(
            CreateIssueRequest(owner="org", repo="repo", title="t")
        )
        assert resp.issue.number == 9
        assert repo.create_issue.call_args.kwargs == {
            "title": "t",
            "body": None,
            "labels": [],
            "assignees": [],
        }
        done = completion_events(audit, "create_issue")
        assert len(done) == 1

    @pytest.mark.asyncio
    async def test_denied_repo_rejects_before_the_api(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="not in allowed_repos"):
            await ops.create_issue(
                CreateIssueRequest(owner="evil", repo="repo", title="t")
            )
        ops._gh.get_repo.assert_not_called()


class TestSearchIssues:
    """Search boundary: query scoping decides what reaches the search API."""

    @pytest.mark.asyncio
    async def test_default_scope_wraps_the_query_with_the_allowed_repos(self) -> None:
        ops = _ops(allowed_repos=["org/repo", "other/thing"])
        resp = await ops.search_issues(SearchIssuesRequest(query="bug", per_page=5))
        sent_query = ops._gh.search_issues.call_args.kwargs["query"]
        assert sent_query == "(bug) repo:org/repo repo:other/thing"
        assert (
            resp.query == "bug"
        )  # the response echoes the caller query, not the scoped one

    @pytest.mark.asyncio
    async def test_global_search_passes_the_query_through_unchanged(self) -> None:
        ops = _ops(allow_global_search=True)
        await ops.search_issues(SearchIssuesRequest(query="bug repo:any/thing"))
        assert ops._gh.search_issues.call_args.kwargs["query"] == "bug repo:any/thing"

    @pytest.mark.asyncio
    async def test_repo_qualifier_outside_the_allowlist_rejects_before_the_api(
        self,
    ) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="outside allowed_repos"):
            await ops.search_issues(SearchIssuesRequest(query="bug repo:evil/thing"))
        ops._gh.search_issues.assert_not_called()


class TestAddIssueComment:
    """Write path: comment through the issue object, response carries the URL."""

    @pytest.mark.asyncio
    async def test_comment_url_is_returned_and_the_write_is_audited(
        self, audit
    ) -> None:
        ops = _ops()
        issue = ops._gh.get_repo.return_value.get_issue.return_value
        issue.create_comment.return_value = SimpleNamespace(html_url="https://c/1")
        resp = await ops.add_issue_comment(
            AddIssueCommentRequest(
                owner="org", repo="repo", issue_number=3, body="nice"
            )
        )
        assert resp.issue_number == 3
        assert resp.comment_url == "https://c/1"
        issue.create_comment.assert_called_once_with("nice")
        done = completion_events(audit, "add_issue_comment")
        assert len(done) == 1

    @pytest.mark.asyncio
    async def test_denied_repo_rejects_before_the_api(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="not in allowed_repos"):
            await ops.add_issue_comment(
                AddIssueCommentRequest(
                    owner="evil", repo="repo", issue_number=3, body="x"
                )
            )
        ops._gh.get_repo.assert_not_called()
