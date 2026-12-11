#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_server.py

Local git operations MCP server (port 8014).

Provides an HTTP API via FastAPI for safe git operations against allowlisted repositories.

Security:
  - Operations are restricted to repositories in allowed_repo_paths (fail-closed)
  - read_only=true (default) prevents all write operations (add/commit/checkout/pull/push)
  - All write tools support dry_run=True for preview without side effects
  - Bearer-token auth via a non-empty auth_token in git_mcp_server.toml (required)

Provided endpoints:
  GET  /v1/tools      MCP tool list
  POST /v1/call_tool  MCP standard tool dispatch
  GET  /health        Health check
"""

from __future__ import annotations

import asyncio
import shutil
import time
from collections.abc import Mapping
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.formatters import fmt_kvlog
from shared.logger import Logger
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import SecurityCheckStatus
from shared.security.startup_flow import run_startup_validation
from shared.tool_constants import GIT_WRITE_TOOLS

from mcp_servers.audit import (
    append_event,
    audit_failure_count,
    build_event,
    count_and_report,
    path_identifier,
)
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import (
    ExecutionContext,
    ExecutionContextError,
)
from mcp_servers.git.errors import (
    OK_REJECTION,
    GitPolicyError,
    GitServiceError,
    Rejection,
    TerminationResult,
    WriteOutcomeError,
)
from mcp_servers.git.git_models import (
    GitConfig,
)
from mcp_servers.git.git_security import (
    _resolve_repo_path,
    is_within_allowed_paths,
    validate_git_security,
)
from mcp_servers.git.git_service import build_service
from mcp_servers.git.git_tools import TOOL_LIST
from mcp_servers.git.repository_state import RepositoryState
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool
from mcp_servers.server import (
    MCPServer,
    _FastAPIApp,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)

logger = Logger(__name__, "/opt/llm/logs/git-mcp.log")

_cfg = GitConfig.load()
_service = build_service(_cfg)

GIT_SERVER_KEY = "git"
GIT_OWN_CONFIG_FILE = "git_mcp_server.toml"


def _git_security_view(cfg: GitConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only scalars and counts are carried: `auth_token` and every
    `allowed_repo_paths` / `allowed_remote_urls` value are never hashed by value.
    """
    return {
        "own_config_file": GIT_OWN_CONFIG_FILE,
        "allowed_repo_paths_count": len(cfg.allowed_repo_paths),
        "read_only": cfg.read_only,
        "protected_branches_count": len(cfg.protected_branches),
        "allowed_remote_urls_count": len(cfg.allowed_remote_urls),
        "allow_detached_head": cfg.allow_detached_head,
        "max_log_entries": cfg.max_log_entries,
    }


