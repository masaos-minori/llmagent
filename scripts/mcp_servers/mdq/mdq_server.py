#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/mdq_server.py

Markdown Context Compression Engine MCP server (port 8013).

Exposes 7 tools for indexing, searching, and inspecting Markdown documents.

Provided endpoints:
  GET  /v1/tools      MCP tool list
  POST /v1/call_tool  MCP standard tool dispatch
  GET  /health        Health check
"""

from __future__ import annotations

import contextvars
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from shared.formatters import fmt_kvlog
from shared.logger import Logger, server_log_path
from shared.security.posture_contract import SecurityPosture
from shared.security.startup_flow import enforce_posture_gate

from mcp_servers.audit import AuditEmission, count_and_report, hash_query_value
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details
from mcp_servers.mdq.audit_target import extract_audit_target
from mcp_servers.mdq.health_check import _collect_dependencies, check_health
from mcp_servers.mdq.mdq_capacity import MdqCapacitySampler
from mcp_servers.mdq.mdq_error_codes import TOOL_DISABLED, code_for_exception
from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    GrepDocsRequest,
    IndexPathsRequest,
    MdqAuthorizationError,
    MdqConsistencyError,
    MdqDatabaseError,
    MdqIndexNotReadyError,
    MdqNotFoundError,
    MdqServiceError,
    MdqValidationError,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.mdq.mdq_security_validation import build_mdq_posture
from mcp_servers.mdq.mdq_service import MdqService
from mcp_servers.mdq.mdq_tools import TOOL_LIST
from mcp_servers.mdq.startup_config import StartupConfig, load_startup_config
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool, ToolArgs
from mcp_servers.server import (
    MCPServer,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)

SERVER_NAME = "mdq-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))

app = FastAPI(
    title="mdq-mcp",
    version="1.0.0",
    description="Markdown Context Compression Engine MCP server (Markdown-only, structure-aware retrieval)",
)


_cfg: StartupConfig = load_startup_config()
_service: MdqService = MdqService(_cfg)

# The capacity sampler is constructed once from the same startup result the rest of the
# server reads and carries the tracker the guarded writes and the /health body consult
# (REQ-011). Construction performs no measurement; sampling runs in `refresh()` only.
_capacity: MdqCapacitySampler = MdqCapacitySampler(_cfg)

# Build the MDQ security posture once at import from the shared startup result (REQ-007).
# `_collect_dependencies()` supplies the probe facts the posture judges, so the gate and the
# /health body read the same probe result and cannot disagree. The gate fails closed at startup
# when the posture is not validated.
(
    _deps,
    _details,
    _startup,
    _db_file_present,
    _schema_error,
    _schema_checked,
    _index_stats,
) = _collect_dependencies(_cfg)
_security_posture: SecurityPosture = build_mdq_posture(
    _cfg, _db_file_present, _schema_error, _schema_checked, _index_stats
)


def _mdq_tool_availability(tool_name: str) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for one mdq tool by name (REQ-001).

    Every MDQ tool serves content under the authorized roots, so no authorized root means
    no tool runs; `grep_docs` is additionally disabled when grep is configured off. The
    rule is evaluated per tool name so one tool can be disabled while another runs.
    """
    if not _service.allowed_dirs:
        return False, "allowed_dirs is empty"
    if tool_name == "grep_docs" and not _service.enable_grep:
        return False, "enable_grep is false"
    return True, ""


def _mdq_error_handler(exc: Exception, status_code: int) -> JSONResponse:
    """Render the transport response for a domain exception (REQ-005).

    The handler does not audit: the call's single record is written by `call_tool()`'s
    emission boundary. Only the code is logged, so exception text, SQLite detail, and paths
    reach neither a persistent log nor the client (AC-4, AC-5).
    """
    code = code_for_exception(exc)
    logger.info(fmt_kvlog("mdq_error", code=code, status=str(status_code)))
    return JSONResponse({"detail": code}, status_code=status_code)


