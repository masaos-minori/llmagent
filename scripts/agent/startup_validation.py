"""scripts/agent/startup_validation.py

Startup validation pipeline: LLM/Embed health, MCP readiness and Security
Posture validation, tool definitions, routing drift/safety tiers, and RAG
consistency.

Security input is the posture each MCP server publishes, validated in
``agent.services.mcp_health.check_readiness()``. This module assembles
the pipeline; it validates no configuration of another module.
"""

from __future__ import annotations

import asyncio
import sqlite3
import threading
from typing import TYPE_CHECKING

from db.models import OVERALL_TIMED_OUT, OVERALL_UNAVAILABLE, FindingSeverity
from shared.component_mandatoriness import (
    ComponentMandatorinessError,
    load_component_mandatoriness,
)
from shared.logger import AGENT_LOG_PATH, Logger

from agent.context import AgentContext
from agent.production_config_validator import ProductionConfigValidator
from agent.services.mcp_health import (
    PostureGate,
    check_readiness,
    collect_server_postures,
)
from agent.services.mcp_tool_discovery import McpToolDiscoveryService
from agent.services.models import RagConsistencyResult
from agent.services.rag_maintenance_service import RagMaintenanceService
from agent.shared.health_models import StartupCheckStatus, StartupValidationResult

if TYPE_CHECKING:
    from agent.cli_view import CLIView

logger = Logger(__name__, AGENT_LOG_PATH)

RAG_CONSISTENCY_TIMEOUT_SEC: float = 30.0


def _classify_rag_failure(exc: Exception) -> str:
    """Classify a RAG consistency failure by root cause.

    ``ConnectionError`` is an ``OSError``, so it is tested first.
    """
    if isinstance(exc, (ConnectionError, TimeoutError)):
        return "NETWORK_TRANSIENT"
    if isinstance(exc, (sqlite3.Error, OSError)):
        return "DATABASE_OR_IO"
    if isinstance(
        exc, (AttributeError, NameError, TypeError, LookupError, AssertionError)
    ):
        return "PROGRAMMING_ERROR"
    return "UNKNOWN"


def _rag_unverified_status(state: str) -> StartupCheckStatus:
    """Policy point: the startup severity of an unverified RAG consistency check.

    Applies the approved ADR-004 Decision Group 2 item 7 (approval records of 2026-12-04
    and 2026-12-06): a timed-out, failed or unverified check is a warning, startup
    continues and no function is disabled. This is the one place to change if that
    decision changes; it names behavior only, not `failure_category`. Confirmed findings
    are routed by their own severity in `_record_rag_findings` and are not decided here.
    """
    if state in (OVERALL_UNAVAILABLE, OVERALL_TIMED_OUT):
        return StartupCheckStatus.WARNING
    raise ValueError(f"not an unverified RAG consistency state: {state!r}")


def _record_rag_unverified(
    pipeline: StartupValidationResult, state: str, message: str
) -> None:
    """Record an unverified RAG consistency result through the policy point."""
    if _rag_unverified_status(state) == StartupCheckStatus.FATAL:
        pipeline.add_fatal("rag_consistency", message)
    else:
        pipeline.add_warning("rag_consistency", message)


def _record_rag_findings(
    pipeline: StartupValidationResult, rag_check: RagConsistencyResult
) -> None:
    """Record every finding of an inconsistent RAG result by its severity.

    Findings carry severity structurally (docs 05/03/04); route by it. No config
    path may downgrade a fatal finding (AC-4). An inconsistent result without any
    finding is itself FATAL: a result that cannot be explained is not trusted.
    """
    if not rag_check.findings:
        pipeline.add_fatal(
            "rag_consistency",
            "RAG consistency result is inconsistent but carries no finding; "
            "the result cannot be trusted.",
        )
        return
    for finding in rag_check.findings:
        message = f"{finding.message} Repair action: {finding.repair_action}"
        if finding.severity == FindingSeverity.FATAL:
            pipeline.add_fatal("rag_consistency", message)
        else:
            pipeline.add_warning("rag_consistency", message)


