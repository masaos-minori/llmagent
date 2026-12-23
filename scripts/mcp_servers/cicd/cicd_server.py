#!/usr/bin/env python3
"""scripts/mcp_servers/cicd/cicd_server.py

CI/CD MCP server (GitHub Actions backend, port 8012).

Provides HTTP endpoints for triggering and inspecting GitHub Actions workflows.

Security:
  - repo_allowlist: only listed 'owner/repo' slugs are accessible (fail-closed)
  - workflow_allowlist: restrict triggerable workflows (empty = deny all (fail-closed))
  - max_log_size_kb: log output is capped to prevent large data dumps
  - Bearer-token auth via a non-empty auth_token in cicd_mcp_server.toml (required)

Lifecycle:
  - The FastAPI lifespan owns the shared httpx.AsyncClient, builds the service from it, runs
    the side-effect-free read-permission probe, and closes the client on shutdown.

Provided endpoints:
  GET  /v1/tools      MCP tool list
  POST /v1/call_tool  MCP standard tool dispatch
  GET  /health        Health check
"""

from __future__ import annotations

import os
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, cast

import httpx
from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.formatters import fmt_kvlog
from shared.logger import Logger, server_log_path
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import (
    REASON_AUTH_TOKEN_MISSING,
    REASON_DEPENDENCY_UNREACHABLE,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    SecurityCheckStatus,
)
from shared.security.startup_flow import enforce_posture_gate, run_startup_validation

from mcp_servers.audit import AuditEmission, audit_failure_count, count_and_report
from mcp_servers.cicd.cicd_models import (
    CICD_OWN_CONFIG_FILE,
    EXCEPTION_ERROR_CODES,
    CicdAuthorizationError,
    CicdConfig,
    CicdConflictError,
    CicdNotFoundError,
    CicdRateLimitError,
    CicdUpstreamError,
    CicdValidationError,
    canonical_repo_key,
)
from mcp_servers.cicd.cicd_service_business import CiCdService
from mcp_servers.cicd.cicd_service_defs import (
    _GITHUB_API_BASE,
    CiBackend,
    build_auth_headers,
)
from mcp_servers.cicd.cicd_service_github_actions import (
    bind_call_identity,
    dispatch_reconciler,
)
from mcp_servers.cicd.cicd_service_guards import (
    ProbeOutcome,
    probe_check,
    validate_cicd_security,
)
from mcp_servers.cicd.cicd_tools import TOOL_LIST
from mcp_servers.cicd.exception_handlers import setup_exception_handlers
from mcp_servers.control_api import register_reconciler
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool, ToolArgs
from mcp_servers.server import (
    MCPServer,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)

SERVER_NAME = "cicd-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))

_cfg = CicdConfig.load()
# The lifespan is the single owner of the shared client and of the service built from it,
# so nothing is constructed at import time (REQ-008). Tests inject their own client through
# the same `build_service()` parameter.
_http_client: httpx.AsyncClient | None = None
_service: CiCdService | None = None
# The outcome the lifespan probe stores for health (REQ-003).
_probe_outcome: ProbeOutcome | None = None

CICD_SERVER_KEY = "cicd"


def resolve_effective_credential(cfg: CicdConfig) -> str:
    """Return the effective GitHub credential.

    The environment variable wins; the config value is the fallback. An empty
    environment variable falls back to the config value. The value is returned
    without recording it, mirroring require_auth_token() in scripts/mcp_servers/server.py.
    """
    env_token = os.environ.get("GITHUB_TOKEN")
    if env_token:
        return env_token
    return cfg.github_token