@app.exception_handler(MdqValidationError)
async def _on_mdq_validation_error(
    request: Request, exc: MdqValidationError
) -> JSONResponse:
    """Handle validation errors with HTTP 400 response."""
    return _mdq_error_handler(exc, 400)


@app.exception_handler(MdqAuthorizationError)
async def _on_mdq_authorization_error(
    request: Request, exc: MdqAuthorizationError
) -> JSONResponse:
    """Handle authorization errors with HTTP 403 response."""
    return _mdq_error_handler(exc, 403)


@app.exception_handler(MdqNotFoundError)
async def _on_mdq_not_found_error(
    request: Request, exc: MdqNotFoundError
) -> JSONResponse:
    """Handle not found errors with HTTP 404 response."""
    return _mdq_error_handler(exc, 404)


@app.exception_handler(MdqIndexNotReadyError)
async def _on_mdq_index_not_ready_error(
    request: Request, exc: MdqIndexNotReadyError
) -> JSONResponse:
    """Handle index-not-ready errors with HTTP 503 response."""
    return _mdq_error_handler(exc, 503)


@app.exception_handler(MdqDatabaseError)
async def _on_mdq_database_error(
    request: Request, exc: MdqDatabaseError
) -> JSONResponse:
    """Handle database errors with HTTP 503 response."""
    return _mdq_error_handler(exc, 503)


@app.exception_handler(MdqConsistencyError)
async def _on_mdq_consistency_error(
    request: Request, exc: MdqConsistencyError
) -> JSONResponse:
    """Handle consistency errors with HTTP 500 response."""
    return _mdq_error_handler(exc, 500)


@app.exception_handler(MdqServiceError)
async def _on_mdq_service_error(request: Request, exc: MdqServiceError) -> JSONResponse:
    """Handle generic service errors with HTTP 500 response."""
    return _mdq_error_handler(exc, 500)


# ──────────────────────────────────────────────────────────────────────────────
# Dispatch handlers
# ──────────────────────────────────────────────────────────────────────────────


_mdq_metadata_var: contextvars.ContextVar[dict[str, Any] | None] = (
    contextvars.ContextVar("mdq_metadata", default=None)
)
# Lifecycle: set() at the start of each request, get() after dispatch, reset() in
# finally. The default=None avoids a shared mutable default; callers use ``or {}``
# when reading to ensure a dict is always returned even when no value has been set.


@dataclass(frozen=True)
class MdqDispatchResult:
    """Wraps the shared DispatchResult with mdq-local per-call metadata."""

    output: str
    is_error: bool
    metadata: dict[str, Any]
    execution_mode: str = ""
    side_effect_applied: bool = False
    dedup_state: str = ""
    error_type: str = ""
    refused: bool = False

    @property
    def outcome(self) -> str:
        """Return 'rejected' for a refusal before the handler, 'error' for a failure, else 'ok'."""
        if self.refused:
            return "rejected"
        return "error" if self.is_error else "ok"


def _validate_request[ModelT: BaseModel](
    model_cls: type[ModelT], args: ToolArgs
) -> ModelT:
    """Validate the whole argument mapping through the request model (REQ-001, AC-1).

    The dict is passed unchanged: no copying, no key injection, no per-key fallback, so
    `extra="forbid"` sees exactly what the caller sent and the handler enforces the same
    contract `build_input_schema()` publishes. Defaults come from the model, not from a
    dispatch-side `args.get`.

    `pydantic.ValidationError` is converted here and nowhere else in the MDQ dispatch,
    because `code_for_exception()` resolves an exception outside the MDQ classes to
    `unexpected_error` and the reported error kind would change. The message names the
    model and the offending field paths, never the values: the client response carries the
    code only, and argument text must not reach the audit record.
    """
    try:
        return model_cls.model_validate(args)
    except ValidationError as exc:
        fields = ", ".join(
            ".".join(str(part) for part in err["loc"]) or "<root>"
            for err in exc.errors()
        )
        raise MdqValidationError(
            f"{model_cls.__name__}: {exc.error_count()} invalid field(s): {fields}"
        ) from exc


