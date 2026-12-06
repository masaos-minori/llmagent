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

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, cast

from audit_store.client import AuditUnavailableError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from shared.logger import Logger
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import SecurityCheckStatus
from shared.security.startup_flow import run_startup_validation

from mcp_servers.audit import AuditEmission, count_and_report, hash_query_value
from mcp_servers.dispatch import (
    DispatchResult,
    _to_call_tool_response,
    audit_client,
    dispatch_tool,
)
from mcp_servers.execution_context import ExecutionContext, ExecutionContextError
from mcp_servers.health_response import dedup_health_details, make_health_response
from mcp_servers.models import CallToolRequest, CallToolResponse, McpTool
from mcp_servers.rag_pipeline.rag_pipeline_models import (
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
    ToolArgs,
    _FastAPIApp,
    attach_auth_middleware,
    build_tools_response,
    extract_execution_context,
    extract_request_context,
    require_auth_token,
)

logger = Logger(__name__, "/opt/llm/logs/rag-mcp.log")

# ──────────────────────────────────────────────────────────────────────────────
# Typed config object (module-level singleton)
# ──────────────────────────────────────────────────────────────────────────────
_cfg: RagPipelineConfig = RagPipelineConfig.load()

RAG_PIPELINE_SERVER_KEY = "rag_pipeline"
RAG_PIPELINE_OWN_CONFIG_FILE = "rag_pipeline_mcp_server.toml"


def _rag_security_view(cfg: RagPipelineConfig) -> dict[str, object]:
    """Build the non-secret view the posture fingerprint is computed from.

    Path- and host-valued fields are carried as presence booleans only, and
    `auth_token` / `mqe_prompt_template` are excluded.
    """
    return {
        "own_config_file": RAG_PIPELINE_OWN_CONFIG_FILE,
        "embed_url_configured": bool(cfg.embed_url),
        "llm_url_configured": bool(cfg.llm_url),
        "rag_db_path_configured": bool(cfg.rag_db_path),
        "sqlite_vec_so_configured": bool(cfg.sqlite_vec_so),
        "sqlite_timeout": cfg.sqlite_timeout,
        "sqlite_busy_timeout_ms": cfg.sqlite_busy_timeout_ms,
        "use_mqe": cfg.use_mqe,
        "use_rrf": cfg.use_rrf,
        "use_rerank": cfg.use_rerank,
        "use_refiner": cfg.use_refiner,
        "rrf_k": cfg.rrf_k,
        "top_k_search": cfg.top_k_search,
        "top_k_rerank": cfg.top_k_rerank,
        "rag_top_k": cfg.rag_top_k,
        "rag_min_score": cfg.rag_min_score,
        "max_chunks_per_doc": cfg.max_chunks_per_doc,
        "refiner_max_tokens": cfg.refiner_max_tokens,
        "refiner_max_chars_per_chunk": cfg.refiner_max_chars_per_chunk,
        "refiner_timeout": cfg.refiner_timeout,
        "mqe_n_queries": cfg.mqe_n_queries,
    }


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
        config_view=_rag_security_view(_cfg),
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
    """Start and stop the shared RAG pipeline service."""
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
    cast(_FastAPIApp, app),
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
    """Return dependency problems, if any, for the health check."""
    deps: dict[str, str] = {}
    try:
        from shared.config_loader import ConfigLoader

        cfg = ConfigLoader().load("rag_pipeline_mcp_server.toml")
        embed_url = cfg.get("embed_url")
        if not embed_url or not isinstance(embed_url, str):
            deps["embed_url"] = "not configured"
        elif not await _embed_reachable(embed_url):
            deps["embed_url"] = "unreachable"
    except Exception:  # noqa: BLE001 — health check must not fail on config errors
        deps["config"] = "check failed"
    return deps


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
async def list_tools(
    include_disabled: bool = False, disabled_code: str | None = None
) -> dict[str, Any]:
    """List available RAG tools with server_key="rag_pipeline"."""
    annotated = [
        {**t, "enabled": enabled, "disabled_reason": reason}
        for t in TOOL_LIST
        for enabled, reason in [_rag_pipeline_tool_availability(_cfg, t["name"])]
    ]
    return build_tools_response(
        cast("list[McpTool]", annotated),
        "rag_pipeline",
        include_disabled=include_disabled,
        disabled_code=disabled_code,
    )


async def _dispatch_rag_tool(
    name: str, args: ToolArgs, context: ExecutionContext | None = None
) -> DispatchResult:
    """Route RAG pipeline tool calls through the service's dispatch table."""
    return await dispatch_tool(
        _service.get_dispatch_table(), name, args, context=context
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

    server_name = "rag-pipeline-mcp"
    server_version = "1.0.0"
    # The key this process's audit client stamps as its `service` (Plan row 24, REQ-009).
    server_key = RAG_PIPELINE_SERVER_KEY
    http_port = 8010
    own_config_file = "rag_pipeline_mcp_server.toml"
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
    """Refuse HTTP bind when the posture is not validated (AC-003).

    The gate reads only `validated`: the payload `ready` is derived in
    `make_health_response()` from dependencies plus `validated`, so this module never
    invents its own Ready rule. The log line carries check ids and reason codes only;
    database paths, the extension path, and the internal service hosts are excluded.
    """
    if _security_posture.validated:
        return
    failed = ", ".join(
        f"{check.check_id}:{check.reason_code}"
        for check in _security_posture.checks
        if check.status is SecurityCheckStatus.FAILED
    )
    logger.error(
        "rag-pipeline-mcp: security posture FAILED (%s) — refusing to bind", failed
    )
    raise SystemExit(1)


if __name__ == "__main__":
    _enforce_posture_gate()
    server = RagPipelineMCPServer()
    server.run_http()