def _build_security_posture() -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks, and this module does not
    re-read git_mcp_server.toml.
    """
    return run_startup_validation(
        GIT_SERVER_KEY,
        own_config_file=GIT_OWN_CONFIG_FILE,
        config_view=_git_security_view(_cfg),
        auth_token=_cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_git_security(
            list(_cfg.allowed_repo_paths), _cfg.read_only
        ),
    )


_security_posture: SecurityPosture = _build_security_posture()


def _validate_pre_snapshot(path: str) -> tuple[bool, Rejection]:
    """Validate that *path* is accessible and contains a Git repository before calling snapshot.

    Returns (ok, rejection); the rejection carries the condition code and the redacted detail.
    Every branch here is a pre-snapshot validation failure, so the code is the registered
    `validation_error` (`REQ-005`); `ok=True` means the path is safe to pass to snapshot().

    This function performs synchronous file-system operations; callers should invoke it
    via ``_validate_pre_snapshot_async`` to avoid blocking the event loop.
    """
    try:
        import os as _os

        if not _os.path.exists(path):
            return False, Rejection(
                "validation_error", "repository path does not exist"
            )
        if not _os.access(path, _os.R_OK):
            return False, Rejection(
                "validation_error", "repository path is not readable"
            )
        # Check for .git directory or bare repo indicator
        has_git = _os.path.isdir(_os.path.join(path, ".git"))
        if not has_git:
            # Bare repos have HEAD directly inside the root
            has_bare = _os.path.isfile(_os.path.join(path, "HEAD"))
            if not has_bare:
                return False, Rejection(
                    "validation_error", "path is not a Git repository"
                )
        return True, OK_REJECTION
    except PermissionError:
        return False, Rejection(
            "validation_error", "permission denied accessing repository"
        )


async def _validate_pre_snapshot_async(path: str) -> tuple[bool, Rejection]:
    """Async wrapper around ``_validate_pre_snapshot`` to avoid blocking the event loop."""
    return await asyncio.to_thread(_validate_pre_snapshot, path)


def _serialize_state(state: RepositoryState | None) -> dict[str, object] | None:
    """Serialize a RepositoryState to a JSON-safe dict.

    The repository identity enters as the root-relative identifier the contract accepts, not as
    an absolute path: `validate_event()` refuses a path in any carried value, so the condition
    fields can only hold the identity `path_identifier()` produces (Plan row 34, REQ-009).
    """
    if state is None:
        return None
    return {
        "path": path_identifier(state.path, _cfg.allowed_repo_paths),
        "is_dirty": state.is_dirty,
        "head_type": state.head_type,
        "active_branch": state.active_branch,
        "untracked_file_count": state.untracked_file_count,
        "protected_branch": state.protected_branch,
        "ref_valid": state.ref_valid,
    }


def _rejection_text(code: str, detail: str) -> str:
    """Render a rejection for the MCP result as `<code>: <detail>`.

    The code is the contract field the client reads; the detail stays as human-readable text
    (REQ-005). `GitPolicyError` renders the same shape, so both paths report one form.
    """
    return f"{code}: {detail}"


def _sanitize_for_audit(value: str) -> str:
    """Redact sensitive portions of a path for audit logging.

    Absolute paths (starting with /) always produce an empty first component after
    splitting by "/", so paths with <= 3 components are fully redacted to prevent
    sensitive system paths like /etc or /root from being logged in full.
    """
    if not value:
        return ""
    parts = value.split("/")
    if len(parts) <= 3:
        return "***"
    return "/".join(["***"] + parts[-2:])


def _emit_audit_event(
    *,
    session_id: str,
    request_id: str,
    action: str,
    target: str,
    outcome: str,
    write_outcome: str = "",
    error_code: str = "",
    idempotency_key: str = "",
    details: Mapping[str, object] | None = None,
) -> None:
    """Append one record through the client this process bound with its server key (Plan row 34).

    The wrapper no longer swallows. The retired version counted a failure in a private counter and
    logged one line, so a missing record could still be read as a success; here a refused append is
    the typed `AuditUnavailableError` and is reported through the shared best-effort counter that
    the health endpoint exposes (REQ-011, INV-04).

    The condition and target fields are `details_json` entries, the repository identity is
    `target_id`, and `server_key` is not a record field: it is the `service` value the client
    stamps, so this process's client is built with the git server key (Plan row 24).
    """
    event = build_event(
        session_id=session_id,
        request_id=request_id,
        idempotency_key=idempotency_key,
        tool_name=action,
        target_type="repository",
        target_id=path_identifier(target, _cfg.allowed_repo_paths) if target else "",
        outcome=outcome,
        write_outcome=write_outcome,
        error_code=error_code,
        details=details,
    )
    try:
        append_event(audit_client(), event)
    except AuditUnavailableError as exc:
        # Reported rather than hidden: the record is missing, and the count says so.
        count_and_report(str(exc), action)


app = FastAPI(
    title="git-mcp",
    version="1.0.0",
    description="Local git operations MCP server",
)

attach_auth_middleware(
    cast(_FastAPIApp, app),
    require_auth_token("git-mcp", "MCP_GIT_AUTH_TOKEN", _cfg.auth_token),
)


@app.exception_handler(GitServiceError)
async def _on_git_service_error(_req: Request, exc: GitServiceError) -> JSONResponse:
    """Handle git service errors by returning a 500 response."""
    return JSONResponse({"detail": str(exc)}, status_code=500)


@app.exception_handler(WriteOutcomeError)
async def _on_write_outcome_error(
    _req: Request, exc: WriteOutcomeError
) -> JSONResponse:
    """Handle an attributed write rejection by reporting the values the record carries.

    The response reports the same condition, write-outcome, and termination values the
    audit record holds, so a caller cannot see a code the record does not have. The
    message text is detail, not the contract (`REQ-005`); the recorded termination step
    is reported only when the exception instance carries one, the same condition the
    record's details hold (`REQ-004`).
    """
    payload: dict[str, str] = {
        "detail": str(exc),
        "error_code": exc.condition,
        "write_outcome": exc.outcome,
    }
    if exc.termination_result is not None:
        payload["termination_result"] = exc.termination_result
    return JSONResponse(payload, status_code=500)


# ──────────────────────────────────────────────────────────────────────────────
# Tool dispatch
# ──────────────────────────────────────────────────────────────────────────────


def _git_tool_availability(cfg: GitConfig, tool_name: str) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a single git tool by name."""
    if not cfg.allowed_repo_paths:
        return False, "allowed_repo_paths is empty"
    if cfg.read_only and tool_name in GIT_WRITE_TOOLS:
        return False, "read_only=true"
    return True, ""


