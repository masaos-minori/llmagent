"""scripts/agent/factory.py

AgentContext assembly factory.

Service injection into ctx.services is separated from AgentREPL to enable testing.
CommandRegistry and Orchestrator remain on AgentREPL because they reference
REPL instance state directly.

Lifecycle classes live in agent/lifecycle_router.py:
  _ServerLifecycleRouter — coordinator (state tracking, cooldown, shutdown guard)
  _SubprocessLifecycleManager — subprocess collaborator (start/restart/shutdown)
Only the router implements LifecycleManagerProtocol.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

import httpx
from audit_store.client import AuditClient
from audit_store.socket_writer import SocketWriter, resolve_socket_path
from db.store_protocols import get_embedding_dims
from shared.git_helper import get_repo_info
from shared.llm_client import LLMClient, build_embed_url, build_llm_url
from shared.mcp_health import McpServerHealthRegistry
from shared.otel_tracer import TracerProtocol, build_tracer
from shared.tool_executor import ToolExecutor

from agent.cli_view import CLIView
from agent.context import AgentContext, AppServices
from agent.history import HistoryManager
from agent.http_lifecycle_process_terminator import ProcessTerminator
from agent.lifecycle_protocol import LifecycleManagerProtocol
from agent.lifecycle_router import _ServerLifecycleRouter
from agent.repository_gateway import RepositoryGateway
from agent.services.config_pending_state import PendingConfigState
from agent.services.maintenance_jobs import MaintenanceJobRegistry
from agent.workflow.state_store import StateStore

if TYPE_CHECKING:
    from agent.memory.services import MemoryServices

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LlmClientResult:
    """Result of building httpx.AsyncClient and LLMClient."""

    http: httpx.AsyncClient
    llm: LLMClient


@dataclass(frozen=True)
class ToolExecutorResult:
    """Result of building ToolExecutor, lifecycle manager, and health registry."""

    tools: ToolExecutor
    lifecycle: LifecycleManagerProtocol
    health_registry: McpServerHealthRegistry


def _build_audit_client(ctx: AgentContext) -> AuditClient:
    """Build the audit client for the process (REQ-013: no file-path sink).

    The Audit Writer is a separate process (ADR-018); the client reaches it over its
    socket and has no SQL access and no store path key. A missing or unreachable
    Writer refuses an audit-required append with `AuditUnavailableError`, never
    silently dropping it (INV-04).
    """
    return AuditClient(
        SocketWriter(resolve_socket_path()),
        service="agent",
        service_instance_id=uuid.uuid4().hex,
    )


def _build_llm_client(
    ctx: AgentContext,
    view: CLIView,
    *,
    on_client_created: Callable[[httpx.AsyncClient], None] | None = None,
) -> LlmClientResult:
    """Build httpx.AsyncClient and LLMClient; return both."""

    def _on_llm_usage(prompt_tokens: int, completion_tokens: int) -> None:
        """Callback to accumulate token usage statistics."""
        ctx.stats.stat_input_tokens = (ctx.stats.stat_input_tokens or 0) + prompt_tokens
        ctx.stats.stat_output_tokens = (
            ctx.stats.stat_output_tokens or 0
        ) + completion_tokens

    http = httpx.AsyncClient(timeout=ctx.cfg.llm.http_timeout)
    if on_client_created is not None:
        on_client_created(http)
    llm = LLMClient(
        http,
        retry_base_delay=ctx.cfg.llm.llm_retry_base_delay,
        temperature=ctx.cfg.llm.llm_temperature,
        max_tokens=ctx.cfg.llm.llm_max_tokens,
        on_token=view.write_token,
        on_usage=_on_llm_usage,
        sse_heartbeat_timeout=ctx.cfg.llm.sse_heartbeat_timeout,
        sse_malformed_retry=ctx.cfg.llm.sse_malformed_retry,
        sse_reconnect_max=ctx.cfg.llm.sse_reconnect_max,
        llm_stream_retry_on_heartbeat_timeout=ctx.cfg.llm.llm_stream_retry_on_heartbeat_timeout,
        llm_stream_retry_on_malformed_chunk=ctx.cfg.llm.llm_stream_retry_on_malformed_chunk,
    )
    return LlmClientResult(http=http, llm=llm)


def _build_tool_executor(
    ctx: AgentContext,
    http: httpx.AsyncClient,
) -> ToolExecutorResult:
    """Build ToolExecutor, lifecycle manager, and health registry; return all three."""
    registry = McpServerHealthRegistry()
    tools = ToolExecutor(
        http,
        server_configs=ctx.cfg.mcp.mcp_servers,
        concurrency_limits=ctx.cfg.tool.tool_concurrency_limits,
        health_registry=registry,
    )
    lifecycle: LifecycleManagerProtocol = _ServerLifecycleRouter(
        ctx.cfg.mcp.mcp_servers,
        tools,
        process_terminator=ProcessTerminator(
            kill_confirm_timeout_sec=ctx.cfg.shutdown_termination_confirm_seconds
        ),
    )
    tools.set_lifecycle(lifecycle)
    return ToolExecutorResult(
        tools=tools, lifecycle=lifecycle, health_registry=registry
    )


def _build_history_manager(
    ctx: AgentContext,
    view: CLIView,
    http: httpx.AsyncClient,
) -> HistoryManager:
    """Build and return HistoryManager."""
    return HistoryManager(
        http,
        # Derived here: ctx.conv.llm_url is assigned by ComponentInitializer only after build_agent_context returns.
        llm_url=build_llm_url(ctx.cfg.llm.llm_url),
        char_limit=ctx.cfg.llm.context_char_limit,
        compress_turns=ctx.cfg.llm.context_compress_turns,
        compress_temperature=ctx.cfg.llm.llm_compress_temperature,
        compress_max_tokens=ctx.cfg.llm.llm_compress_max_tokens,
        on_compress=view.write_compress_notice,
        protect_turns=ctx.cfg.llm.history_protect_turns,
        token_limit=ctx.cfg.llm.context_token_limit,
        tokenize_url=ctx.cfg.llm.tokenize_url,
    )


def init_tracer(ctx: AgentContext) -> TracerProtocol:
    """Build and return an OTel tracer; returns a NoOp stub when otel_enabled=False."""
    return build_tracer(
        enabled=ctx.cfg.obs.otel_enabled,
        service_name=ctx.cfg.obs.otel_service_name,
        otlp_endpoint=ctx.cfg.obs.otel_endpoint,
    )


def build_agent_context(
    ctx: AgentContext,
    view: CLIView,
    *,
    on_client_created: Callable[[httpx.AsyncClient], None] | None = None,
) -> None:
    """Inject all services into ctx.services.

    Builds services sequentially, then creates a fully-initialized AppServices
    and assigns it to ctx.services.  CommandRegistry and Orchestrator are wired
    by `AgentREPL.run()` calling `ReplInputLoop.bind()` after this returns.

    When on_client_created is given it is called with the fresh httpx.AsyncClient
    right after construction and before LLMClient is built, so an async caller can
    reach the client for failure cleanup inside the pre-assignment window.
    """
    audit_client = _build_audit_client(ctx)
    llm_result = _build_llm_client(ctx, view, on_client_created=on_client_created)
    http = llm_result.http
    tools_result = _build_tool_executor(ctx, http)
    hist_mgr = _build_history_manager(ctx, view, http)
    job_registry = MaintenanceJobRegistry()
    pending_config = PendingConfigState()
    memory = _build_memory_services(ctx, http)

    ctx.services = AppServices(
        http=http,
        llm=llm_result.llm,
        tools=tools_result.tools,
        lifecycle=tools_result.lifecycle,
        hist_mgr=hist_mgr,
        audit_client=audit_client,
        job_registry=job_registry,
        gateway=RepositoryGateway(executor=tools_result.tools, cfg=ctx.cfg),
        health_registry=tools_result.health_registry,
        pending_config=pending_config,
        memory=memory,
    )

    _wire_plain_repl_intent_store(ctx)


def _resolve_branch_for_memory() -> str:
    """Resolve the git branch for the memory layer; "" (global scope) on any failure.

    A detached HEAD also yields "": an event written there would match no branch.
    """
    result = get_repo_info()
    if result.success and result.data:
        branch = result.data.get("branch", "")
        return "" if branch == "HEAD (detached)" else branch
    logger.warning(
        "Memory branch resolution failed: %s; falling back to global scope",
        result.failure_reason if result.failure_reason else "unknown",
    )
    return ""


def _build_memory_services(
    ctx: AgentContext, http: httpx.AsyncClient
) -> MemoryServices | None:
    """Build the Episodic Memory facade when ``use_memory_layer`` is true, else None.

    The memory package is imported here so a disabled layer costs nothing at startup.
    The policy, retriever, and ingestion parameters come from ``MemoryConfig``. The embedding
    client receives the full connection settings because ``memory_local_only`` is a
    safety setting. ``repository`` stays empty and the branch is resolved once.
    """
    if not ctx.cfg.memory.use_memory_layer:
        return None

    from agent.memory.embedding_client import (  # lazy
        EmbeddingClient,
        EmbeddingClientConfig,
    )
    from agent.memory.enums import DedupPolicy  # lazy
    from agent.memory.extract import ExtractionPolicy  # lazy
    from agent.memory.ingestion import MemoryIngestionService  # lazy
    from agent.memory.injection import InjectionPolicy, MemoryInjectionService  # lazy
    from agent.memory.retriever import HybridRetriever  # lazy
    from agent.memory.services import MemoryServices  # lazy
    from agent.memory.store import MemoryStore  # lazy

    memory_cfg = ctx.cfg.memory
    embed_client = EmbeddingClient(
        EmbeddingClientConfig(
            embed_url=build_embed_url(memory_cfg.memory_embed_url),
            timeout=memory_cfg.memory_embed_timeout_sec,
            local_only=memory_cfg.memory_local_only,
        ),
        http,
        enabled=memory_cfg.memory_embed_enabled,
    )
    retriever = HybridRetriever(
        fts_limit=memory_cfg.memory_fts_limit,
        rrf_k=memory_cfg.memory_rrf_k,
        recency_days=memory_cfg.memory_recency_days,
        embed_client=embed_client,
        db_config=ctx.cfg.db,
    )
    store = MemoryStore(embed_dim=get_embedding_dims(), db_config=ctx.cfg.db)
    branch = _resolve_branch_for_memory()
    injection = MemoryInjectionService(
        InjectionPolicy(
            max_episodic=memory_cfg.memory_max_inject_episodic,
            max_snippet_length=memory_cfg.memory_max_content_chars,
        ),
        retriever,
        embed_client,
        branch=branch,
    )
    ingestion = MemoryIngestionService(
        store,
        retriever,
        embed_client,
        dedup_policy=DedupPolicy(threshold=memory_cfg.memory_dedup_threshold),
        branch=branch,
        max_content_chars=memory_cfg.memory_max_content_chars,
        db_config=ctx.cfg.db,
        extraction_policy=ExtractionPolicy(
            max_entries=memory_cfg.memory_max_events_per_session,
            max_events_per_session=memory_cfg.memory_max_events_per_session,
        ),
        capacity=ctx.capacity_monitor.tracker,
    )
    logger.info("MemoryServices initialised (use_memory_layer=True)")
    return MemoryServices(
        injection=injection,
        ingestion=ingestion,
        store=store,
        retriever=retriever,
        embedding_client=embed_client,
        db_config=ctx.cfg.db,
    )


def _wire_plain_repl_intent_store(ctx: AgentContext) -> None:
    """Wire a session-scoped tool_call_state recorder for plain-REPL sessions.

    mcpdl001 REQ-007 (AC-5): tool_runner fails closed on side-effecting calls
    whose intent row cannot be written; without this wiring every plain-REPL
    interactive write would be denied. The pseudo task id is session-scoped
    (Plan UNK-02 default naming; the DB session row id is not yet assigned at
    factory time). Idempotent: only sets the recorder while it is still None.
    workflow_engine_adapter._activate_workflow overwrites both fields when a
    workflow task activates, so workflow sessions are unaffected.

    The store instance is kept alive through its close hook on ctx.services so
    ResourceShutdownCoordinator closes it with the other AppServices resources
    on shutdown. Construction failures propagate — fail-closed at execution
    time via tool_runner, not swallowed here.
    """
    if ctx.services is None or ctx.workflow.tool_call_recorder is not None:
        return
    store = StateStore(db_config=ctx.cfg.db)
    ctx.services.session_intent_close = store.close
    ctx.workflow.tool_call_recorder = store
    if ctx.workflow.current_task_id is None:
        ctx.workflow.current_task_id = f"repl-session-{uuid.uuid4()}"
