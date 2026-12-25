"""scripts/agent/factory.py

AgentContext assembly factory.

Service injection into ctx.services is separated from AgentREPL to enable testing.
CommandRegistry and Orchestrator are not services: ComponentInitializer
(agent/startup_component_init.py) constructs them after this wiring.

Lifecycle classes live in agent/lifecycle_router.py:
  _ServerLifecycleRouter — coordinator (state tracking, cooldown, shutdown guard)
  _SubprocessLifecycleManager — subprocess collaborator (start/restart/shutdown)
Only the router implements LifecycleManagerProtocol.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING

import httpx
from audit_store.client import AuditClient
from audit_store.socket_writer import SocketWriter, resolve_socket_path
from shared.git_helper import get_repo_info, resolve_repository_identity
from shared.llm_client import LLMClient, build_embed_url, build_llm_url
from shared.mcp_health import McpServerHealthRegistry
from shared.otel_tracer import TracerProtocol, build_tracer
from shared.tool_executor import ToolExecutor
from shared.vector_validation import get_embedding_dims

from agent.cli_view import CLIView
from agent.context import AgentContext, AppServices
from agent.history import HistoryManager
from agent.http_lifecycle_process_terminator import ProcessTerminator
from agent.lifecycle_protocol import LifecycleManagerProtocol
from agent.lifecycle_router import _ServerLifecycleRouter
from agent.repository_gateway import RepositoryGateway
from agent.services.config_pending_state import PendingConfigState
from agent.services.maintenance_jobs import MaintenanceJobRegistry

if TYPE_CHECKING:
    from agent.memory.services import MemoryServices

logger = logging.getLogger(__name__)


def _build_audit_client() -> AuditClient:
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


def _warn_on_token_difference(ctx: AgentContext, prompt_tokens: int) -> None:
    """Warn when the server counts the prompt very differently from the assembly.

    The safety margin is the allowance for that difference; counts only are logged.
    """
    report = ctx.conv.last_assembly
    margin = ctx.cfg.llm.llm_safety_margin_tokens
    if report is None or not report.total_tokens or not margin or not prompt_tokens:
        return
    if abs(prompt_tokens - report.total_tokens) > margin:
        logger.warning(
            "Prompt token count differs from the assembled count: server=%d assembled=%d",
            prompt_tokens,
            report.total_tokens,
        )


def _build_llm_client(
    ctx: AgentContext,
    view: CLIView,
    *,
    on_client_created: Callable[[httpx.AsyncClient], None] | None = None,
) -> tuple[httpx.AsyncClient, LLMClient]:
    """Build httpx.AsyncClient and LLMClient; return both."""

    def _on_llm_usage(prompt_tokens: int, completion_tokens: int) -> None:
        """Callback to accumulate token usage statistics."""
        _warn_on_token_difference(ctx, prompt_tokens)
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
    return http, llm


def _build_tool_executor(
    ctx: AgentContext,
    http: httpx.AsyncClient,
) -> tuple[ToolExecutor, LifecycleManagerProtocol, McpServerHealthRegistry]:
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
        process_terminator=ProcessTerminator(
            kill_confirm_timeout_sec=ctx.cfg.shutdown_termination_confirm_seconds
        ),
    )
    tools.set_lifecycle(lifecycle)
    return tools, lifecycle, registry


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
        compress_temperature=ctx.cfg.llm.llm_compress_temperature,
        compress_max_tokens=ctx.cfg.llm.llm_compress_max_tokens,
        on_compress=view.write_compress_notice,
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
    and assigns it to ctx.services.  ComponentInitializer constructs CommandRegistry
    and Orchestrator after this returns; `AgentREPL.run()` hands them to
    `ReplInputLoop.bind()`.

    When on_client_created is given it is called with the fresh httpx.AsyncClient
    right after construction and before LLMClient is built, so an async caller can
    reach the client for failure cleanup inside the pre-assignment window.
    """
    audit_client = _build_audit_client()
    http, llm = _build_llm_client(ctx, view, on_client_created=on_client_created)
    tools, lifecycle, health_registry = _build_tool_executor(ctx, http)
    hist_mgr = _build_history_manager(ctx, view, http)
    job_registry = MaintenanceJobRegistry()
    pending_config = PendingConfigState()
    memory = _build_memory_services(ctx, http)

    ctx.services = AppServices(
        http=http,
        llm=llm,
        tools=tools,
        lifecycle=lifecycle,
        hist_mgr=hist_mgr,
        audit_client=audit_client,
        job_registry=job_registry,
        gateway=RepositoryGateway(executor=tools, cfg=ctx.cfg),
        health_registry=health_registry,
        pending_config=pending_config,
        memory=memory,
    )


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
    safety setting. The repository identity and the branch are resolved once.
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
        vector_max_distance=memory_cfg.memory_vector_max_distance,
        recency_days=memory_cfg.memory_recency_days,
        db_config=ctx.cfg.db,
    )
    store = MemoryStore(embed_dim=get_embedding_dims(), db_config=ctx.cfg.db)
    branch = _resolve_branch_for_memory()
    repo, *aliases = resolve_repository_identity()
    if memory_cfg.memory_recall_unscoped:
        aliases.append("")
    logger.info("Memory repository identity: %s", repo)
    injection = MemoryInjectionService(
        InjectionPolicy(
            max_episodic=memory_cfg.memory_max_inject_episodic,
            max_snippet_length=memory_cfg.memory_max_content_chars,
        ),
        retriever,
        embed_client,
        repo=repo,
        branch=branch,
        extra_repos=tuple(aliases),
    )
    ingestion = MemoryIngestionService(
        store,
        retriever,
        embed_client,
        dedup_policy=DedupPolicy(threshold=memory_cfg.memory_dedup_threshold),
        repo=repo,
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
    )
