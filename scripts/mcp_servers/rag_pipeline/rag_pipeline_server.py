#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py

RAG Pipeline MCP server (port 8010).

Wraps the six-step RagPipeline (MQE→Search→RRF→Rerank→Dedup→Augment) as an
HTTP MCP server.

Provided endpoints:
  GET  /health              Health check endpoint
  GET  /v1/tools            List RAG tools with server_key="rag_pipeline"
  POST /v1/call_tool        MCP standard tool dispatch
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.logger import Logger, server_log_path
from shared.security.posture_contract import SecurityPosture
from shared.security.startup_flow import (
    enforce_posture_gate,
    posture_gate_has_run,
    run_startup_validation,
)

from mcp_servers.audit import AuditEmission, count_and_report, hash_query_value
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool, ToolArgs
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    RAG_PIPELINE_OWN_CONFIG_FILE,
    RagPipelineConfig,
    RagPipelineServiceError,
)
from mcp_servers.rag_pipeline.rag_pipeline_security import (
    validate_rag_pipeline_security,
)
from mcp_servers.rag_pipeline.rag_pipeline_service import (
    RagPipelineMCPService,
    _service,
)
from mcp_servers.rag_pipeline.rag_pipeline_tools import TOOL_LIST
from mcp_servers.server import (
    MCPServer,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)

SERVER_NAME = "rag-pipeline-mcp"
# Exception to the <server_name>.log rule: this server has always logged to
# rag-mcp.log; the stem stays for operational continuity (docs mcp_04_03, mcp_06_05).
SERVER_LOG_STEM = "rag-mcp"
logger = Logger(__name__, server_log_path(SERVER_LOG_STEM))

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object (module-level singleton)
# ──────────────────────────────────────────────────────────────────────────────
_cfg: RagPipelineConfig = RagPipelineConfig.load()

RAG_PIPELINE_SERVER_KEY = "rag_pipeline"


def _build_security_posture() -> SecurityPosture:
    """Run the shared ordering against the already loaded config and return the posture.

    The flow never raises, so a policy violation still produces a posture the Agent can
    read. Only the server-security stage is supplied: `RagPipelineConfig.load()` already
    ran `RagConfigValidator` as the schema stage, and the flow's built-in common stage
    covers own-config, auth-token, and published-tool checks.
    """
    return run_startup_validation(
        RAG_PIPELINE_SERVER_KEY,
        own_config_file=RAG_PIPELINE_OWN_CONFIG_FILE,
        config_view=_cfg.non_secret_view(),
        auth_token=_cfg.auth_token,
        declared_tools=tuple(tool["name"] for tool in TOOL_LIST),
        server_checks=lambda: validate_rag_pipeline_security(_cfg),
    )


_security_posture: SecurityPosture = _build_security_posture()


def _rag_pipeline_tool_availability(
    cfg: RagPipelineConfig, tool_name: str
) -> tuple[bool, str]:
    """Return (enabled, disabled_reason) for a single rag-pipeline tool by name."""
    if tool_name in ("rag_run_pipeline", "rag_debug_pipeline") and not cfg.embed_url:
        return False, "embed_url is not configured"
    return True, ""


