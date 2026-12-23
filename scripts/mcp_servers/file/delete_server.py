#!/usr/bin/env python3
"""scripts/mcp_servers/file/delete_server.py

MCP server for delete filesystem operations (port 8008).

Provides an HTTP API via FastAPI for deleting files and directories.
Security: Only paths under directories listed in allowed_dirs are accessible.
All operations are recorded as audit contract records emitted through the audit client.

Provided endpoints:
  GET  /health             Health check
  GET  /v1/tools           List available MCP tools
  POST /v1/call_tool       Dispatch an MCP tool call through the shared path
"""

from collections.abc import Mapping
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.logger import Logger, server_log_path
from shared.security.posture_contract import SecurityPosture
from shared.security.startup_flow import enforce_posture_gate, run_startup_validation

from mcp_servers.audit import AuditEmission
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.file.common import (
    FileAuthorizationError,
    _health,
    availability_flags,
    call_tool_details,
    emit_file_audit_event,
    requested_target,
    setup_exception_handlers,
)
from mcp_servers.file.delete_models import (
    FileDeleteConfig,
)
from mcp_servers.file.delete_service import (
    DeleteFileService,
    build_service,
    validate_file_delete_security,
)
from mcp_servers.file.delete_tools import TOOL_LIST
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool, ToolArgs
from mcp_servers.server import (
    MCPServer,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
    with_availability,
)

SERVER_NAME = "file-delete-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))

_cfg = FileDeleteConfig.load()
_service: DeleteFileService = build_service(_cfg)

FILE_DELETE_SERVER_KEY = "file_delete"
FILE_DELETE_OWN_CONFIG_FILE = "file_delete_mcp_server.toml"


def _delete_security_view(cfg: FileDeleteConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Only counts and presence flags are carried: `auth_token` is a Secret and every
    `allowed_dirs` value is a path.
    """
    return {
        "own_config_file": FILE_DELETE_OWN_CONFIG_FILE,
        "allowed_dirs_count": len(cfg.allowed_dirs),
    }


def _build_security_posture(cfg: FileDeleteConfig) -> SecurityPosture:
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
        config_view=_delete_security_view(cfg),
        auth_token=cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_file_delete_security(cfg),
    )


_security_posture: SecurityPosture = _build_security_posture(_cfg)

app = FastAPI(
    title="file-delete-mcp",
    version="1.0.0",
    description="MCP server for delete filesystem operations",
)

require_auth_token("file-delete-mcp", "MCP_FILE_DELETE_AUTH_TOKEN", _cfg.auth_token)
attach_auth_middleware(app, _cfg.auth_token)

setup_exception_handlers(app)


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


@app.get("/v1/tools")
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """List available MCP tools with schema_version and server key annotation."""
    enabled, disabled_reason = availability_flags(_cfg.allowed_dirs)
    annotated = [with_availability(t, enabled, disabled_reason) for t in TOOL_LIST]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        FILE_DELETE_SERVER_KEY,
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


def _emit_audit_event(
    *,
    session_id: str,
    request_id: str,
    action: str,
    target: str,
    outcome: str,
    error_code: str = "",
    idempotency_key: str = "",
    details: Mapping[str, object] | None = None,
    emission: AuditEmission | None = None,
) -> None:
    """Append one record for this server, delegating the emission rule to `common` (Plan row 37).

    The keyword signature is the contract the existing tests call, so this wrapper supplies only
    this server's roots and the guard the call already owns. A refused append is reported through
    the shared best-effort counter rather than swallowed, because a swallowed failure is a missing
    record (REQ-011, INV-04). The record itself cannot be written when the append is refused, so
    the `applied_audit_failed` outcome is reported by the writer that owns the write, not here.

    `server_key` is not a record field: it is the `service` value the client stamps, so this
    process's client is built with the file_delete server key (Plan row 24). The logical-call id is
    the contract's `idempotency_key_hash`, not a `detail` pair, and the path identity is `target_id`.
    """
    emit_file_audit_event(
        roots=_cfg.allowed_dirs,
        session_id=session_id,
        request_id=request_id,
        action=action,
        target=target,
        outcome=outcome,
        error_code=error_code,
        idempotency_key=idempotency_key,
        details=details,
        emission=emission,
    )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Handle a generic MCP call_tool request, appending one record per call (REQ-005).

    One guard is built at entry and the record is appended once in `finally`, so every branch,
    including a cancelled call, produces exactly one record (REQ-001). The pair the branches
    report is decided at the branch and read at the single emission site; the default is the
    failure branch, so a handler exception needs no branch of its own. A refused append is
    reported through the shared counter rather than swallowed (Plan row 37).
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        target_type="file",
        idempotency_key=idempotency_key,
    )
    outcome, error_code = "error", "unexpected_error"
    try:
        if not _cfg.allowed_dirs:
            # The boundary refuses a side-effecting call before the handler runs, so a disabled tool
            # is recorded as `rejected` with its own code (REQ-002).
            outcome, error_code = "rejected", "tool_disabled"
            return CallToolResponse(
                result="Tool disabled: allowed_dirs is empty", is_error=True
            )
        try:
            req.validate_args()
        except ValueError as exc:
            outcome, error_code = "rejected", "validation_error"
            return CallToolResponse(result=f"Validation error: {exc}", is_error=True)
        try:
            exec_ctx = extract_execution_context(request, req.name, req.args)
        except ExecutionContextError as exc:
            outcome, error_code = "rejected", "validation_error"
            return CallToolResponse(result=f"Validation error: {exc}", is_error=True)
        result = await _dispatch_delete_tool(req.name, req.args, context=exec_ctx)
        outcome, error_code = ("rejected", "") if result.is_error else ("ok", "")
        return _to_call_tool_response(result)
    except FileAuthorizationError:
        outcome, error_code = "rejected", "authorization_error"
        raise
    finally:
        # `req.args` is read here because `validate_args()` may have replaced it.
        target = requested_target(req.args, ("path",))[:80]
        _emit_audit_event(
            session_id=session_id,
            request_id=request_id,
            action=req.name,
            target=target,
            outcome=outcome,
            error_code=error_code,
            idempotency_key=idempotency_key,
            details=call_tool_details(target, _cfg.allowed_dirs),
            emission=emission,
        )


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class FileDeleteMCPServer(MCPServer):
    """MCPServer subclass for file-delete-mcp."""

    server_name = SERVER_NAME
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
    """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
    `shared.security.startup_flow.enforce_posture_gate`.

    This wrapper supplies only its posture, logger, and label "file-delete-mcp".
    """
    enforce_posture_gate(_security_posture, logger, "file-delete-mcp")


if __name__ == "__main__":
    server = FileDeleteMCPServer()
    server.run_http()
