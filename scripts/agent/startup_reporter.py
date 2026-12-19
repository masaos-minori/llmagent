"""scripts/agent/startup_reporter.py

Readiness reporter: pipeline result display and aggregated readiness status.

Replaces the repeated per-source/per-status counting blocks with
one shared _count_by_status() helper.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import TYPE_CHECKING

from shared.logger import AGENT_LOG_PATH, Logger

from agent.output_tags import OutputTag

if TYPE_CHECKING:
    from agent.cli_view import CLIView
    from agent.context import AgentContext
    from agent.shared.health_models import StartupValidationResult

logger = Logger(__name__, AGENT_LOG_PATH)


def _count_by_status(
    pipeline: StartupValidationResult, source: str
) -> OrderedDict[str, int]:
    """Count OK/FATAL/WARNING/SKIPPED outcomes for a single source.

    Returns an ordered dict: {OK: n, FATAL: n, WARNING: n, SKIPPED: n}.
    """
    counts: OrderedDict[str, int] = OrderedDict(
        [
            ("OK", 0),
            ("FATAL", 0),
            ("WARNING", 0),
            ("SKIPPED", 0),
        ]
    )
    for o in pipeline.outcomes:
        if o.source == source:
            key = o.status.name  # e.g., "OK", "FATAL", "WARNING", "SKIPPED"
            if key in counts:
                counts[key] += 1
    return counts


def _status_word(counts: OrderedDict[str, int]) -> str:
    """Return the highest-precedence present status: FATAL > WARNING > SKIPPED > OK."""
    if counts["FATAL"] > 0:
        return "FATAL"
    if counts["WARNING"] > 0:
        return "WARNING"
    if counts["SKIPPED"] > 0 and counts["OK"] == 0:
        return "SKIPPED"
    return "OK"


class ReadinessReporter:
    """Owns pipeline result display and readiness reporting."""

    def __init__(self, ctx: AgentContext, view: CLIView) -> None:
        self._ctx = ctx
        self._view = view

    def display_pipeline_results(self, pipeline: StartupValidationResult) -> None:
        """Display startup validation warnings and fatal errors via the CLI view."""
        from agent.shared.health_models import StartupCheckStatus

        for outcome in pipeline.outcomes:
            if outcome.status == StartupCheckStatus.WARNING:
                self._view.write_warning(f"{OutputTag.NON_FATAL} {outcome.message}")
            elif outcome.status == StartupCheckStatus.FATAL:
                self._view.write_fatal(outcome.message)
                if outcome.remediation:
                    self._view.write_fatal(f"  Remediation: {outcome.remediation}")
            elif outcome.status == StartupCheckStatus.SKIPPED:
                self._view.write_warning(f"{OutputTag.SKIPPED} {outcome.message}")

    def report_readiness(self, pipeline: StartupValidationResult) -> None:
        """Report aggregated readiness status after startup checks complete."""
        from shared.mcp_health import McpServerHealthState

        mcp_counts = _count_by_status(pipeline, "readiness")
        tool_disc_counts = _count_by_status(pipeline, "mcp_tool_discovery")
        rag_counts = _count_by_status(pipeline, "rag_consistency")

        lines: list[str] = []
        lines.append("Readiness Summary:")
        lines.append(
            f"  Service readiness: {_status_word(mcp_counts)} ({mcp_counts['FATAL']} fatal, {mcp_counts['WARNING']} warnings, {mcp_counts['SKIPPED']} skipped)"
        )
        lines.append(
            f"  Tool discovery: {_status_word(tool_disc_counts)} ({tool_disc_counts['FATAL']} fatal, {tool_disc_counts['WARNING']} warnings, {tool_disc_counts['SKIPPED']} skipped)"
        )
        lines.append(
            f"  RAG consistency: {_status_word(rag_counts)} ({rag_counts['FATAL']} fatal, {rag_counts['WARNING']} warnings, {rag_counts['SKIPPED']} skipped)"
        )
        # Compute unavailable_servers early; used for both the unreachable count
        # and the detailed excluded-tools list below.
        unavailable_servers: frozenset[str] = frozenset()
        runtime_tools = self._ctx.services_required.runtime_tools
        if runtime_tools is not None:
            unavailable_servers = runtime_tools.unavailable_servers
        if unavailable_servers:
            lines.append(f"  Unreachable servers: {len(unavailable_servers)}")
        degraded_keys = []
        registry = self._ctx.services_required.health_registry
        if registry is not None:
            degraded_keys = [
                key
                for key in self._ctx.cfg.mcp.mcp_servers
                if registry.get_state(key) == McpServerHealthState.DEGRADED
            ]
        if degraded_keys:
            lines.append(f"  Degraded servers: {', '.join(degraded_keys)}")
        if unavailable_servers:
            parts = sorted(unavailable_servers)
            lines.append(f"  Excluded tools (unavailable): {', '.join(parts)}")
        # REQ-008: the recorded capacity levels (startup.py refreshed first).
        # report_lines only reads recorded levels; the reporter never measures.
        for text in self._ctx.capacity_monitor.report_lines():
            lines.append(f"  {text}")
        self._view.write_warning("\n".join(lines))
        logger.info("Readiness summary: %s", "; ".join(lines))