# ──────────────────────────────────────────────────────────────────────────────
# FastAPI lifespan: start / stop the shared service instance
# ──────────────────────────────────────────────────────────────────────────────


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Enforce the posture gate, then start and stop the shared RAG pipeline service.

    The gate runs here so that every launch path (direct, ASGI import, test client,
    launcher) refuses to serve a failed posture; no route answers before it passes.
    The gate consults the process execution record, so a launch path that already
    gated this module (uvicorn's `run_http`) does not gate a second time.
    """
    module_name = "mcp_servers.rag_pipeline.rag_pipeline_server"
    if not posture_gate_has_run(module_name):
        try:
            _enforce_posture_gate()
        except SystemExit as exc:
            # A SystemExit inside a lifespan is reported inconsistently by ASGI runners and
            # test clients (a cancelled portal call), so the failure is raised as an ordinary
            # startup error; the served path keeps SystemExit(1) in `run_http`'s gate.
            raise RuntimeError(
                "rag-pipeline-mcp: security posture failed; refusing to start"
            ) from exc
    svc: RagPipelineMCPService = _service
    await svc.start(_cfg)
    try:
        yield
    finally:
        await svc.stop()


app = FastAPI(
    title="rag-pipeline-mcp",
    version="1.0.0",
    description="RAG Pipeline MCP server — multi-format semantic retrieval, production-ready",
    lifespan=_lifespan,
)

attach_auth_middleware(
    app,
    require_auth_token(
        "rag-pipeline-mcp", "MCP_RAG_PIPELINE_AUTH_TOKEN", _cfg.auth_token
    ),
)


@app.exception_handler(RagPipelineServiceError)
async def _handle_rag_service_error(
    _req: Any, exc: RagPipelineServiceError
) -> JSONResponse:
    """Handle RAG pipeline service errors with a 503 Service Unavailable response."""
    return JSONResponse(
        status_code=503,
        content={"error": str(exc)},
    )


# ──────────────────────────────────────────────────────────────────────────────
# Direct HTTP endpoints
# ──────────────────────────────────────────────────────────────────────────────


async def _check_health_deps() -> dict[str, str]:
    """Return dependency problems, if any, for the health check.

    Only the active process configuration `_cfg` is read, so editing the TOML after startup
    cannot change what is probed. Every value is a fixed state string: no path, extension
    path or host appears in the result.
    """
    deps: dict[str, str] = {}
    try:
        if not _cfg.embed_url:
            deps["embed_url"] = "not configured"
        elif not await _embed_reachable(_cfg.embed_url):
            deps["embed_url"] = "unreachable"
        db_state = await _probe_rag_db_state()
        if db_state != "ok":
            deps["rag_db" if db_state != "load_failed" else "sqlite_vec"] = db_state
        if _cfg.use_mqe or _cfg.use_rerank or _cfg.use_refiner:
            if not _cfg.llm_url:
                deps["llm_url"] = "not configured"
            elif not await _llm_reachable(_cfg.llm_url):
                deps["llm_url"] = "unreachable"
    except Exception:  # noqa: BLE001 — health check must not fail on a probe fault
        deps["config"] = "check failed"
    return deps


async def _probe_rag_db_state() -> str:
    """Return the RAG database and extension probe state; a probe fault means unreadable."""
    from mcp_servers.rag_pipeline.rag_pipeline_health_probe import probe_rag_db

    try:
        return await probe_rag_db(_cfg.rag_db_path, _cfg.sqlite_vec_so)
    except Exception:  # noqa: BLE001 — a probe fault must not be reported as a config failure
        return "unreadable"


async def _llm_reachable(llm_url: str) -> bool:
    """Return whether the LLM service answers; a probe failure means False."""
    from mcp_servers.rag_pipeline.rag_pipeline_health_probe import probe_llm_reachable

    try:
        return await probe_llm_reachable(llm_url) == "reachable"
    except Exception:  # noqa: BLE001 — a probe fault must not be reported as a config failure
        return False


async def _embed_reachable(embed_url: str) -> bool:
    """Return whether the embedding service answers; a probe failure means False."""
    from mcp_servers.rag_pipeline.rag_pipeline_health_probe import (
        probe_embed_reachable,
    )

    try:
        return await probe_embed_reachable(embed_url) == "reachable"
    except Exception:  # noqa: BLE001 — a probe fault must not be reported as a config failure
        return False


@app.get("/health")
async def health() -> JSONResponse:
    """Health check endpoint. Returns degraded when embed_url is unusable."""
    deps = await _check_health_deps()
    details: dict[str, object] = {"service": "rag-pipeline-mcp"}
    details.update(dedup_health_details())
    result: JSONResponse = make_health_response(
        deps, details, security=_security_posture
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# MCP standard endpoints
# ──────────────────────────────────────────────────────────────────────────────


@app.get("/v1/tools")
async def list_tools(include_disabled: bool = False) -> dict[str, Any]:
    """List available RAG tools with server_key="rag_pipeline"."""
    annotated = [
        {**t, "enabled": enabled, "disabled_reason": reason}
        for t in TOOL_LIST
        for enabled, reason in [_rag_pipeline_tool_availability(_cfg, t["name"])]
    ]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        RAG_PIPELINE_SERVER_KEY,
        include_disabled=include_disabled,
    )


async def _dispatch_rag_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Route RAG pipeline tool calls through the service's dispatch table."""
    try:
        return await dispatch_tool(
            _service.get_dispatch_table(), name, args, context=context
        )
    except RagPipelineServiceError as e:
        # Tool-level error result instead of a transport-level 500 (REQ-005).
        # The message stays generic: the cause can carry a URL or a path.
        logger.error("rag tool '%s' failed: %s", name, e)
        return DispatchResult(
            output="Error: RAG pipeline failed",
            is_error=True,
            error_type="dispatch_error",
        )


@app.post("/v1/call_tool", response_model=CallToolResponse)
async def call_tool(req: CallToolRequest, request: Request) -> CallToolResponse:
    """Dispatch an MCP tool call through the RAG pipeline service.

    The record is appended through the client this process bound with the rag_pipeline server key
    (Plan rows 24, 39). A refused append is the typed `AuditUnavailableError` and is reported
    through the shared best-effort counter rather than swallowed (REQ-002, INV-04): the unavailable
    state at this boundary is what the caller can read. `server_key` is not a record field, it is
    the `service` value the client stamps. A URL-shaped `target_id` enters as sha256 hex, because
    the contract refuses a URL in any string value (REQ-009). The record is appended from the
    single `finally`, so the disabled-tool and the malformed-context paths are covered by the same
    emission (Plan row 39).
    """
    session_id, request_id, idempotency_key = extract_request_context(request)
    emission = AuditEmission(
        audit_client(),
        session_id=session_id,
        request_id=request_id,
        action=req.name,
        target_type="document",
        idempotency_key=idempotency_key,
    )
    outcome = "ok"
    error_code = ""
    target = (
        str(req.args.get("url", ""))[:80] if req.name == "rag_delete_document" else ""
    )
    try:
        enabled, reason = _rag_pipeline_tool_availability(_cfg, req.name)
        if not enabled:
            # Rejected before dispatch, so nothing is retrieved and no state is created.
            outcome = "rejected"
            error_code = "tool_disabled"
            return CallToolResponse(result=f"Tool disabled: {reason}", is_error=True)

        try:
            exec_ctx = extract_execution_context(request, req.name, req.args)
        except ExecutionContextError as exc:
            outcome = "rejected"
            error_code = "validation_error"
            return CallToolResponse(result=f"Validation error: {exc}", is_error=True)

        r = await _dispatch_rag_tool(req.name, req.args, context=exec_ctx)
        outcome, error_code = r.outcome, r.error_type or ""
        return _to_call_tool_response(r)
    finally:
        try:
            emission.emit(
                target=hash_query_value(target) if target else "",
                outcome=outcome,
                error_code=error_code,
                details={},
            )
        except AuditUnavailableError as exc:
            # Reported here rather than raised over whatever the handler is already returning.
            count_and_report(str(exc), req.name)


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────


class RagPipelineMCPServer(MCPServer):
    """MCPServer subclass for rag-pipeline-mcp."""

    server_name = SERVER_NAME
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = RAG_PIPELINE_SERVER_KEY
    http_port = 8010
    own_config_file = RAG_PIPELINE_OWN_CONFIG_FILE
    app_module = "mcp_servers.rag_pipeline.rag_pipeline_server:app"
    mcp_tools = TOOL_LIST

    async def dispatch(
        self,
        name: str,
        args: dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> DispatchResult:
        """Dispatch a tool by name with the given arguments via the RAG pipeline."""
        return await _dispatch_rag_tool(name, args, context=context)


def _enforce_posture_gate() -> None:
    """Refuse HTTP bind when the posture is not validated; the one copy of the gate rule is in
    `shared.security.startup_flow.enforce_posture_gate`.

    This wrapper supplies only its posture, logger, and label "rag-pipeline-mcp".
    """
    enforce_posture_gate(_security_posture, logger, "rag-pipeline-mcp")


def _route_package_logs() -> None:
    """Send the INFO+ records of the rag query modules to this server's log file.

    Those modules use plain logging.getLogger loggers, which have no handler of
    their own. The handlers (and their redacting formatter) are the server's.
    """
    package_logger = logging.getLogger("rag")
    for handler in logger.handlers:
        package_logger.addHandler(handler)
    package_logger.setLevel(logging.INFO)


if __name__ == "__main__":
    _route_package_logs()
    server = RagPipelineMCPServer()
    server.run_http()