def check_routing_safety_tiers(ctx: AgentContext) -> list[str]:
    """Return tier-drift findings comparing the seed registry with live declarations.

    Agentcfg003 REQ-007 (AC-10): the shared check compares the reference seed
    registry against the live ``RuntimeToolRegistry`` — every live entry carries
    the ``agent_safety_tier`` its producer declared (the strict builder rejects an
    undeclared tier), so a seed tool with no live entry is the drift finding.
    The removed ``tool_safety_tiers`` configuration map no longer feeds the check.
    The findings are a drift report only: no caller may use them to classify a
    tool. An empty live registry (config-build / pre-discovery startup point) has
    nothing to compare and returns no findings.
    """
    from shared.tool_routing_validation import check_tool_safety_tiers

    services = ctx.services
    runtime_registry = getattr(services, "runtime_tools", None) if services else None
    warnings: list[str] = check_tool_safety_tiers(runtime_registry=runtime_registry)
    return warnings


def _check_component_mandatoriness(
    ctx: AgentContext, pipeline: StartupValidationResult
) -> None:
    """Abort startup on a mandatoriness registry conflict or unknown server.

    Loads the component-mandatoriness registry once and cross-checks each
    configured MCP server's ``required`` value against the approved
    classification via ``ProductionConfigValidator.validate_against_registry``.
    A conflicting or unknown server yields exactly one fatal per message under
    the ``component_mandatoriness`` source label. A missing or unparsable
    registry is also fatal (ADR-004 Fail-Fast). Synchronous; reads no network
    state. Callers must run this before MCP tool discovery so ``runtime_tools``
    is never published when the gate fails (AC-3).
    """
    try:
        registry = load_component_mandatoriness()
    except (ComponentMandatorinessError, FileNotFoundError, OSError) as exc:
        pipeline.add_fatal(
            "component_mandatoriness",
            f"Undeterminable component mandatoriness: {exc}",
            remediation=(
                "Ensure registry/component_mandatoriness.yaml exists and is "
                "valid (ADR-004 Fail-Fast)."
            ),
        )
        return

    required_map = {key: srv.required for key, srv in ctx.cfg.mcp.mcp_servers.items()}
    for message in ProductionConfigValidator().validate_against_registry(
        registry, required_map
    ):
        pipeline.add_fatal(
            "component_mandatoriness",
            message,
            remediation=(
                "Correct the server's 'required' value in config/agent.toml or "
                "reclassify via agent_08_04 "
                "(registry: registry/component_mandatoriness.yaml)"
            ),
        )


def _check_embedding_dimensions(
    ctx: AgentContext, pipeline: StartupValidationResult
) -> None:
    """Record a FATAL when the Memory and DB embedding dimensions differ.

    Compares the configured Memory-side dimension (`agent.config_dataclasses.MemoryConfig`)
    with the DB-side dimension `db.config.build_db_config()` populated from the store
    constant. A mismatch means the vector stores and the configured expectation disagree,
    so startup aborts before tool discovery publishes anything; a match records OK.
    Synchronous; reads no database file and no network state.
    """
    memory_dim = ctx.cfg.memory.memory_embed_dim
    db_dim = ctx.cfg.db.embedding_dims
    if memory_dim == db_dim:
        pipeline.add_ok("embedding_dimensions")
        return
    pipeline.add_fatal(
        "embedding_dimensions",
        f"Embedding dimension mismatch: memory_embed_dim={memory_dim} "
        f"but the store uses {db_dim}.",
        remediation=(
            "Set memory_embed_dim in config/agent.toml to the store dimension "
            "reported by scripts/db/store_protocols.py (get_embedding_dims)."
        ),
    )