async def _handle_search_docs(args: ToolArgs) -> str:
    """Dispatch search_docs tool call to the mdq service."""
    req = _validate_request(SearchDocsRequest, args)
    text, metadata = await _service.search_docs(req)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_get_chunk(args: ToolArgs) -> str:
    """Dispatch get_chunk tool call to the mdq service.

    The service returns the display text plus the read's metadata (REQ-004): the text is
    what the wire response carries, and the metadata is published through the ContextVar so
    the audit detail reads the truncation state from it instead of from the text.
    """
    req = _validate_request(GetChunkRequest, args)
    text, metadata = await _service.get_chunk(req)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_outline(args: ToolArgs) -> str:
    """Dispatch outline tool call to the mdq service."""
    req = _validate_request(OutlineRequest, args)
    text, metadata = await _service.outline(req)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_index_paths(args: ToolArgs) -> str:
    """Dispatch index_paths tool call to the mdq service.

    `dry_run` is passed through, not decided here: the mode is resolved by the shared
    execution-mode contract, and the service chooses between the decision-only path and the write.
    The capacity sample is refreshed before the call so the guard consults a level no older
    than the freshness window (REQ-011).
    """
    req = _validate_request(IndexPathsRequest, args)
    _capacity.refresh()
    text, metadata = await _service.index_paths(req, capacity=_capacity.tracker)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_refresh_index(args: ToolArgs) -> str:
    """Dispatch refresh_index tool call to the mdq service.

    The capacity sample is refreshed before the call, same as the index handler (REQ-011).
    """
    req = _validate_request(RefreshIndexRequest, args)
    _capacity.refresh()
    text, metadata = await _service.refresh_index(req, capacity=_capacity.tracker)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_stats(args: ToolArgs) -> str:
    """Dispatch stats tool call to the mdq service."""
    req = _validate_request(StatsRequest, args)
    text, metadata = await _service.stats(req)
    _mdq_metadata_var.set(dict(metadata))
    return text


async def _handle_grep_docs(args: ToolArgs) -> str:
    """Dispatch grep_docs tool call to the mdq service."""
    req = _validate_request(GrepDocsRequest, args)
    text, metadata = await _service.grep_docs(req)
    _mdq_metadata_var.set(dict(metadata))
    return text


_DISPATCH_TABLE = {
    "search_docs": _handle_search_docs,
    "get_chunk": _handle_get_chunk,
    "outline": _handle_outline,
    "index_paths": _handle_index_paths,
    "refresh_index": _handle_refresh_index,
    "stats": _handle_stats,
    "grep_docs": _handle_grep_docs,
}


async def _dispatch_mdq_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> MdqDispatchResult:
    """Route a tool call through the shared dispatch mechanism, capturing mdq-local metadata.

    Availability is re-evaluated here at call time (REQ-001), so the HTTP endpoint and this
    programmatic entry share one decision and a disabled tool is refused before any handler
    runs. A refusal carries no metadata and no execution mode, since nothing ran.

    The ContextVar lifecycle: set() at the start of each request, get() after
    dispatch, reset() in finally. A guard around set() prevents corruption if
    set() raises before the try block.
    """
    enabled, reason = _mdq_tool_availability(name)
    if not enabled:
        return MdqDispatchResult(
            output=f"Tool disabled: {reason}",
            is_error=True,
            metadata={},
            execution_mode="no_op",
            error_type=TOOL_DISABLED,
            refused=True,
        )
    try:
        token = _mdq_metadata_var.set({})
    except Exception:  # noqa: BLE001 — set() failure must not corrupt state
        raise RuntimeError("Failed to set mdq metadata ContextVar")
    try:
        result = await dispatch_tool(_DISPATCH_TABLE, name, args, context=context)
        metadata = _mdq_metadata_var.get() or {}
    finally:
        _mdq_metadata_var.reset(token)
    return MdqDispatchResult(
        output=result.output,
        is_error=result.is_error,
        metadata=metadata,
        execution_mode=result.execution_mode,
        side_effect_applied=result.side_effect_applied,
        dedup_state=result.dedup_state,
        error_type=result.error_type or "",
    )


