#!/usr/bin/env python3
"""scripts/mcp_servers/shell/shell_server.py

MCP server for sandboxed shell command execution (port 8009).

Provides an HTTP API via FastAPI for executing whitelisted shell commands.
Security:
  - argv[0] must be in the configured command allowlist
  - cwd must be under shell_cwd_allowed_dirs
  - Resource limits applied via setrlimit in child process
  - All executions append one audit record through the audit client; there is no dedicated
    shell audit log file (plan auditsql003 row 33)
  - Service runs as llm-agent (non-root) OS user

Provided endpoints:
  GET  /health      Health check
  GET  /v1/tools    List available MCP tools
  POST /v1/call_tool Dispatch an MCP tool call through the shared path
"""

import shutil
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.logger import Logger
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import SecurityCheckStatus
from shared.security.startup_flow import run_startup_validation

from mcp_servers.audit import AuditEmission, count_and_report
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool
from mcp_servers.server import (
    MCPServer,
    ToolArgs,
    _FastAPIApp,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)
from mcp_servers.shell.shell_models import (
    ShellAuthorizationError,
    ShellConfig,
    ShellValidationError,
    load_shell_policy,
)
from mcp_servers.shell.shell_service import ShellService, build_service
from mcp_servers.shell.shell_service_static_helpers import validate_shell_security
from mcp_servers.shell.shell_tools import TOOL_LIST

logger = Logger(__name__, "/opt/llm/logs/shell-mcp.log")

SHELL_SERVER_KEY = "shell"
SHELL_OWN_CONFIG_FILE = "shell_mcp_server.toml"

_cfg: ShellConfig = ShellConfig.load()
_service: ShellService = build_service(load_shell_policy())


def _shell_security_view(cfg: ShellConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only scalars and counts are carried: allowlist entries, cwd values, the audit log
    path, the execution user, the shell path, and auth_token are never hashed by value.
    """
    return {
        "own_config_file": SHELL_OWN_CONFIG_FILE,
        "sandbox_backend": cfg.shell_sandbox_backend,
        "command_allowlist_count": len(cfg.command_allowlist),
        "cwd_allowed_dirs_count": len(cfg.shell_cwd_allowed_dirs),
        "env_allowlist_count": len(cfg.env_allowlist),
        "max_timeout_sec": cfg.max_timeout_sec,
        "max_output_kb": cfg.max_output_kb,
        "max_memory_mb": cfg.max_memory_mb,
        "kill_policy": cfg.kill_policy,
    }


def _build_security_posture() -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks, and this module does not
    re-read shell_mcp_server.toml or the shell policy.
    """
    return run_startup_validation(
        SHELL_SERVER_KEY,
        own_config_file=SHELL_OWN_CONFIG_FILE,
        config_view=_shell_security_view(_cfg),
        auth_token=_cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_shell_security(
            _cfg.shell_sandbox_backend, _cfg.command_allowlist
        ),
    )


_security_posture: SecurityPosture = _build_security_posture()


def _shell_tool_availability(cfg: ShellConfig, tool_name: str) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a single shell tool by name."""
    if not cfg.command_allowlist:
        return False, "command_allowlist is empty"
    return True, ""


app = FastAPI(
    title="shell-mcp",
    version="1.0.0",
    description="MCP server for sandboxed shell command execution",
)

require_auth_token("shell-mcp", "MCP_SHELL_AUTH_TOKEN", _cfg.auth_token)
attach_auth_middleware(cast(_FastAPIApp, app), _cfg.auth_token)


@app.exception_handler(ShellAuthorizationError)
async def _on_shell_auth_error(_req: Any, exc: ShellAuthorizationError) -> JSONResponse:
    """Handle authorization errors by returning a 403 response."""
    return JSONResponse({"detail": str(exc)}, status_code=403)


@app.exception_handler(ShellValidationError)
async def _on_shell_validation_error(
    _req: Any, exc: ShellValidationError
) -> JSONResponse:
    """Handle validation errors by returning a 422 response."""
    return JSONResponse({"detail": str(exc)}, status_code=422)


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint. Returns degraded when 'sh' is not found in PATH."""
    deps: dict[str, str] = {}
    if shutil.which("sh") is None:
        deps["shell"] = "sh not found in PATH"
    details: dict[str, object] = {
        "service": "shell-mcp",
        "sandbox_backend": _service.sandbox_backend,
    }
    details.update(dedup_health_details())
    result: JSONResponse = make_health_response(
        deps, details, security=_security_posture
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Tool dispatch and unified call endpoint
# ──────────────────────────────────────────────────────────────────────────────


async def _dispatch_shell_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Route shell tool calls through the service's dispatch table."""
    return await dispatch_tool(
        _service.get_dispatch_table(), name, args, context=context
    )


@app.get("/v1/tools")
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """List available shell tools with schema_version and server_key="shell"."""
    annotated = [
        {**t, "enabled": enabled, "disabled_reason": reason}
        for t in TOOL_LIST
        for enabled, reason in [_shell_tool_availability(_cfg, t["name"])]
    ]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        "shell",
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Dispatch an MCP tool call through the shell service with one audit record.

    The record is appended from the single `finally` through the client this process bound with
    its server key (Plan row 32), so the disabled-tool and the malformed-context paths are
    covered by the same emission. A refused append is reported through the shared counter,
    never swallowed here (INV-04).
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        idempotency_key=idempotency_key,
    )
    outcome = "ok"
    error_code = ""
    target = cast(str, req.args.get("command", ""))[:80]
    try:
        enabled, reason = _shell_tool_availability(_cfg, req.name)
        if not enabled:
            # Rejected before dispatch, so no command runs and no state is created.
            outcome = "rejected"
            error_code = "tool_disabled"
            return CallToolResponse(result=f"Tool disabled: {reason}", is_error=True)

        try:
            exec_ctx = extract_execution_context(request, req.name, req.args)
        except ExecutionContextError as exc:
            outcome = "rejected"
            error_code = "validation_error"
            return CallToolResponse(result=f"Validation error: {exc}", is_error=True)

        r = await _dispatch_shell_tool(req.name, req.args, context=exec_ctx)
        outcome, error_code = r.outcome, r.error_type or ""
        return _to_call_tool_response(r)
    finally:
        try:
            emission.emit(
                target=target, outcome=outcome, error_code=error_code, details={}
            )
        except AuditUnavailableError as exc:
            # Reported here rather than raised over whatever the handler is already returning.
            count_and_report(str(exc), req.name)


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class ShellMCPServer(MCPServer):
    """MCPServer subclass for shell-mcp."""

    server_name = "shell-mcp"
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = "shell"
    http_port = 8009
    own_config_file = "shell_mcp_server.toml"
    app_module = "mcp_servers.shell.shell_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Dispatch a tool by name with the given arguments via the shell service."""
        return await _dispatch_shell_tool(name, args, context=context)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated (AC-003).

    The gate reads only `validated`: the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so this module never
    invents its own Ready rule. The log line carries check ids and reason codes only.
    """
    if _security_posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in _security_posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error("shell-mcp: security posture FAILED (%s) — refusing to bind", failed)
    raise SystemExit(1)


if __name__ == "__main__":
    _enforce_posture_gate()
    server = ShellMCPServer()
    server.run_http()
