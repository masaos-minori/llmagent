#!/usr/bin/env python3
"""scripts/mcp_servers/github/github_service_security.py

GitHubSecurityGuards — security policy enforcement mixin for GitHubService.

validate_github_security() is the startup-time entry point: it reports this server's own policy
as a Security Posture from its config object alone, so github-mcp validates itself before HTTP
bind instead of being audited by the Agent.

Methods: _clamp_per_page, _assert_allowed_*, _assert_max_read_file_size,
         _resolve_search_query, _write_github_audit_log, _write_intent_audit,
         _complete_write_audit, bind_call_identity, _resolve_and_check_branch,
         _get_repo, _handle_github_error, _run_github

Dependency direction: service_security → models_config, models_base, mapper
"""

from __future__ import annotations

import asyncio
import fnmatch
import logging
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from http import HTTPStatus
from typing import Any, NoReturn, TypeVar

from audit_store.client import AuditUnavailableError
from audit_store.events import DETAILS_ALLOW_LIST
from github import GithubException
from shared.repo_identity import is_canonical_repo_key, normalize_repo_key
from shared.security.result_dto import (
    REASON_ALLOWLIST_EMPTY,
    REASON_ALLOWLIST_INVALID,
    REASON_CONFIG_INVALID,
    REASON_DESTRUCTIVE_GUARD_MISSING,
    REASON_FORCE_PUSH_ENABLED,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckResult,
    SecurityCheckStatus,
)
from shared.write_outcome import (
    APPLIED_AUDIT_FAILED,
    OUTCOME_UNKNOWN,
)

from mcp_servers.audit import append_event, build_event, count_and_report
from mcp_servers.dispatch import audit_client
from mcp_servers.github.github_models_config import GitHubConfig

logger = logging.getLogger(__name__)

T = TypeVar("T")

# Search-qualifier grammar. Only these three qualifiers can widen or name a
# repository boundary; other terms are preserved as they are (REQ-004). Matched in any
# letter case, so an upper-case spelling is inspected too.
_REPO_QUALIFIER_RE = re.compile(r"repo:(\S+)", re.IGNORECASE)
_OWNER_QUALIFIER_RE = re.compile(r"(?:org|user):(\S+)", re.IGNORECASE)

# Call identity for write-audit records: (session_id, request_id, call_id), bound
# by the dispatcher so a call's intent and completion records name the same ids.
# Empty when no identity is bound.
_CALL_IDENTITY: ContextVar[tuple[str, str, str]] = ContextVar(
    "github_call_identity", default=("", "", "")
)

# The caller-supplied keys that name the operation target. They build the contract `target_id`
# instead of entering `details_json`, so the record names one identity for the target.
_IDENTITY_KEYS = ("path", "branch")


@contextmanager
def bind_call_identity(
    session_id: str, request_id: str, call_id: str
) -> Iterator[None]:
    """Bind the call identity for the current context and reset it on exit."""
    token = _CALL_IDENTITY.set((session_id, request_id, call_id))
    try:
        yield
    finally:
        _CALL_IDENTITY.reset(token)


def _is_balanced(text: str, *, backslash_escapes: bool) -> bool:
    """Report whether parentheses outside double quotes pair up and every quote closes."""
    depth = 0
    quoted = escaped = False
    for char in text:
        if escaped:
            escaped = False
        elif char == "\\" and backslash_escapes:
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char == "(":
            depth += 1
        elif not quoted and char == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0 and not quoted