def _cicd_security_view(cfg: CicdConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only scalars and counts are carried: `auth_token` and `github_token` are Secrets and
    every `repo_allowlist` / `workflow_allowlist` value is an allowlist entry, so none of
    them is hashed by value.
    """
    return {
        "own_config_file": CICD_OWN_CONFIG_FILE,
        "repo_allowlist_count": len(cfg.repo_allowlist),
        "workflow_allowlist_count": len(cfg.workflow_allowlist),
        "max_log_size_kb": cfg.max_log_size_kb,
    }


def _build_security_posture() -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks, and this module does not
    re-read cicd_mcp_server.toml or rebuild the service. The posture is built at import, before
    the lifespan builds the service, so the backend argument is always `None`: the backend
    availability check is reported not_applicable for that stage and the reachability dimension
    is reported by the lifespan probe.
    """
    return run_startup_validation(
        CICD_SERVER_KEY,
        own_config_file=CICD_OWN_CONFIG_FILE,
        config_view=_cicd_security_view(_cfg),
        auth_token=_cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_cicd_security(
            None,
            _cfg.repo_allowlist,
            _cfg.workflow_allowlist,
            resolve_effective_credential(_cfg),
        ),
    )


_security_posture: SecurityPosture = _build_security_posture()


def _cicd_tool_availability(cfg: CicdConfig, tool_name: str) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a single cicd tool by name."""
    if not cfg.repo_allowlist:
        return False, "repo_allowlist is empty"
    if tool_name == "trigger_workflow" and not cfg.workflow_allowlist:
        return False, "workflow_allowlist is empty"
    return True, ""


def _probe_rate_limit_reason(response: httpx.Response) -> str:
    """Map the probe response's rate-limit header to a shared reason code."""
    remaining = response.headers.get("x-ratelimit-remaining")
    if remaining is None:
        return REASON_NOT_APPLICABLE
    try:
        return REASON_OK if int(remaining) > 0 else REASON_DEPENDENCY_UNREACHABLE
    except ValueError:
        return REASON_NOT_APPLICABLE


async def run_read_permission_probe(
    cfg: CicdConfig, http: httpx.AsyncClient, effective_credential: str
) -> ProbeOutcome:
    """Run the side-effect-free read-permission probe against the first allowlist entry.

    Only a read is made: dispatch permission stays `not_applicable` because no
    side-effect-free endpoint exposes a write permission (REQ-003). The credential is used in
    the request header only and never recorded or echoed. An empty allowlist has no target,
    so no probe runs.
    """
    if not cfg.repo_allowlist:
        return ProbeOutcome(
            REASON_NOT_APPLICABLE, REASON_NOT_APPLICABLE, REASON_NOT_APPLICABLE
        )
    if not effective_credential:
        return ProbeOutcome(
            REASON_AUTH_TOKEN_MISSING, REASON_NOT_APPLICABLE, REASON_NOT_APPLICABLE
        )
    target = canonical_repo_key(cfg.repo_allowlist[0])
    try:
        response = await http.get(
            f"{_GITHUB_API_BASE}/repos/{target}/actions/workflows",
            headers=build_auth_headers(effective_credential),
        )
    except httpx.HTTPError:
        return ProbeOutcome(
            REASON_DEPENDENCY_UNREACHABLE,
            REASON_DEPENDENCY_UNREACHABLE,
            REASON_NOT_APPLICABLE,
        )
    rate_limit = _probe_rate_limit_reason(response)
    if response.status_code == 200:
        return ProbeOutcome(REASON_OK, REASON_OK, rate_limit)
    read = (
        REASON_AUTH_TOKEN_MISSING
        if response.status_code in (401, 403)
        and rate_limit != REASON_DEPENDENCY_UNREACHABLE
        else REASON_DEPENDENCY_UNREACHABLE
    )
    return ProbeOutcome(read, REASON_OK, rate_limit)


def build_service(cfg: CicdConfig, http: httpx.AsyncClient) -> CiCdService:
    """Construct a CiCdService from a typed config object and the injected client.

    The HTTP client is injected by the caller (the lifespan owns it), so this factory never
    creates one and has no shutdown path of its own. Tests inject their own client through the
    same parameter.
    """
    github_token = resolve_effective_credential(cfg)
    if not github_token:
        logger.warning(
            "cicd-mcp: GITHUB_TOKEN is not set; API rate limit will be 60 req/hr",
        )
    from mcp_servers.cicd.cicd_service_github_actions_composite import (
        GitHubActionsCompositeBackend,
    )

    backend: CiBackend = GitHubActionsCompositeBackend(
        github_token=github_token,
        max_log_size_kb=cfg.max_log_size_kb,
        http=http,
    )
    return CiCdService(cfg=cfg, backend=backend)


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Own the shared client, build the service from it, and run the probe (REQ-008, REQ-003)."""
    global _http_client, _service, _probe_outcome
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        _http_client = http_client
        _service = build_service(_cfg, http_client)
        _probe_outcome = await run_read_permission_probe(
            _cfg, http_client, resolve_effective_credential(_cfg)
        )
        yield


app = FastAPI(
    title="cicd-mcp",
    version="1.0.0",
    description="CI/CD (GitHub Actions) MCP server",
    lifespan=_lifespan,
)

attach_auth_middleware(
    app,
    require_auth_token("cicd-mcp", "MCP_CICD_AUTH_TOKEN", _cfg.auth_token),
)
setup_exception_handlers(app)

# Reconciler registration at the control-API seam (mcpdl004 REQ-004, mcpci002 REQ-007):
# the run lookup answers from the recorded correlation digest without re-executing the
# dispatch. `trigger_workflow` is the entry CICD_WRITE_TOOLS pins
# (scripts/shared/tool_constants.py:76) and stays non-retryable.
register_reconciler("trigger_workflow", dispatch_reconciler)


# ──────────────────────────────────────────────────────────────────────────────
# Tool dispatch
# ──────────────────────────────────────────────────────────────────────────────


def _require_service() -> CiCdService:
    """Return the service the lifespan built; construction is not an import-time step (REQ-008)."""
    if _service is None:
        raise RuntimeError("cicd-mcp: the service is not built; the lifespan owns it")
    return _service


async def _dispatch_cicd_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Route CI/CD tool calls through the service's dispatch table."""
    return await dispatch_tool(
        _require_service().get_dispatch_table(), name, args, context=context
    )


# ──────────────────────────────────────────────────────────────────────────────
# Audit emission (mcpci004 REQ-005, REQ-006, REQ-007)
# ──────────────────────────────────────────────────────────────────────────────

# The counter is the shared one in `scripts/mcp_servers/audit.py`: this file reports a
# best-effort failure through `count_and_report()`, so a skip is never read as success, and
# reports it through `audit_failure_count()`. The counter is reporting only; it never decides
# the failure state, which is the refused append at the call boundary (INV-04).

# Categories that are a failure during the tool's work rather than a refusal before it.
# `DispatchResult.outcome` yields only ok or error, so `call_tool()` classifies the
# rejected categories itself: a call refused before the tool's work is `rejected`, a
# failure during it is `error`.
_FAILURE_CATEGORIES = frozenset(
    {"upstream_error", "unexpected_error", "dedup_store_error"}
)


def _audit_target(args: ToolArgs) -> str:
    """Return the normalized `owner/repo` target for the record (REQ-006).

    A slug that cannot be normalized is reported as requested, never rewritten, so the
    record still identifies what the caller asked for. A call refused before its
    arguments are read has no target and reports "-".
    """
    requested = args.get("repo", "")
    if not isinstance(requested, str) or not requested:
        return "-"
    try:
        return canonical_repo_key(requested)
    except CicdValidationError:
        return requested


def _emit_audit(
    emission: AuditEmission,
    *,
    action: str,
    target: str,
    outcome: str,
    error_code: str,
    details: dict[str, str],
) -> None:
    """Emit the record; a refused append is reported and counted, never raised (REQ-007).

    The never-propagate policy is the owner's decision on 20261127, matching
    `scripts/mcp_servers/git/git_server.py`; the raise-on-failure pattern of
    `scripts/mcp_servers/github/github_service_security.py` is the rejected alternative.
    The refusal is reported through `count_and_report()`, the single best-effort report path,
    so a skipped record is visible as a counted failure rather than as success.
    """
    try:
        emission.emit(
            target=target, outcome=outcome, error_code=error_code, details=details
        )
    except AuditUnavailableError as exc:
        count_and_report(str(exc), action)


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/v1/tools")
async def list_tools(include_disabled: bool = False) -> dict[str, Any]:
    """List available CI/CD tools with schema_version and server_key="cicd"."""
    annotated = [
        {**t, "enabled": enabled, "disabled_reason": reason}
        for t in TOOL_LIST
        for enabled, reason in [_cicd_tool_availability(_cfg, t["name"])]
    ]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        CICD_SERVER_KEY,
        include_disabled=include_disabled,
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Dispatch an MCP tool call through the CI/CD service with audit logging.

    Exactly one record per authenticated call is written from `finally`, so the disabled
    path, the validation path, and an exception raised by the handler are all covered
    (REQ-005, AC-4), following `scripts/mcp_servers/web_search/web_search_server.py`.
    The record carries the normalized target and the stable error code, and never a
    token, a workflow input value, or raw upstream payload text (REQ-006, AC-5). The
    response shape is unchanged.
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        idempotency_key=idempotency_key,
    )
    t0 = time.perf_counter()
    outcome = "rejected"
    error_code = ""
    details: dict[str, str] = {}
    try:
        enabled, reason = _cicd_tool_availability(_cfg, req.name)
        if not enabled:
            # Refused before the tool's work, so the category is a rejection.
            error_code = "tool_disabled"
            return CallToolResponse(result=f"Tool disabled: {reason}", is_error=True)
        try:
            exec_ctx = extract_execution_context(request, req.name, req.args)
        except ExecutionContextError as exc:
            error_code = "validation_error"
            return CallToolResponse(result=f"Validation error: {exc}", is_error=True)
        # The call identity is bound around the dispatch so the backend can record the
        # correlation keyed by the call key, the same key the control API looks up
        # (github precedent: github_service_security.bind_call_identity).
        with bind_call_identity(session_id, request_id, exec_ctx.idempotency_key):
            r = await _dispatch_cicd_tool(req.name, req.args, context=exec_ctx)
        ms = (time.perf_counter() - t0) * 1000
        logger.info(fmt_kvlog("call_tool", tool=req.name, ms=f"{ms:.0f}"))
        # `DispatchResult.error_type` is the dispatch DTO name; the contract field the record
        # carries is `error_code`, so the value is read from the DTO and stored under the
        # contract name.
        error_code = r.error_type or ""
        if not r.is_error:
            outcome = "ok"
        else:
            outcome = "error" if error_code in _FAILURE_CATEGORIES else "rejected"
        return _to_call_tool_response(r)
    except CicdAuthorizationError:
        # The allowlist guard refuses the call before the tool's work, so the outcome is
        # a rejection. The error code is the models row's vocabulary value, not
        # `type(exc).__name__` (Plan Design decision, Error-code home).
        error_code = EXCEPTION_ERROR_CODES[CicdAuthorizationError]
        raise
    except (
        CicdNotFoundError,
        CicdValidationError,
        CicdUpstreamError,
        CicdConflictError,
        CicdRateLimitError,
    ) as exc:
        outcome = "error"
        error_code = EXCEPTION_ERROR_CODES[type(exc)]
        raise
    except Exception:
        outcome = "error"
        error_code = "unexpected_error"
        raise
    finally:
        details["duration_ms"] = f"{(time.perf_counter() - t0) * 1000:.0f}"
        _emit_audit(
            emission,
            action=req.name,
            target=_audit_target(req.args),
            outcome=outcome,
            error_code=error_code,
            details=details,
        )