async def _check_service_readiness(
    ctx: AgentContext, pipeline: StartupValidationResult
) -> dict[str, PostureGate] | None:
    """Probe each MCP server once, classify readiness and return the probed gates.

    One observation rule: the same gates go to readiness (which classifies them) and
    to discovery, so discovery never applies a gate readiness did not see. Returns
    None when probing or classification raises; the failure is recorded as a FATAL.
    """
    try:
        gates = await collect_server_postures(ctx)
        result = await check_readiness(ctx, gates=gates)
        for msg in result.warning_messages():
            pipeline.add_warning("readiness", msg)
        for msg in result.error_messages():
            pipeline.add_fatal("readiness", msg)
        if not result.has_issues:
            pipeline.add_ok("readiness")
    except Exception as exc:  # noqa: BLE001 — an unexpected readiness-probe failure must be captured and reported as a pipeline fatal rather than crashing startup outright
        pipeline.add_fatal("readiness", f"Readiness check failed: {exc}")
        return None
    return gates


async def _discover_tools(
    ctx: AgentContext, pipeline: StartupValidationResult, gates: dict[str, PostureGate]
) -> None:
    """Discover and validate MCP tools and publish the runtime registry.

    ADR-004 Decision #14: a FATAL discovery finding always routes through
    pipeline.add_fatal() unconditionally — this safety/integrity Fail-Fast path is
    not weakened by any environment/profile distinction. Discovery reuses the
    readiness gates and fails closed: an unavailable gate means no server allowed.
    """
    try:
        discovery = await McpToolDiscoveryService(
            ctx, posture_gates=gates
        ).discover_all()
        ctx.services_required.runtime_tools = discovery.registry
        # Wire RuntimeToolRegistry into ToolExecutor routing resolver.
        ctx.services_required.tools.set_runtime_registry(discovery.registry)

        if not discovery.findings and not discovery.unreachable:
            pipeline.add_ok("mcp_tool_discovery")
        else:
            for outcome in discovery.findings:
                if outcome.status == StartupCheckStatus.FATAL:
                    pipeline.add_fatal("mcp_tool_discovery", outcome.message)
                elif outcome.status == StartupCheckStatus.WARNING:
                    pipeline.add_warning("mcp_tool_discovery", outcome.message)
    except Exception as exc:  # noqa: BLE001 — an unexpected discovery-stage error must be captured and converted into a classified pipeline fatal rather than escaping the validation stage unreported
        msg = f"MCP tool discovery failed: {exc}. Startup is aborted; no session is created."
        pipeline.add_fatal(
            "mcp_tool_discovery",
            msg,
            remediation="Check MCP server connectivity and configuration.",
        )


async def _check_rag_consistency(
    ctx: AgentContext, pipeline: StartupValidationResult
) -> None:
    """Run the RAG consistency check off the event loop, bounded by a timeout."""
    stop = threading.Event()
    try:
        loop = asyncio.get_running_loop()
        rag_check = await asyncio.wait_for(
            loop.run_in_executor(
                None,
                lambda: RagMaintenanceService(ctx.cfg.db).consistency(stop=stop),
            ),
            timeout=RAG_CONSISTENCY_TIMEOUT_SEC,
        )
        if rag_check.is_consistent:
            pipeline.add_ok("rag_consistency")
        else:
            _record_rag_findings(pipeline, rag_check)
    except asyncio.CancelledError:
        # The awaiting stage was cancelled (shutdown request): the executor
        # future is cancelled but the worker thread keeps running, so set the
        # run's stop event before propagating the cancellation.
        stop.set()
        raise
    except TimeoutError:
        stop.set()
        logger.warning(
            "RAG consistency check timed out after %ss",
            RAG_CONSISTENCY_TIMEOUT_SEC,
        )
        _record_rag_unverified(
            pipeline,
            OVERALL_TIMED_OUT,
            f"RAG consistency check timed out after "
            f"{RAG_CONSISTENCY_TIMEOUT_SEC:g}s; startup continues "
            "with RAG consistency unverified.",
        )
    except Exception as exc:  # noqa: BLE001 — a failed RAG consistency check is an availability failure (ADR-004);
        # it is reported as a warning and startup continues with RAG consistency unverified.
        category = _classify_rag_failure(exc)
        logger.warning("RAG consistency check failed: %s", exc)
        _record_rag_unverified(
            pipeline,
            OVERALL_UNAVAILABLE,
            "RAG consistency check failed: "
            f"{category} ({type(exc).__name__}): {exc}; startup continues "
            "with RAG consistency unverified.",
        )