class GitHubSecurityGuards:
    """Mixin providing security policy enforcement for GitHubService."""

    def __init__(self, gh: Any, cfg: GitHubConfig) -> None:  # noqa: ANN401 — config type varies by server
        """Initialize with GitHub client and config for security guard operations."""
        self._gh = gh
        self._cfg = cfg
        self._default_per_page = cfg.default_per_page
        self._max_per_page = cfg.max_per_page

    def _clamp_per_page(self, per_page: int) -> int:
        """Clamp per_page to the configured maximum to prevent oversized API calls."""
        clamped: int = min(per_page, self._max_per_page)
        return clamped

    def _assert_allowed_repo(self, owner: str, repo: str) -> None:
        """Raise GitHubAuthorizationError if the canonical repository key is not permitted.

        The comparison uses the canonical key from `shared.repo_identity`, so the guard,
        the API slug, and the error text name the same identity for mixed-case input
        (REQ-002). Empty allowed_repos denies all repositories (fail-closed). An entry
        that is not in canonical form can never equal a canonical key, so it is reported
        instead of silently matching nothing.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
        )

        allowed = self._cfg.allowed_repos
        key = normalize_repo_key(owner, repo)
        if not allowed:
            raise GitHubAuthorizationError(
                f"Repository '{key}' is denied: allowed_repos is empty"
            )
        invalid = sum(1 for entry in allowed if not is_canonical_repo_key(entry))
        if invalid:
            raise GitHubAuthorizationError(
                f"Repository '{key}' is denied: allowed_repos contains {invalid} of "
                f"{len(allowed)} entries in a form that cannot match a repository"
            )
        if key not in allowed:
            raise GitHubAuthorizationError(f"Repository not in allowed_repos: {key}")

    @staticmethod
    def _assert_no_dot_segments(value: str, label: str) -> None:
        """Raise GitHubAuthorizationError if a `/`-separated segment is `.` or `..`.

        PyGithub puts paths and branch names into the request URL with `/` and `.`
        unescaped, and the HTTP stack then removes dot segments, so such a value can
        reach a repository other than the one the allowlist check accepted.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
        )

        if any(segment in (".", "..") for segment in value.split("/")):
            raise GitHubAuthorizationError(
                f"{label} '{value}' is denied: '.' and '..' segments are not allowed"
            )

    def _assert_allowed_path(self, path: str) -> None:
        """Raise GitHubAuthorizationError for a dot segment or a denied glob pattern."""
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
        )

        self._assert_no_dot_segments(path, "Path")
        for pattern in self._cfg.path_denylist:
            if fnmatch.fnmatch(path, pattern):
                raise GitHubAuthorizationError(
                    f"Path '{path}' is denied by path_denylist pattern '{pattern}'"
                )

    def _assert_max_file_size(self, content: str, path: str) -> None:
        """Raise GitHubValidationError if file content exceeds max_file_size_kb."""
        from mcp_servers.github.github_models_config import (
            GitHubValidationError,
        )

        max_kb = self._cfg.max_file_size_kb
        if max_kb <= 0:
            return  # 0 = disabled
        size_kb = len(content.encode("utf-8")) / 1024
        if size_kb > max_kb:
            raise GitHubValidationError(
                f"File '{path}' exceeds max_file_size_kb: {size_kb:.1f} KB > {max_kb} KB"
            )

    def _assert_max_read_file_size(self, size: int, path: str) -> None:
        """Raise GitHubValidationError if content metadata size exceeds max_file_read_size_kb.

        Takes the size the API reports in the content metadata, not the decoded length:
        the check must run before decoding (REQ-006). 0 means unlimited, matching the
        `max_file_size_kb` convention.
        """
        from mcp_servers.github.github_models_config import (
            GitHubValidationError,
        )

        max_kb = self._cfg.max_file_read_size_kb
        if max_kb <= 0:
            return  # 0 = unlimited
        size_kb = size / 1024
        if size_kb > max_kb:
            raise GitHubValidationError(
                f"File '{path}' exceeds max_file_read_size_kb: {size_kb:.1f} KB > {max_kb} KB"
            )

    def _write_github_audit_log(self, op: str, **kwargs: object) -> None:
        """Append one structured audit record through the client (Plan row 31, REQ-001).

        The bound call identity supplies the correlation fields: `op` is `tool_name`, `call` is
        `operation_id` so the intent and completion records of one operation group under the same
        operation, and the before/after target identity enters as the condition fields. `phase`
        and the approval-correlation flag stay `details_json` keys. Every operation writes a
        record: there is no second destination
        (ADR-018 INV-06, Fallback Policy) and this writer chooses no failure policy of its own.

        A refused append is the typed client failure state, re-raised as `GitHubAuditError`, the
        consumer-visible error that carries it (REQ-002). Identifiers only — never log sensitive
        payloads (issue/pr/body contents).
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuditError,
        )

        session_id, request_id, call_id = _CALL_IDENTITY.get()
        # A direct call without a phase is the pre-write (intent) record.
        phase = str(kwargs.get("phase", "intent"))
        ident_parts: list[str] = []
        if kwargs.get("repo"):
            ident_parts.append(str(kwargs["repo"]))
        for key in _IDENTITY_KEYS:
            val = kwargs.get(key)
            if val:
                ident_parts.append(f"{key}:{val}")
        target = "|".join(ident_parts) if ident_parts else "-"
        details: dict[str, object] = {
            "phase": phase,
            "approved": True,
            "pre_condition": target,
            "post_condition": target,
        }
        # The contract allow-list is the only gate: a caller-supplied key that the contract
        # does not accept for this event_type is not carried, so this writer invents no
        # vocabulary of its own (REQ-002, REQ-009).
        details.update(
            {
                key: value
                for key, value in kwargs.items()
                if key in DETAILS_ALLOW_LIST["mcp_tool_exec"]
            }
        )
        # GitHub operations are API calls, so the target identity (repo plus any
        # operation-specific identifier) is known both before and after the operation; the
        # record flags it as an approved operation, because it reached the audit step only
        # after passing every guard.
        event = build_event(
            session_id=session_id,
            request_id=request_id,
            operation_id=call_id,
            tool_name=op,
            target_id=target,
            outcome="allowed" if phase == "intent" else "ok",
            details=details,
        )
        try:
            append_event(audit_client(), event)
        except AuditUnavailableError as exc:
            raise GitHubAuditError(f"Audit append failed: {exc}") from exc

    def _write_intent_audit(self, op: str, **fields: object) -> None:
        """Write the intent audit record before the API call (fail closed).

        A failure raises GitHubAuditError before anything is applied, so an
        unaudited write never reaches the API.
        """
        self._write_github_audit_log(op, phase="intent", **fields)

    def _complete_write_audit(self, op: str, **fields: object) -> None:
        """Append the completion audit record after an applied write.

        A refusal does not undo the applied write: it is reported as applied_audit_failed
        through GitHubAppliedAuditError, counted through the shared best-effort counter, and the
        cause is chained. The counter is reporting only; it never decides the failure state.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAppliedAuditError,
            GitHubAuditError,
        )

        try:
            self._write_github_audit_log(op, phase="completion", **fields)
        except GitHubAuditError as e:
            count_and_report(str(e), op)
            raise GitHubAppliedAuditError(f"{APPLIED_AUDIT_FAILED} ({op}): {e}") from e

    def _assert_allowed_branch(self, owner: str, repo: str, branch: str) -> None:
        """Raise GitHubAuthorizationError for a dot segment or a protected branch.

        Patterns follow fnmatch glob syntax: 'main' matches exactly, 'release/*'
        matches any release branch.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
        )

        self._assert_no_dot_segments(branch, "Branch")
        for pattern in self._cfg.protected_branches:
            if fnmatch.fnmatch(branch, pattern):
                raise GitHubAuthorizationError(
                    f"Branch '{branch}' is protected in {owner}/{repo} (matches pattern '{pattern}')"
                )

    def _resolve_search_query(self, query: str) -> str:
        """Return the query string to send to the search API.

        With allow_global_search=false (the default) the query is scoped with one `repo:`
        qualifier per allowlisted entry, and a caller `repo:` qualifier naming a repository
        outside allowed_repos, or an `org:`/`user:` value that is not the owner of an
        allowlisted repository, is refused (REQ-004). Unbalanced parentheses or quotes are
        refused, because they could regroup the appended scope. With allow_global_search=true the
        caller query is returned unchanged (AC-3). The method never calls the client, so a
        refused query reaches the API in neither case.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
        )

        text = (query or "").strip()
        if self._cfg.allow_global_search:
            return text
        allowed = self._cfg.allowed_repos
        # Both readings of a backslash must balance: how the search API treats an
        # escaped quote is not confirmed, so either reading may be the real one.
        if not all(_is_balanced(text, backslash_escapes=e) for e in (True, False)):
            raise GitHubAuthorizationError(
                "Search query has unbalanced parentheses or quotes"
            )
        for raw in _REPO_QUALIFIER_RE.findall(text):
            owner, _, name = raw.partition("/")
            if normalize_repo_key(owner, name) not in allowed:
                raise GitHubAuthorizationError(
                    f"Search query names a repository outside allowed_repos: {raw}"
                )
        owners = {entry.partition("/")[0].lower() for entry in allowed}
        for raw in _OWNER_QUALIFIER_RE.findall(text):
            if raw.lower() not in owners:
                raise GitHubAuthorizationError(
                    f"Search query names an owner outside allowed_repos: {raw}"
                )
        if not allowed:
            raise GitHubAuthorizationError(
                "Search refused: allowed_repos is empty so no repository scope exists"
            )
        scope = " ".join(f"repo:{entry}" for entry in sorted(allowed))
        return f"({text}) {scope}" if text else scope

    def _get_repo(self, owner: str, repo: str) -> Any:  # noqa: ANN401 — config type varies by server
        """Return a PyGithub Repository object for the canonical repository key.

        The allowlist boundary is applied here, so every read and write path that reaches
        the client through this method is covered by one check (REQ-001), and the slug sent
        to the API is the same key the guard compared and the error text names (REQ-002).
        """
        self._assert_allowed_repo(owner, repo)
        return self._gh.get_repo(normalize_repo_key(owner, repo))

    async def _resolve_and_check_branch(
        self, owner: str, repo: str, branch: str
    ) -> None:
        """Resolve the effective branch and apply protected_branches check.

        When branch is "" (unspecified), the default branch is fetched via GitHub API.
        """
        if branch:
            self._assert_allowed_branch(owner, repo, branch)
            return
        # branch="" (unspecified): resolve default branch via GitHub API then check
        default_branch: str = await self._run_github(
            lambda: self._get_repo(owner, repo).default_branch
        )
        self._assert_allowed_branch(owner, repo, default_branch)

    @staticmethod
    def _handle_github_error(e: GithubException) -> NoReturn:
        """Convert a GithubException to a domain exception and raise it.

        Declared as NoReturn so callers do not need to write their own raise.
        """
        from mcp_servers.github.github_models_config import (
            GitHubAuthorizationError,
            GitHubConflictError,
            GitHubNotFoundError,
            GitHubUpstreamError,
            GitHubValidationError,
        )

        status_map: dict[int, type[BaseException]] = {
            HTTPStatus.NOT_FOUND: GitHubNotFoundError,
            HTTPStatus.FORBIDDEN: GitHubAuthorizationError,
            HTTPStatus.CONFLICT: GitHubConflictError,
            HTTPStatus.BAD_REQUEST: GitHubValidationError,
            HTTPStatus.UNPROCESSABLE_ENTITY: GitHubValidationError,
        }
        error_cls = status_map.get(e.status)
        if error_cls is not None:
            msg = "GitHub API error"
            if e.status == HTTPStatus.NOT_FOUND:
                msg = "Resource not found"
            elif e.status == HTTPStatus.FORBIDDEN:
                msg = "GitHub API rate limit exceeded or access denied"
            elif e.status in (HTTPStatus.BAD_REQUEST, HTTPStatus.UNPROCESSABLE_ENTITY):
                msg = f"GitHub API validation error (status={e.status})"
            elif e.status == HTTPStatus.CONFLICT:
                msg = f"GitHub API conflict (status={e.status})"
            raise error_cls(msg)
        raise GitHubUpstreamError(f"GitHub API error (status={e.status})")

    async def _run_github(self, func: Callable[[], T], *, write: bool = False) -> T:
        """Run a synchronous PyGithub call in the thread pool.

        Converts GithubException to domain exceptions so endpoints stay free of
        try/except boilerplate. For a write, an ambiguous transport failure —
        timeout or connection error after the request was sent — becomes
        GitHubOutcomeUnknownError because the write may already have landed
        remotely and must never be retried automatically. requests exceptions are
        OSError subclasses, so OSError plus TimeoutError covers them without
        importing requests. Reads keep the existing behavior.
        """
        from mcp_servers.github.github_models_config import GitHubOutcomeUnknownError

        try:
            return await asyncio.to_thread(func)
        except GithubException as e:
            if write and e.status >= HTTPStatus.INTERNAL_SERVER_ERROR:
                raise GitHubOutcomeUnknownError(
                    f"{OUTCOME_UNKNOWN} ({e.status}): ambiguous upstream failure"
                ) from e
            GitHubSecurityGuards._handle_github_error(e)
        except (OSError, TimeoutError) as e:
            if not write:
                raise
            raise GitHubOutcomeUnknownError(
                f"{OUTCOME_UNKNOWN}: ambiguous transport failure"
            ) from e


