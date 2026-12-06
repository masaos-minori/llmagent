#!/usr/bin/env python3
"""scripts/mcp_servers/file/delete_server.py

MCP server for delete filesystem operations (port 8008).

Provides an HTTP API via FastAPI for deleting files and directories.
Security: Only paths under directories listed in allowed_dirs are accessible.
All operations are audit-logged to /opt/llm/logs/delete_audit.log.

Provided endpoints:
  GET  /health             Health check
  GET  /v1/tools           List available MCP tools
  POST /v1/call_tool       Dispatch an MCP tool call through the shared path
"""

from collections.abc import Mapping
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.logger import Logger
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import SecurityCheckStatus
from shared.security.startup_flow import run_startup_validation

from mcp_servers.audit import (
    append_event,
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
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.file.common import (
    FileAuthorizationError,
    FileValidationError,
    _health,
    _on_auth_error,
    _on_not_found,
    _on_validation_error,
    availability_flags,
)
from mcp_servers.file.delete_models import (
    FileDeleteConfig,
)
from mcp_servers.file.delete_service import (
    AUDIT_LOG_PATH,
    DeleteFileService,
    build_service,
    validate_file_delete_security,
)
from mcp_servers.file.delete_tools import TOOL_LIST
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

logger = Logger(__name__, "/opt/llm/logs/file-delete-mcp.log")

_cfg = FileDeleteConfig.load()
_service: DeleteFileService = build_service(_cfg)

FILE_DELETE_SERVER_KEY = "file_delete"
FILE_DELETE_OWN_CONFIG_FILE = "file_delete_mcp_server.toml"


def _delete_security_view(
    cfg: FileDeleteConfig, audit_log_path: str
) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only counts and presence flags are carried: `auth_token` is a Secret, every
    `allowed_dirs` value is a path, and the audit log path is a deployment path.
    """
    return {
        "own_config_file": FILE_DELETE_OWN_CONFIG_FILE,
        "allowed_dirs_count": len(cfg.allowed_dirs),
        "audit_log_path_configured": bool(audit_log_path),
    }


def _build_security_posture(
    cfg: FileDeleteConfig, audit_log_path: str = AUDIT_LOG_PATH
) -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks, and this module does not
    re-read file_delete_mcp_server.toml. The config is a parameter because FileDeleteConfig
    is frozen, so a test rebuilds a posture with `dataclasses.replace()` instead of mutating
    the loaded singleton.
    """
    return run_startup_validation(
        FILE_DELETE_SERVER_KEY,
        own_config_file=FILE_DELETE_OWN_CONFIG_FILE,
        config_view=_delete_security_view(cfg, audit_log_path),
        auth_token=cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_file_delete_security(cfg, audit_log_path),
    )


_security_posture: SecurityPosture = _build_security_posture(_cfg)

app = FastAPI(
    title="file-delete-mcp",
    version="1.0.0",
    description="MCP server for delete filesystem operations",
)

require_auth_token("file-delete-mcp", "MCP_FILE_DELETE_AUTH_TOKEN", _cfg.auth_token)
attach_auth_middleware(cast(_FastAPIApp, app), _cfg.auth_token)

app.add_exception_handler(FileAuthorizationError, _on_auth_error)
app.add_exception_handler(FileNotFoundError, _on_not_found)
app.add_exception_handler(FileValidationError, _on_validation_error)


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint returning allowed directories status."""
    result: JSONResponse = await _health(_cfg.allowed_dirs, posture=_security_posture)
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Tool dispatch and unified call endpoint
# ──────────────────────────────────────────────────────────────────────────────


async def _dispatch_delete_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Dispatch a tool request to the delete-file service."""
    return await dispatch_tool(
        _service.get_dispatch_table(), name, args, context=context
    )


def _annotate_tool(
    tool: McpTool, enabled: bool, disabled_reason: str
) -> dict[str, Any]:
    """Return a copy of tool with server_key and availability fields attached."""
    return {
        **tool,
        "server_key": "file_delete",
        "enabled": enabled,
        "disabled_reason": disabled_reason,
    }


@app.get("/v1/tools")
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """List available MCP tools with schema_version and server key annotation."""
    enabled, disabled_reason = availability_flags(_cfg.allowed_dirs)
    annotated = [_annotate_tool(t, enabled, disabled_reason) for t in TOOL_LIST]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        "file_delete",
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


def _audit_log_safe(
    *,
    session_id: str,
    request_id: str,
    action: str,
    target: str,
    outcome: str,
    error_code: str = "",
    idempotency_key: str = "",
    details: Mapping[str, object] | None = None,
) -> None:
    """Append one record through the client this process bound with its server key (Plan row 37).

    The wrapper no longer swallows: the retired version counted a failure in a private counter and
    logged one line, so a missing record could still be read as a success. A refused append is the
    typed `AuditUnavailableError` and is reported through the shared best-effort counter (REQ-011,
    INV-04). The record itself cannot be written when the append is refused, so the
    `applied_audit_failed` outcome is reported by the writer that owns the write, not here.

    `server_key` is not a record field: it is the `service` value the client stamps, so this
    process's client is built with the file_delete server key (Plan row 24). The logical-call id is
    the contract's `idempotency_key_hash`, not a `detail` pair, and the path identity is `target_id`.
    """
    event = build_event(
        session_id=session_id,
        request_id=request_id,
        idempotency_key=idempotency_key,
        tool_name=action,
        target_type="file",
        target_id=path_identifier(target, _cfg.allowed_dirs) if target else "",
        outcome=outcome,
        error_code=error_code,
        details=details,
    )
    try:
        append_event(audit_client(), event)
    except AuditUnavailableError as exc:
        # Reported rather than hidden: the record is missing, and the count says so.
        count_and_report(str(exc), action)


def _requested_target(req: CallToolRequest) -> str:
    """The caller's requested path, before the service resolves it."""
    return cast(str, req.args.get("path") or "")


def _emit_call_tool_audit(
    req: CallToolRequest, request: Request, outcome: str, error_code: str = ""
) -> None:
    """Emit one shared mcp_tool_exec record for a call_tool invocation.

    Canonical path resolution happens in the service layer, so `target_id` and
    `requested_target` both reflect the caller's requested resource here. The record carries all
    three call identifiers — session, request, and the logical-call id — per the shared
    audit-record contract.
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    target = _requested_target(req)[:80]
    _audit_log_safe(
        session_id=session_id,
        request_id=request_id,
        idempotency_key=idempotency_key,
        action=req.name,
        target=target,
        outcome=outcome,
        error_code=error_code,
        details={
            "pre_condition": "",
            "post_condition": "",
            "requested_target": path_identifier(target, _cfg.allowed_dirs),
        },
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Handle a generic MCP call_tool request, appending one record per call (REQ-005).

    A refused append is reported through the shared counter rather than swallowed (Plan row 37).
    """
    if not _cfg.allowed_dirs:
        # The boundary refuses a side-effecting call before the handler runs, so a disabled tool
        # is recorded as `rejected` with its own code (REQ-002).
        _emit_call_tool_audit(
            req, request, outcome="rejected", error_code="tool_disabled"
        )
        return CallToolResponse(
            result="Tool disabled: allowed_dirs is empty", is_error=True
        )
    try:
        req.validate_args()
    except ValueError as e:
        _emit_call_tool_audit(
            req, request, outcome="rejected", error_code="validation_error"
        )
        return CallToolResponse(result=f"Validation error: {e}", is_error=True)
    try:
        exec_ctx = extract_execution_context(request, req.name, req.args)
    except ExecutionContextError as exc:
        _emit_call_tool_audit(
            req, request, outcome="rejected", error_code="validation_error"
        )
        return CallToolResponse(result=f"Validation error: {exc}", is_error=True)
    result: DispatchResult | None = None
    try:
        result = await _dispatch_delete_tool(req.name, req.args, context=exec_ctx)
    except FileAuthorizationError:
        _emit_call_tool_audit(
            req, request, outcome="rejected", error_code="authorization_error"
        )
        raise
    except Exception:  # noqa: BLE001 — audit every failure mode, then re-raise
        _emit_call_tool_audit(
            req, request, outcome="error", error_code="unexpected_error"
        )
        raise
    outcome = "rejected" if result.is_error else "ok"
    _emit_call_tool_audit(req, request, outcome=outcome)
    assert result is not None
    return _to_call_tool_response(result)


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class FileDeleteMCPServer(MCPServer):
    """MCPServer subclass for file-delete-mcp."""

    server_name = "file-delete-mcp"
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = FILE_DELETE_SERVER_KEY
    http_port = 8008
    own_config_file = "file_delete_mcp_server.toml"
    app_module = "mcp_servers.file.delete_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Dispatch a tool invocation via the delete-file service."""
        return await _dispatch_delete_tool(name, args, context=context)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated (AC-003).

    The gate reads only `validated`: the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so this module never
    invents its own Ready rule. The log line carries check ids and reason codes only;
    allowed directory paths and the audit log path are excluded.
    """
    if _security_posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in _security_posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error(
        "file-delete-mcp: security posture FAILED (%s) — refusing to bind", failed
    )
    raise SystemExit(1)


if __name__ == "__main__":
    _enforce_posture_gate()
    server = FileDeleteMCPServer()
    server.run_http()
