"""scripts/agent/services/mcp_status.py

McpStatusService — probe all MCP servers and format the status table.
"""

from __future__ import annotations

import contextlib
import dataclasses
import logging
from http import HTTPStatus
from typing import TYPE_CHECKING

import httpx
from shared.mcp_config import TransportType, get_effective_health_timeout
from shared.mcp_health import McpServerHealthState
from shared.mcp_health_contract import parse_health_body, readiness_from_report

from agent.lifecycle import LifecycleState
from agent.secrets_masker import redact_url
from agent.services.enums import McpAvailability, McpTier
from agent.services.exceptions import McpProbeError
from agent.services.mcp_health import _probe_mcp_health_detail
from agent.services.models import McpProbeResult
from agent.shared.health_models import (
    HealthInterpretation,
    McpHealthProbeResult,
    interpret_health_body,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from shared.mcp_config import McpServerConfig

    from agent.context import AgentContext
    from agent.services.config_pending_state import McpChangeKind, PendingMcpRecord
    from agent.services.models import ProcessInfoSnapshot

# Tier priority for determining the highest-risk tier across a server's tool set.
_TIER_PRIORITY: dict[McpTier, int] = {
    McpTier.READ_ONLY: 0,
    McpTier.WRITE_SAFE: 1,
    McpTier.WRITE_DANGEROUS: 2,
    McpTier.ADMIN: 3,
}

# Display labels for each tier value in the WRITE column (used by renderers).
TIER_LABELS: dict[McpTier, str] = {
    McpTier.READ_ONLY: "no",
    McpTier.WRITE_SAFE: "write-safe",
    McpTier.WRITE_DANGEROUS: "dangerous",
    McpTier.ADMIN: "admin",
}


def _display_reason(body: dict[str, object]) -> str:
    """The displayed reason value: the derivation's code, never a composed string.

    Decision recorded 2026-12-09 (owner): the display is a reader of `readiness_from_report()` and
    declares no required capability, so it reads the aggregate derivation for the parsed body. A
    single code is what the row shows; the derivation lists several codes in name order, so the row
    shows the first. A body the contract refuses has no code to report, so the row reports no reason
    value and keeps its parse-failure field. Counts reach the row through the body field as numbers,
    which is what the parser guarantees (REQ-006, AC-5, AC-7).
    """
    try:
        report = parse_health_body(body)
    except ValueError:
        return ""
    codes = readiness_from_report(report).codes
    return codes[0] if codes else ""


def _resolve_health_state(ctx: AgentContext, key: str) -> McpServerHealthState:
    """Get the health state for a server, falling back to UNAVAILABLE."""
    registry = ctx.services_required.health_registry
    if registry is None:
        return McpServerHealthState.UNAVAILABLE
    return registry.get_state(key)


@dataclasses.dataclass(frozen=True)
class McpPendingRow:
    """One MCP definition change `/mcp status` shows as pending, not as a live server.

    A distinct type from `McpProbeResult` on purpose: a pending definition has no
    probe state, so the command layer cannot render one as if it were a running
    server (REQ-008).

    Attributes:
        server_key: MCP server the record names.
        change: Definition change kind.
        field_paths: Config field paths that changed.  Field paths only: no
            configured value reaches the display (REQ-011).
    """

    server_key: str
    change: McpChangeKind
    field_paths: tuple[str, ...]


@dataclasses.dataclass(frozen=True)
class _HttpHealthStatus:
    """Named result of `_get_http_status_with_interpretation()` (mcpcallref010).

    Replaces the ten-element tuple return so the caller reads each value by name.

    Attributes:
        availability: Availability status enum for the probed endpoint.
        sandbox: Sandbox backend read from the body details, "" when absent.
        restart_recommended: Whether the probe result recommends a restart.
        operator_action_required: Whether the probe result asks for operator action.
        parse_failure_reason: Probe parse error; None when the body parsed.
        interpretation: Structured interpretation of the probed body; None when
            interpretation raised, and always None on the no-URL path.
        probe_result: The raw probe result the displayed row reads from.
    """

    availability: McpAvailability
    sandbox: str
    restart_recommended: bool
    operator_action_required: bool
    parse_failure_reason: str | None
    interpretation: HealthInterpretation | None
    probe_result: McpHealthProbeResult


@dataclasses.dataclass(frozen=True)
class _LifecycleFields:
    """Row fields read from a process snapshot."""

    managed: bool
    pid: int | None
    pgid: int | None
    running: bool | None
    last_exit_code: int | None
    last_shutdown_result: str


def _lifecycle_fields(snapshot: ProcessInfoSnapshot | None) -> _LifecycleFields:
    """Return the snapshot's row fields; an unmanaged server has no snapshot."""
    if snapshot is None:
        return _LifecycleFields(False, None, None, None, None, "")
    return _LifecycleFields(
        True,
        snapshot.pid,
        snapshot.pgid,
        snapshot.running,
        snapshot.last_exit_code,
        snapshot.termination_outcome or "",
    )


def _interpretation_fields(
    interp: HealthInterpretation | None, body: object
) -> tuple[str, list[str], list[str]]:
    """Return (self-reported status, dependency summary, details summary).

    The row's interpretation-derived fields are copied only for a non-empty
    dict body, which keeps today's values (mcpcallref010).
    """
    if interp is None or not body or not isinstance(body, dict):
        return "", [], []
    return (
        interp.self_reported_status,
        interp.dependency_summary,
        interp.details_summary,
    )


def _server_tier(ctx: AgentContext, key: str) -> McpTier:
    """Return the tier derived from the server's registered tools."""
    registry = ctx.services_required.runtime_tools
    return _tier_for_server(
        [
            str(t.agent_safety_tier)
            for t in (registry.all_tools() if registry is not None else [])
            if t.server_key == key
        ]
    )


def _log_probe_findings(
    key: str, dependencies: list[str], parse_failure_reason: str | None
) -> None:
    """Log dependency failures and parse failures of one probed server."""
    if dependencies:
        logger.warning(
            "MCP server '%s' has dependency failures: %s",
            key,
            ", ".join(dependencies),
        )
    if parse_failure_reason:
        logger.warning(
            "MCP server '%s' health parse failure: %s",
            key,
            parse_failure_reason,
        )


class McpStatusService:
    """Probe all configured MCP servers and collect their health statuses."""

    def __init__(self, ctx: AgentContext) -> None:
        """Initialize the MCP status service with the agent context."""
        self._ctx = ctx

    @staticmethod
    def pending_rows(records: tuple[PendingMcpRecord, ...]) -> list[McpPendingRow]:
        """Return the display rows for the pending MCP records passed in.

        The records are an argument and no lifecycle or probe state is read: a
        pending definition has no live process, so a pending row can neither be
        built from a probe nor rendered as one (REQ-008, AC-4).
        """
        return [
            McpPendingRow(
                server_key=record.server_key,
                change=record.change,
                field_paths=record.field_paths,
            )
            for record in records
        ]

    async def probe_all(self) -> list[McpProbeResult]:
        """Probe every configured MCP server and collect health statuses."""
        ctx = self._ctx
        results: list[McpProbeResult] = []
        for key, cfg in ctx.cfg.mcp.mcp_servers.items():
            effective_timeout = get_effective_health_timeout(cfg)
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(timeout=effective_timeout)
            ) as probe:
                result = await self._probe_single_server_with_interpretation(
                    probe, ctx, key, cfg, timeout_sec=effective_timeout
                )
                results.append(result)
        return results

    async def _probe_single_server_with_interpretation(
        self,
        probe: httpx.AsyncClient,
        ctx: AgentContext,
        key: str,
        cfg: McpServerConfig,
        *,
        timeout_sec: float | None = None,
    ) -> McpProbeResult:
        """Probe a single MCP server and return its status result with interpretation fields.

        `timeout_sec` is the server's effective `health_timeout` (REQ-001) passed through to the
        request; the client's own timeout applies when it is not supplied.
        """
        auth = bool(cfg.auth_token)
        tier = _server_tier(ctx, key)
        http_status = await self._get_http_status_with_interpretation(
            probe, cfg.url, cfg.auth_headers(), timeout_sec=timeout_sec
        )
        availability = http_status.availability
        sandbox_backend = http_status.sandbox
        restart_rec_http = http_status.restart_recommended
        op_action_http = http_status.operator_action_required
        parse_failure_reason = http_status.parse_failure_reason
        probe_result = http_status.probe_result
        interp = http_status.interpretation
        self_reported_status, dep_summary, detail_summary = _interpretation_fields(
            interp, probe_result.body
        )
        health = _resolve_health_state(ctx, key).value.upper()
        lifecycle = ctx.services_required.lifecycle
        lifecycle_state = lifecycle.get_transport_state(key).value
        snapshot = lifecycle.get_process_info(key)
        process = _lifecycle_fields(snapshot)
        # A retained record (exit not confirmed) names a live process: the row
        # shows its outcome and asks for operator action (REQ-009, AC-1).
        unconfirmed_state = lifecycle_state in (
            LifecycleState.EXIT_UNCONFIRMED.value,
            LifecycleState.SIGNAL_NOT_DELIVERED.value,
        )
        restart_recommended = (
            lifecycle_state == LifecycleState.FAILED.value or unconfirmed_state
        ) or restart_rec_http
        operator_action_required = op_action_http or unconfirmed_state
        reachable = probe_result.reachable if probe_result else False
        raw_body = probe_result.body if probe_result else {}
        # The row reports the derivation's code, never a composed reason (REQ-006, AC-5, AC-7).
        health_reason = _display_reason(raw_body)
        _log_probe_findings(key, dep_summary, parse_failure_reason)
        result = McpProbeResult(
            key=key,
            transport=cfg.transport,
            startup_mode=cfg.startup_mode,
            auth=auth,
            tier=tier,
            role=cfg.role or "",
            availability=availability,
            health=health,
            # REQ-005 (AC-1): the probe result is display data that reaches terminal
            # capture, so the endpoint is stored in its redacted form. The configured URL
            # itself is not mutated.
            endpoint=redact_url(cfg.url) if cfg.transport == TransportType.HTTP else "",
            sandbox_backend=sandbox_backend,
            managed=process.managed,
            pid=process.pid,
            pgid=process.pgid,
            running=process.running,
            last_exit_code=process.last_exit_code,
            lifecycle_state=lifecycle_state,
            restart_recommended=restart_recommended,
            operator_action_required=operator_action_required,
            last_shutdown_result=process.last_shutdown_result,
            health_reason=health_reason,
            reachable=reachable,
            body=raw_body,
            self_reported_status=self_reported_status,
            dependency_summary=dep_summary,
            details_summary=detail_summary,
            parse_failure_reason=parse_failure_reason,
            static_visibility=not cfg.is_disabled,
            interpretation=interp,
        )
        return result

    async def _get_http_status_with_interpretation(
        self,
        probe: httpx.AsyncClient,
        url: str,
        headers: dict[str, str] | None = None,
        *,
        timeout_sec: float | None = None,
    ) -> _HttpHealthStatus:
        """Probe the MCP server health endpoint and return availability with interpretation.

        `timeout_sec` is the server's effective `health_timeout` (REQ-001); the client's own
        timeout applies when it is not supplied.

        Returns an `_HttpHealthStatus`: availability, sandbox, restart_rec, op_action,
        parse_failure_reason, interpretation and the raw probe_result. The interpretation
        runs once per probed body, including an empty one, so the formatter never
        re-interprets (mcpcallref010 REQ-002).
        """
        if not url:
            return _HttpHealthStatus(
                availability=McpAvailability.NO_URL,
                sandbox="",
                restart_recommended=False,
                operator_action_required=False,
                parse_failure_reason=None,
                interpretation=None,
                probe_result=McpHealthProbeResult(
                    reachable=False,
                    status_code=None,
                    restart_recommended=False,
                    operator_action_required=False,
                    body={},
                ),
            )
        probe_result = await _probe_mcp_health_detail(
            probe, url, headers, timeout_sec=timeout_sec
        )
        sandbox = ""
        interpretation: HealthInterpretation | None = None
        # any interpretation error leaves the status row without health details
        with contextlib.suppress(Exception):
            interpretation = interpret_health_body(probe_result.body)
        if probe_result.body and isinstance(probe_result.body, dict):
            details = probe_result.body.get("details", {})
            if isinstance(details, dict):
                sb = details.get("sandbox_backend", "")
                if sb:
                    sandbox = str(sb)
        parse_failure_reason: str | None = None
        if probe_result.parse_failed:
            parse_failure_reason = probe_result.parse_error
        elif not probe_result.reachable or probe_result.status_code is None:
            return _HttpHealthStatus(
                availability=McpAvailability.FAIL,
                sandbox=sandbox,
                restart_recommended=False,
                operator_action_required=False,
                parse_failure_reason=parse_failure_reason,
                interpretation=interpretation,
                probe_result=probe_result,
            )
        if probe_result.status_code == HTTPStatus.OK:
            return _HttpHealthStatus(
                availability=McpAvailability.OK,
                sandbox=sandbox,
                restart_recommended=probe_result.restart_recommended,
                operator_action_required=probe_result.operator_action_required,
                parse_failure_reason=parse_failure_reason,
                interpretation=interpretation,
                probe_result=probe_result,
            )
        return _HttpHealthStatus(
            availability=McpAvailability.HTTP_ERROR,
            sandbox=sandbox,
            restart_recommended=probe_result.restart_recommended,
            operator_action_required=probe_result.operator_action_required,
            parse_failure_reason=parse_failure_reason,
            interpretation=interpretation,
            probe_result=probe_result,
        )


def _tier_for_server(declared_tiers: list[str]) -> McpTier:
    """Return the highest-risk McpTier from each tool's declared agent_safety_tier.

    Agentcfg003 REQ-004 (AC-04): the tiers come from the registered RuntimeTool
    entries their producers declared, not from a configuration map.
    Raises McpProbeError for unknown tier strings.
    Falls back to READ_ONLY when the server has no registered tools.
    """
    best = McpTier.READ_ONLY
    for raw in declared_tiers:
        try:
            tier = McpTier(raw)
        except ValueError as e:
            raise McpProbeError(f"Unknown declared tier {raw!r}") from e
        if _TIER_PRIORITY.get(tier, 0) > _TIER_PRIORITY.get(best, 0):
            best = tier
    return best