def _global_search_check(cfg: GitHubConfig) -> SecurityCheckResult:
    """Report whether search queries are scoped to the repository allowlist.

    `allow_global_search=true` is a valid opt-in, not a broken setting, so it is WARNING:
    the search boundary is switched off while the allowlist still bounds every other
    operation.
    """
    if cfg.allow_global_search:
        return SecurityCheckResult(
            "server.global_search",
            SecurityCheckStatus.WARNING,
            REASON_ALLOWLIST_INVALID,
            "allow_global_search=true so search queries are not scoped to allowed_repos",
        )
    return SecurityCheckResult(
        "server.global_search",
        SecurityCheckStatus.OK,
        REASON_OK,
        "allow_global_search=false so every search query is scoped to allowed_repos",
    )


def _max_file_read_size_check(cfg: GitHubConfig) -> SecurityCheckResult:
    """Report the read-size limit, where `0` means unlimited rather than a broken bound."""
    if cfg.max_file_read_size_kb > 0:
        return SecurityCheckResult(
            "server.max_file_read_size",
            SecurityCheckStatus.OK,
            REASON_OK,
            "max_file_read_size_kb is positive so oversized reads are refused",
        )
    return SecurityCheckResult(
        "server.max_file_read_size",
        SecurityCheckStatus.NOT_APPLICABLE,
        REASON_NOT_APPLICABLE,
        "max_file_read_size_kb is zero so read size is unlimited",
    )