def _root_identity(roots: Sequence[str]) -> str:
    """The authorized root as a hash, so the persisted record names the root without its path."""
    return hash_query_value(roots[0]) if roots else ""


def _build_call_tool_audit_details(
    name: str,
    r: MdqDispatchResult,
    ms: float,
    args: dict[str, Any],
    roots: Sequence[str] = (),
) -> dict[str, str]:
    """Build the per-tool `details_json` payload for a completed (non-raising) dispatch result.

    The retired `detail` key=value string is now the allow-listed `details_json` mapping (Plan
    row 22), so the same keys carry the same values; the value normalization is the contract's
    (`detail_value`), not a local formatting rule.

    Sourced from structured metadata returned by MdqService's methods, never inferred from
    output text and never from another tool's metadata. For the indexing tools the request's
    own path count is persisted together with the hashed root identity, because the metadata
    carries counts only and the root path itself must not reach the record (REQ-006).
    """
    details: dict[str, str] = {"duration_ms": f"{ms:.0f}"}
    if r.is_error:
        # A refusal names itself through `error_code`, so `details_json` does not repeat it; a
        # dispatch-level error result carries the category here instead.
        if not r.refused:
            details["error_kind"] = "tool_error"
    elif name == "search_docs":
        md = r.metadata
        details["result_count"] = str(md.get("result_count", 0))
        details["shown_count"] = str(md.get("shown_count", 0))
        if md.get("truncated"):
            details["truncated"] = "true"
    elif name == "get_chunk":
        md = r.metadata
        if md.get("truncated"):
            details["truncated"] = "true"
    elif name == "grep_docs":
        md = r.metadata
        details["match_count"] = str(md.get("match_count", 0))
        if md.get("truncated"):
            details["truncated"] = "true"
    elif name in ("index_paths", "refresh_index"):
        md = r.metadata
        details["paths_count"] = str(len(args.get("paths", [])))
        details["root_identity"] = _root_identity(roots)
        details["indexed_count"] = str(md.get("indexed_count", 0))
        details["skipped_count"] = str(md.get("skipped_count", 0))
        if name == "refresh_index":
            details["deleted_count"] = str(md.get("deleted_count", 0))
        details["failed_count"] = str(md.get("failed_count", 0))
    return details


# ──────────────────────────────────────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/v1/tools")
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """Return the MCP tool list with schema_version and server_key appended."""
    annotated: list[dict[str, Any]] = []
    for tool in TOOL_LIST:
        enabled, reason = _mdq_tool_availability(tool["name"])
        annotated.append({**tool, "enabled": enabled, "disabled_reason": reason})
    return build_tools_response(
        cast("list[McpTool]", annotated),
        "mdq",
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


def _elapsed_ms(t0: float) -> float:
    """Elapsed milliseconds since the start of the call."""
    return (time.perf_counter() - t0) * 1000


# The classes answered at HTTP 200 with `is_error=true` (MCP spec). The remaining MDQ classes
# keep their handler's transport status, so the boundary records them and re-raises.
_TOOL_LEVEL_ERRORS: tuple[type[MdqServiceError], ...] = (
    MdqValidationError,
    MdqAuthorizationError,
    MdqNotFoundError,
    MdqIndexNotReadyError,
)


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Handle MCP call_tool requests through one audit boundary (REQ-005).

    One record per authenticated call is written from the single `finally`, so the refusal
    path and the malformed-execution-context path are covered too. A refused call is
    `rejected`, a failure during the tool's work is `error`. Responses carry the stable code,
    never exception text, SQLite detail, or a path (AC-4, AC-5).
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        idempotency_key=idempotency_key,
    )
    target = extract_audit_target(req.name, req.args, _service.allowed_dirs)
    t0 = time.perf_counter()
    outcome = "ok"
    error_code = ""
    details: dict[str, str] = {}
    try:
        try:
            exec_ctx = extract_execution_context(request, req.name, req.args)
        except ExecutionContextError:
            # Refused before dispatch, so no durable state is created.
            outcome = "rejected"
            error_code = "validation_error"
            details = {"duration_ms": f"{_elapsed_ms(t0):.0f}"}
            return CallToolResponse(result=error_code, is_error=True)

        r = await _dispatch_mdq_tool(req.name, req.args, context=exec_ctx)
        outcome = r.outcome
        error_code = r.error_type
        ms = _elapsed_ms(t0)
        details = _build_call_tool_audit_details(
            req.name, r, ms, req.args, _service.allowed_dirs
        )
        logger.info(fmt_kvlog("call_tool", tool=req.name, ms=f"{ms:.0f}"))
        return _to_call_tool_response(
            DispatchResult(
                output=r.output,
                is_error=r.is_error,
                dedup_state=r.dedup_state,
                execution_mode=r.execution_mode,
                side_effect_applied=r.side_effect_applied,
            )
        )
    except MdqServiceError as exc:
        outcome = "error"
        error_code = code_for_exception(exc)
        details = {"duration_ms": f"{_elapsed_ms(t0):.0f}"}
        if isinstance(exc, _TOOL_LEVEL_ERRORS):
            return CallToolResponse(result=error_code, is_error=True)
        raise
    finally:
        try:
            emission.emit(
                target=target, outcome=outcome, error_code=error_code, details=details
            )
        except AuditUnavailableError as exc:
            # The refusal is reported here rather than raised over whatever the handler is
            # already returning or propagating (approved exception path). A side-effecting mdq
            # call is refused earlier at the call boundary, so this path is the read-only call
            # and the propagation of the boundary refusal.
            count_and_report(str(exc), req.name)