@app.get("/health")
async def health() -> JSONResponse:
    """Health check: the effective credential and the lifespan probe outcome (REQ-001, REQ-003).

    Only failures become dependency entries, so an OK or not_applicable probe leaves the dict
    empty and `make_health_response()`'s ready rule is unchanged. The probe status comes from
    `probe_check()`, the same policy the posture uses, so health and the posture cannot
    disagree. The token itself is never exposed.
    """
    deps: dict[str, str] = {}
    try:
        effective = resolve_effective_credential(_cfg)
        if not effective:
            deps["github_token"] = "not_set"
        elif _probe_outcome is not None:
            probe = probe_check(_probe_outcome)
            if probe.status is SecurityCheckStatus.FAILED:
                deps["credential_probe"] = probe.reason_code
    except (RuntimeError, OSError):
        deps["config"] = "check failed"
    details: dict[str, object] = {"service": "cicd-mcp"}
    # UNK-02, decided at implementation: the audit-failure counter is exposed here, the
    # pattern `scripts/mcp_servers/git/git_server.py` uses (the file the owner's
    # never-propagate policy decision referenced), so incident review sees audit-write
    # failures without parsing logs. The value comes from the shared counter in
    # `scripts/mcp_servers/audit.py`, which every entry file reports through, so health cannot
    # show a count for one process that is narrower than the process actually had.
    details["audit_failure_count"] = audit_failure_count()
    details.update(dedup_health_details())
    result: JSONResponse = make_health_response(
        deps, details, security=_security_posture
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class CiCdMCPServer(MCPServer):
    """MCPServer subclass for cicd-mcp (GitHub Actions backend)."""

    server_name = SERVER_NAME
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = CICD_SERVER_KEY
    http_port = 8012
    own_config_file = CICD_OWN_CONFIG_FILE
    app_module = "mcp_servers.cicd.cicd_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Dispatch a tool by name with the given arguments via the CI/CD service."""
        return await _dispatch_cicd_tool(name, args, context=context)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
    `shared.security.startup_flow.enforce_posture_gate`.

    This wrapper supplies only its posture, logger, and label "cicd-mcp".
    """
    enforce_posture_gate(_security_posture, logger, "cicd-mcp")


if __name__ == "__main__":
    server = CiCdMCPServer()
    server.run_http()