def _presence_check(
    check_id: str,
    satisfied: bool,
    ok_message: str,
    otherwise: tuple[SecurityCheckStatus, str],
    otherwise_message: str,
) -> SecurityCheckResult:
    """OK when `satisfied`, else the given status and reason code."""
    if satisfied:
        return SecurityCheckResult(
            check_id, SecurityCheckStatus.OK, REASON_OK, ok_message
        )
    status, reason = otherwise
    return SecurityCheckResult(check_id, status, reason, otherwise_message)


def validate_github_security(cfg: GitHubConfig) -> list[SecurityCheckResult]:
    """GitHub's own policy checks, in the fixed order the posture contract expects.

    Pure function of the server's own config object: no network call, no filesystem write, and
    no raise for a policy violation. Warning-only policy settings stay WARNING so a currently
    working configuration can still start, exactly as the removed Agent audit left them.

    Messages name the setting and its state. Repository identifiers and denylist patterns are
    raw allowlist values, so only their counts may appear.
    """
    failed = SecurityCheckStatus.FAILED
    warning = SecurityCheckStatus.WARNING
    not_applicable = SecurityCheckStatus.NOT_APPLICABLE
    return [
        _presence_check(
            "server.repo_allowlist",
            bool(cfg.allowed_repos),
            "configured repository allowlist is non-empty",
            (failed, REASON_ALLOWLIST_EMPTY),
            "allowed_repos is empty so every repository operation is denied",
        ),
        _presence_check(
            "server.force_push_policy",
            not cfg.allow_force_push,
            "allow_force_push=false so force pushes are refused",
            (warning, REASON_FORCE_PUSH_ENABLED),
            "allow_force_push=true so destructive pushes are permitted",
        ),
        _presence_check(
            "server.pr_review_required",
            bool(cfg.require_pr_review),
            "require_pr_review=true so the review guard is enforced",
            (warning, REASON_DESTRUCTIVE_GUARD_MISSING),
            "require_pr_review=false so no review guard is configured",
        ),
        _presence_check(
            "server.protected_branches",
            bool(cfg.protected_branches),
            f"protected_branches is configured with {len(cfg.protected_branches or [])} patterns",
            (failed, REASON_CONFIG_INVALID),
            "protected_branches is empty; at least one protected branch pattern is required",
        ),
        _presence_check(
            "server.path_denylist",
            bool(cfg.path_denylist),
            f"path_denylist is configured with {len(cfg.path_denylist or [])} patterns",
            (not_applicable, REASON_NOT_APPLICABLE),
            "path_denylist is empty so no path is denied by pattern",
        ),
        _presence_check(
            "server.max_file_size",
            cfg.max_file_size_kb > 0,
            "max_file_size_kb is positive so oversized writes are refused",
            (not_applicable, REASON_NOT_APPLICABLE),
            "max_file_size_kb is zero or negative so the size limit is disabled",
        ),
        _presence_check(
            "server.per_page_bounds",
            cfg.max_per_page > 0 and cfg.default_per_page <= cfg.max_per_page,
            "default_per_page is within max_per_page so clamping never hides a reversed bound",
            (failed, REASON_CONFIG_INVALID),
            "max_per_page must be positive and default_per_page must not exceed it",
        ),
        _global_search_check(cfg),
        _max_file_read_size_check(cfg),
    ]