@app.get("/health")
async def health() -> JSONResponse:
    """Return health check status."""
    # The response is composed in `check_health()`, which reads the same startup result the rest
    # of the server does; the handler only adds the read-only dedup block to the details.
    # The capacity sample is refreshed first so the body carries a level no older than the
    # freshness window (REQ-011).
    _capacity.refresh()
    return check_health(
        _cfg, extra_details=dedup_health_details(), capacity=_capacity.tracker
    )


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class MdqMCPServer(MCPServer):
    """MCPServer subclass for mdq-mcp.

    Conforms to MCPServer base class contract:
    - server_key: "mdq" (used for routing)
    - http_host: explicit "127.0.0.1" (matches other HTTP servers)
    - auth_token: non-empty Bearer token read from mdq_mcp_server.toml (the module refuses to load without it);
      allowed_dirs is a separate path authorization applied after authentication
    """

    server_name = SERVER_NAME
    server_version = "1.0.0"
    http_host = "127.0.0.1"
    http_port = 8013
    own_config_file = "mdq_mcp_server.toml"
    app_module = "mcp_servers.mdq.mdq_server:app"
    mcp_tools = TOOL_LIST
    server_key = "mdq"

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Route an MDQ tool call to the appropriate handler."""
        r = await _dispatch_mdq_tool(name, args, context=context)
        return DispatchResult(
            output=r.output,
            is_error=r.is_error,
            dedup_state=r.dedup_state,
            execution_mode=r.execution_mode,
            side_effect_applied=r.side_effect_applied,
        )


# Attach the common Bearer authentication middleware. allowed_dirs path authorization
# is applied afterwards, inside the service, and does not replace authentication.
require_auth_token("mdq-mcp", "MCP_MDQ_AUTH_TOKEN", _cfg.auth_token)
attach_auth_middleware(app, _cfg.auth_token)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the MDQ posture is not validated (fail-closed).

    Reads only `_security_posture.validated`; the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so this module never
    invents its own Ready rule. Logs failed check ids and reason codes only (no auth
    tokens or allow-list entries) and raises SystemExit(1) when not validated. Runs in
    __main__ only, so importing this module in tests never triggers SystemExit.
    """
    enforce_posture_gate(_security_posture, logger, "mdq-mcp")


if __name__ == "__main__":
    _enforce_posture_gate()
    server = MdqMCPServer()
    server.run_http()
