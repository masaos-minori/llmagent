"""tests/mcp_servers/github/test_github_service_pull_requests.py

Same-named companion module for scripts/mcp_servers/github/github_service_pull_requests.py
(testgap001 REQ-007): it imports `PullRequestOps` directly and pins this
module's own boundary — the class place in the ops/security inheritance chain,
the `is:pr` search qualifier rule, the partial-update kwargs of
`update_pull_request`, and the layered merge guards (rebase policy before the
API call, base-branch protection and the required-review check inside `_sync`)
— so a rename or local behavior change is caught at the module itself, not only
through the dispatch-level tests.

Marker: characterization. The pins record observed operation behavior.

All GitHub clients are MagicMock: no real API call is made.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from mcp_servers import dispatch
from mcp_servers.github.github_models_config import (
    GitHubAuthorizationError,
    GitHubConfig,
)
from mcp_servers.github.github_models_pull_requests import (
    CreatePullRequestRequest,
    GetPullRequestRequest,
    ListPullRequestsRequest,
    MergePullRequestRequest,
    SearchPullRequestsRequest,
    UpdatePullRequestRequest,
)
from mcp_servers.github.github_service_dispatch import GitHubService
from mcp_servers.github.github_service_pull_requests import PullRequestOps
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


def _ops(**cfg: object) -> PullRequestOps:
    raw: dict[str, object] = {"allowed_repos": ["org/repo"]}
    raw.update(cfg)
    return PullRequestOps(gh=MagicMock(), cfg=GitHubConfig.from_dict(raw))


def _pr(number: int = 1, base_ref: str = "main") -> MagicMock:
    return MagicMock(
        number=number,
        title=f"pr {number}",
        state="open",
        html_url=f"https://github.com/org/repo/pull/{number}",
        body="b",
        head=MagicMock(ref="feature"),
        base=MagicMock(ref=base_ref),
        created_at=_STAMP,
        updated_at=_STAMP,
        draft=False,
    )


class TestModuleSurface:
    """`PullRequestOps` place in the ops/security inheritance chain."""

    def test_pr_ops_derives_from_the_security_guards(self) -> None:
        assert issubclass(PullRequestOps, GitHubSecurityGuards)

    def test_github_service_inherits_the_pr_ops(self) -> None:
        assert issubclass(GitHubService, PullRequestOps)

    def test_operation_surface(self) -> None:
        operations = {
            name
            for name in vars(PullRequestOps)
            if not name.startswith("_") and callable(getattr(PullRequestOps, name))
        }
        assert operations == {
            "create_pull_request",
            "get_pull_request",
            "list_pull_requests",
            "merge_pull_request",
            "search_pull_requests",
            "update_pull_request",
        }


class TestListGetCreate:
    """Mapping paths and the create write path."""

    @pytest.mark.asyncio
    async def test_list_pull_requests_maps_through_pr_to_info(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_pulls.return_value = [_pr(1), _pr(2)]
        resp = await ops.list_pull_requests(
            ListPullRequestsRequest(owner="org", repo="repo", state="open", per_page=1)
        )
        assert [pr.number for pr in resp.pull_requests] == [1]
        assert resp.pull_requests[0].head_ref == "feature"
        assert resp.pull_requests[0].base_ref == "main"

    @pytest.mark.asyncio
    async def test_get_pull_request_maps_the_single_pr(self) -> None:
        ops = _ops()
        ops._gh.get_repo.return_value.get_pull.return_value = _pr(4)
        resp = await ops.get_pull_request(
            GetPullRequestRequest(owner="org", repo="repo", pr_number=4)
        )
        assert resp.pull_request.number == 4
        assert resp.pull_request.created_at == _STAMP.isoformat()

    @pytest.mark.asyncio
    async def test_create_pull_request_forwards_head_and_base_and_audits(
        self, audit
    ) -> None:
        ops = _ops()
        repo = ops._gh.get_repo.return_value
        repo.create_pull.return_value = _pr(5)
        resp = await ops.create_pull_request(
            CreatePullRequestRequest(
                owner="org",
                repo="repo",
                title="t",
                body="b",
                head="feature",
                base="main",
            )
        )
        assert resp.pull_request.number == 5
        assert repo.create_pull.call_args.kwargs == {
            "title": "t",
            "body": "b",
            "head": "feature",
            "base": "main",
        }
        assert len(completion_events(audit, "create_pull_request")) == 1

    @pytest.mark.asyncio
    async def test_denied_repo_rejects_before_the_api(self) -> None:
        ops = _ops()
        with pytest.raises(GitHubAuthorizationError, match="not in allowed_repos"):
            await ops.create_pull_request(
                CreatePullRequestRequest(
                    owner="evil", repo="repo", title="t", head="h", base="main"
                )
            )
        ops._gh.get_repo.assert_not_called()


class TestSearchPullRequests:
    """The `is:pr` qualifier is appended exactly once."""

    @pytest.mark.asyncio
    async def test_is_pr_is_appended_when_absent(self) -> None:
        ops = _ops(allow_global_search=True)
        resp = await ops.search_pull_requests(
            SearchPullRequestsRequest(query="fix login")
        )
        assert ops._gh.search_issues.call_args.kwargs["query"] == "fix login is:pr"
        assert resp.query == "fix login"

    @pytest.mark.asyncio
    async def test_query_already_carrying_is_pr_is_left_unchanged(self) -> None:
        ops = _ops(allow_global_search=True)
        await ops.search_pull_requests(SearchPullRequestsRequest(query="fix is:pr"))
        assert ops._gh.search_issues.call_args.kwargs["query"] == "fix is:pr"


class TestUpdatePullRequest:
    """Only the provided fields are edited; an all-empty update still counts as a write."""

    @pytest.mark.asyncio
    async def test_only_non_none_fields_reach_pr_edit(self) -> None:
        ops = _ops()
        pr = ops._gh.get_repo.return_value.get_pull.return_value = _pr(6)
        resp = await ops.update_pull_request(
            UpdatePullRequestRequest(owner="org", repo="repo", pr_number=6, title="new")
        )
        assert resp.pull_request.title == "pr 6"  # the mapped pre-edit object
        assert pr.edit.call_args.kwargs == {"title": "new"}

    @pytest.mark.asyncio
    async def test_state_only_update_edits_only_the_state(self) -> None:
        ops = _ops()
        pr = ops._gh.get_repo.return_value.get_pull.return_value = _pr(6)
        await ops.update_pull_request(
            UpdatePullRequestRequest(
                owner="org", repo="repo", pr_number=6, state="closed"
            )
        )
        assert pr.edit.call_args.kwargs == {"state": "closed"}

    def test_fieldless_update_request_is_refused_at_the_request_model(self) -> None:
        # Measured boundary: an all-None update never reaches the service because
        # the request model requires at least one changed field.
        from pydantic import ValidationError

        with pytest.raises(ValidationError, match="at least one of title, body, state"):
            UpdatePullRequestRequest(owner="org", repo="repo", pr_number=6)


class TestMergePullRequest:
    """Layered merge guards: config policy outside `_sync`, branch/review checks inside."""

    @pytest.mark.asyncio
    async def test_rebase_merge_is_refused_when_force_push_is_disabled(self) -> None:
        ops = _ops(allow_force_push=False)
        with pytest.raises(GitHubAuthorizationError, match="Rebase merge is disabled"):
            await ops.merge_pull_request(
                MergePullRequestRequest(
                    owner="org", repo="repo", pr_number=6, merge_method="rebase"
                )
            )
        ops._gh.get_repo.assert_not_called()

    @pytest.mark.asyncio
    async def test_protected_base_branch_refuses_the_merge(self) -> None:
        ops = _ops(protected_branches=["main"])
        ops._gh.get_repo.return_value.get_pull.return_value = _pr(6, base_ref="main")
        with pytest.raises(GitHubAuthorizationError, match="protected"):
            await ops.merge_pull_request(
                MergePullRequestRequest(owner="org", repo="repo", pr_number=6)
            )

    @pytest.mark.asyncio
    async def test_missing_approved_review_refuses_when_review_is_required(
        self,
    ) -> None:
        ops = _ops(require_pr_review=True, protected_branches=["main"])
        pr = ops._gh.get_repo.return_value.get_pull.return_value = _pr(
            6, base_ref="feature"
        )
        pr.get_reviews.return_value = [MagicMock(state="COMMENTED")]
        with pytest.raises(GitHubAuthorizationError, match="no approved review"):
            await ops.merge_pull_request(
                MergePullRequestRequest(owner="org", repo="repo", pr_number=6)
            )
        pr.merge.assert_not_called()

    @pytest.mark.asyncio
    async def test_approved_merge_maps_the_status_and_audits_completion(
        self, audit
    ) -> None:
        ops = _ops(require_pr_review=True, protected_branches=["main"])
        pr = ops._gh.get_repo.return_value.get_pull.return_value = _pr(
            6, base_ref="feature"
        )
        pr.get_reviews.return_value = [MagicMock(state="APPROVED")]
        pr.merge.return_value = MagicMock(merged=True, sha="a" * 40, message="ok")
        resp = await ops.merge_pull_request(
            MergePullRequestRequest(
                owner="org",
                repo="repo",
                pr_number=6,
                merge_method="squash",
                commit_title="t",
            )
        )
        assert resp.merged is True
        assert resp.sha == "a" * 40
        assert resp.message == "ok"
        assert pr.merge.call_args.kwargs == {
            "merge_method": "squash",
            "commit_title": "t",
        }
        done = completion_events(audit, "merge_pull_request")
        assert len(done) == 1  # completion record carries the repo identity only