class StartupValidationPipeline:
    """Owns the full service-validation pipeline."""

    def __init__(self, ctx: AgentContext, view: CLIView) -> None:
        self._ctx = ctx
        self._view = view

    def check_config(self) -> StartupValidationResult:
        """Run the configuration-only checks; none needs a running MCP server."""
        ctx = self._ctx
        pipeline = StartupValidationResult()

        # 1. MCP authentication check
        missing_auth = [
            key
            for key, srv in ctx.cfg.mcp.mcp_servers.items()
            if not srv.is_disabled and not srv.auth_token
        ]
        if missing_auth:
            pipeline.add_fatal(
                "mcp_auth",
                f"MCP server(s) missing auth_token: {', '.join(sorted(missing_auth))}",
                remediation="Set a non-empty auth_token (via environment variable) for every MCP server before startup.",
            )
        else:
            pipeline.add_ok("mcp_auth")

        # 2. Component mandatoriness cross-check
        # Runs before discovery publication: a registry conflict or an unknown
        # server aborts startup so runtime_tools is never published (AC-3).
        # Synchronous; reads no network state, so it costs nothing here.
        _check_component_mandatoriness(ctx, pipeline)

        # 3. Routing tier drift
        # Drift report comparing the reference seed registry with the live
        # declared tools (agentcfg003 AC-10): findings are reported, never
        # consulted for a tool decision. At this pre-discovery point the live
        # registry is empty, so the stage reports nothing until tools exist.
        try:
            for msg in check_routing_safety_tiers(ctx):
                pipeline.add_fatal(
                    "routing_drift",
                    msg,
                    remediation=(
                        "Register the tool through its producer with a declared "
                        "agent_safety_tier; declared metadata is the only tier "
                        "source (ADR-004 INV-07)."
                    ),
                )
        except Exception as exc:  # noqa: BLE001 — Safety Tier failures are Fail-Closed per INV-07; broad catch keeps a report-path failure from changing startup behaviour
            pipeline.add_fatal(
                "routing_drift", f"Routing tier drift check failed: {exc}"
            )

        return pipeline

    async def check_services(self) -> StartupValidationResult:
        """Probe LLM/Embed health, validate MCP readiness and Security Posture, discover tools, and check RAG consistency."""

        ctx = self._ctx
        pipeline = StartupValidationResult()

        # 4. Embedding dimension agreement
        # Runs before the readiness probe: a mismatch is determinable from the typed
        # config alone, so the aborting case costs no probe and publishes no tools.
        _check_embedding_dimensions(ctx, pipeline)
        if pipeline.has_fatal:
            return pipeline

        # 5. Service readiness
        gates = await _check_service_readiness(ctx, pipeline)

        # A readiness FATAL skips tool discovery and the RAG check. A missing
        # gate mapping always comes with a fatal outcome.
        if pipeline.has_fatal or gates is None:
            return pipeline

        # 6. MCP tool discovery and validation (consolidated)
        await _discover_tools(ctx, pipeline, gates)

        # A tool-discovery FATAL skips the RAG check too.
        if pipeline.has_fatal:
            return pipeline

        # 7. RAG consistency
        await _check_rag_consistency(ctx, pipeline)

        return pipeline