def _annotate_tool(tool: McpTool, cfg: GitConfig) -> dict[str, Any]:
    """Return a copy of tool with server_key and availability fields attached."""
    enabled, reason = _git_tool_availability(cfg, tool["name"])
    return {
        **tool,
        "server_key": "git",
        "enabled": enabled,
        "disabled_reason": reason,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/v1/tools")
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """List available MCP tools with schema_version and server key annotation."""
    annotated = [_annotate_tool(t, _cfg) for t in TOOL_LIST]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        "git",
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Handle a generic MCP call_tool request with one audit record per call.

    The record is appended through the client this process bound with the git server key, and the
    optional condition and target fields are `details_json` entries (Plan row 34). A refused append
    is reported through the shared counter rather than swallowed.
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    enabled, disabled_reason = _git_tool_availability(_cfg, req.name)
    if not enabled:
        # The boundary refuses a side-effecting call before the handler runs, so a disabled tool is
        # recorded as `rejected` with its own code (REQ-002).
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code="tool_disabled",
        )
        return CallToolResponse(
            result=f"Tool disabled: {disabled_reason}", is_error=True
        )
    try:
        req.validate_args()
    except ValueError as e:
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code="validation_error",
        )
        return CallToolResponse(result=f"Validation error: {e}", is_error=True)
    t0 = time.perf_counter()
    try:
        exec_ctx = extract_execution_context(request, req.name, req.args)
    except ExecutionContextError as exc:
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code="validation_error",
        )
        return CallToolResponse(result=f"Validation error: {exc}", is_error=True)
    repo_path = cast(str, req.args.get("repo_path", ""))
    requested = _sanitize_for_audit(repo_path)
    ok, reason, resolved = _resolve_repo_path(repo_path)
    if not ok:
        logger.info(
            fmt_kvlog("call_tool", tool=req.name, ms=f"{time.perf_counter() - t0:.0f}")
        )
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code=reason.code,
            details={"requested_target": requested},
        )
        return CallToolResponse(
            result=_rejection_text(reason.code, reason.detail), is_error=True
        )
    # Enforce allowed_repo_paths containment using component-aware checking.
    within, deny = is_within_allowed_paths(resolved, _cfg.allowed_repo_paths)
    if not within:
        logger.info(
            fmt_kvlog("call_tool", tool=req.name, ms=f"{time.perf_counter() - t0:.0f}")
        )
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code=deny.code,
        )
        return CallToolResponse(
            result=_rejection_text(deny.code, deny.detail), is_error=True
        )
    # Reject missing/inaccessible/non-repository paths before snapshot.
    ok, reason = await _validate_pre_snapshot_async(resolved)
    if not ok:
        logger.info(
            fmt_kvlog("call_tool", tool=req.name, ms=f"{time.perf_counter() - t0:.0f}")
        )
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            idempotency_key=idempotency_key,
            action=req.name,
            target="",
            outcome="rejected",
            error_code=reason.code,
            details={"requested_target": requested},
        )
        return CallToolResponse(
            result=_rejection_text(reason.code, reason.detail), is_error=True
        )
    active_ref = cast(str, req.args.get("branch", "")) or ""
    result: DispatchResult | None = None
    outcome: str = ""
    write_outcome: str = ""
    error_code: str = ""
    policy_exc: GitPolicyError | None = None
    outcome_exc: WriteOutcomeError | None = None
    service_exc: GitServiceError | None = None
    termination: TerminationResult | None = None
    # Both snapshots this file opens are released through the context-manager form.
    with RepositoryState.snapshot(
        resolved, protected_branches=_cfg.protected_branches, active_ref=active_ref
    ) as pre_state:
        try:
            result = await dispatch_tool(
                _service.get_dispatch_table(),
                req.name,
                req.args,
                context=exec_ctx,
            )
        except WriteOutcomeError as exc:
            outcome_exc = exc
            # A write outcome is the separate closed vocabulary, not an `outcome` value, so the
            # record keeps `error` here and the classified value in `write_outcome`. The condition
            # name the attribution point decided is the record's `error_code` and the response's
            # `error_code`, so the two views show the same value (`REQ-005`).
            outcome, write_outcome, error_code = "error", exc.outcome, exc.condition
            termination = exc.termination_result
        except GitPolicyError as exc:
            policy_exc = exc
            outcome, write_outcome = "rejected", ""
        except GitServiceError as exc:
            service_exc = exc
            outcome, write_outcome = "error", ""
        else:
            outcome = "rejected" if result.is_error else "ok"
            write_outcome = result.write_outcome
        post_state = RepositoryState.snapshot(
            resolved, protected_branches=_cfg.protected_branches, active_ref=active_ref
        )
        with post_state:
            ms = (time.perf_counter() - t0) * 1000
            logger.info(fmt_kvlog("call_tool", tool=req.name, ms=f"{ms:.0f}"))
            # The record is appended before an exception is re-raised, so a write whose outcome
            # cannot be confirmed still produces a record (AC-4).
            details: dict[str, object] = {
                "pre_condition": _serialize_state(pre_state),
                "post_condition": _serialize_state(post_state),
                "requested_target": requested,
                "canonical_target": path_identifier(resolved, _cfg.allowed_repo_paths),
            }
            if termination is not None:
                # The recorded step enters as the registered detail key, not a record
                # field, and the response handler reads the same value from the same
                # exception instance (REQ-004).
                details["termination_result"] = termination
            _emit_audit_event(
                session_id=session_id,
                request_id=request_id,
                idempotency_key=idempotency_key,
                action=req.name,
                target=resolved,
                outcome=outcome,
                write_outcome=write_outcome,
                error_code=error_code,
                details=details,
            )
    if service_exc is not None:
        raise service_exc
    if outcome_exc is not None:
        raise outcome_exc
    if policy_exc is not None:
        return CallToolResponse(
            result=_rejection_text(policy_exc.code, policy_exc.detail), is_error=True
        )
    assert result is not None
    return _to_call_tool_response(result)


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint verifying git availability."""
    deps: dict[str, str] = {}
    try:
        if shutil.which("git") is None:
            deps["git"] = "git not found in PATH"
    except OSError:
        deps["git"] = "check failed"
    details: dict[str, object] = {
        "service": "git-mcp",
        "audit_failure_count": audit_failure_count(),
    }
    details.update(dedup_health_details())
    result: JSONResponse = make_health_response(
        deps, details, security=_security_posture
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class GitMCPServer(MCPServer):
    """MCPServer subclass for git-mcp.

    Explicitly declares ``http_host = "127.0.0.1"`` to match other MCP server
    subclasses and prevent regressions if the base-class default changes.
    Provides a ``dispatch()`` method override to maintain consistency with other
    subclasses and prevent ``NotImplementedError`` when called programmatically.
    """

    server_name = "git-mcp"
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = "git"
    http_host = "127.0.0.1"
    http_port = 8014
    own_config_file = "git_mcp_server.toml"
    app_module = "mcp_servers.git.git_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Delegate a tool call to the git service's dispatch table."""
        return await dispatch_tool(
            _service.get_dispatch_table(), name, args, context=context
        )


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated (AC-003).

    The gate reads only `validated`: the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so this module never
    invents its own Ready rule. The log line carries check ids and reason codes only;
    configured repository roots are sensitive paths.
    """
    if _security_posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in _security_posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error("git-mcp: security posture FAILED (%s) — refusing to bind", failed)
    raise SystemExit(1)


if __name__ == "__main__":
    _enforce_posture_gate()
    server = GitMCPServer()
    server.run_http()
