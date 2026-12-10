#!/usr/bin/env python3
"""scripts/shared/tool_routing_validation.py — MCP tool routing drift validation against live responses.

This module's use of the static ToolRegistry as drift-detection input is a formalized,
current architectural decision — see ADR-003 Decision Detail #15 / INV-04
(docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shared.runtime_tool_registry import RuntimeToolRegistry
    from shared.tool_registry import ToolRegistry

CHECK_ROUTING_OWNERSHIP = "routing_ownership"
CHECK_SAFETY_TIER_DRIFT = "safety_tier_drift"
CHECK_UNKNOWN_SAFETY_TIER_DRIFT = "unknown_safety_tier_drift"

REASON_LIVE_DATA_ABSENT = "live_data_absent"
REASON_DISCOVERY_NOT_RUN = "discovery_not_run"
_SKIPPED_REASONS = frozenset({REASON_LIVE_DATA_ABSENT, REASON_DISCOVERY_NOT_RUN})


class RoutingCheckStatus(StrEnum):
    """Closed three-state outcome of one typed routing verification check."""

    PASSED = "passed"
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass(frozen=True)
class RoutingCheckOutcome:
    """One construction-checked verification outcome for a routing drift check.

    A ``skipped`` outcome names a reason from the closed skipped-reason set, a
    ``passed`` outcome means the comparison actually ran and found nothing, and
    a ``failed`` outcome carries the drift findings. The outcome names the check
    id and never a supplied value.

    Raises:
        ValueError: a construction contradicts the state's invariant. The
            message names the check id and the violated rule, never a value.
    """

    check: str
    status: RoutingCheckStatus
    reason: str | None = None
    findings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Fail closed at construction rather than at consumption."""
        if self.status is RoutingCheckStatus.SKIPPED:
            if self.reason not in _SKIPPED_REASONS:
                raise ValueError(
                    f"check {self.check}: skipped requires a reason from the closed set"
                )
            return
        if self.status is RoutingCheckStatus.PASSED:
            if self.reason is not None or self.findings:
                raise ValueError(
                    f"check {self.check}: passed cannot carry a reason or findings"
                )
            return
        if self.status is RoutingCheckStatus.FAILED:
            if not self.findings:
                raise ValueError(
                    f"check {self.check}: failed requires at least one finding"
                )
            return
        raise ValueError(
            f"check {self.check}: status must be a RoutingCheckStatus member"
        )


def _resolve_registry(registry: ToolRegistry | None) -> ToolRegistry:
    """Return `registry`, or the default singleton registry when `registry` is None."""
    if registry is None:
        from shared.tool_registry import get_registry

        return get_registry()
    return registry


def validate_routing_against_live(
    registry: ToolRegistry | None = None,
    live_tool_lists: dict[str, list[str]] | None = None,
) -> dict[str, list[str]]:
    """Validate that live /v1/tools responses match the registry.

    Returns {server_key: [mismatch_messages]} for servers with mismatches.
    Empty dict means no drift detected.
    """
    registry = _resolve_registry(registry)
    if live_tool_lists is None:
        return {}

    drift: dict[str, list[str]] = {}
    for server_key, tool_names in live_tool_lists.items():
        mismatches = registry.validate_live_tools_match(server_key, tool_names)
        if mismatches:
            drift[server_key] = mismatches

    return drift


def check_tool_safety_tiers(
    registry: ToolRegistry | None = None,
    runtime_registry: RuntimeToolRegistry | None = None,
) -> list[str]:
    """Return drift findings for reference-seed tools with no declared safety tier.

    Compares the reference seed registry with the live `RuntimeToolRegistry`:
    every live entry carries the `agent_safety_tier` its producer declared (the
    strict builder rejects an undeclared tier), so a seed tool with no live
    entry has no declared tier and is reported as drift. The result is a drift
    finding only — no caller may use it to classify a tool (agentcfg003: tiers
    are declared values, not configuration-derived ones).

    Returns an empty list when no runtime registry is available (nothing has
    been declared yet, so there is nothing to compare).
    """
    if runtime_registry is None or not runtime_registry.all_tools():
        return []
    registry = _resolve_registry(registry)
    declared = {tool.name for tool in runtime_registry.all_tools()}
    missing = [t for t in sorted(registry.get_all_tool_names()) if t not in declared]
    return [
        f"Tool {t!r} registered in ToolRegistry but missing from declared safety tiers"
        for t in missing
    ]


def check_unknown_tool_safety_tiers(
    registry: ToolRegistry | None = None,
    runtime_registry: RuntimeToolRegistry | None = None,
) -> list[str]:
    """Return declared live tools that are absent from the reference seed registry.

    The mirror of `check_tool_safety_tiers()`: a live declared entry naming a
    tool the reference data does not seed is stale or newly added reference
    data, and is reported as a drift finding — never as a classification.
    Returns an empty list when no runtime registry is available.
    """
    if runtime_registry is None or not runtime_registry.all_tools():
        return []
    registry = _resolve_registry(registry)
    known = registry.get_all_tool_names()
    return sorted(
        tool.name for tool in runtime_registry.all_tools() if tool.name not in known
    )


def verify_routing_against_live(
    registry: ToolRegistry | None = None,
    live_tool_lists: dict[str, list[str]] | None = None,
) -> RoutingCheckOutcome:
    """Typed entry point for `validate_routing_against_live()`.

    Reports `skipped` with `live_data_absent` when no live tool lists are
    supplied, `failed` with the drift findings when the comparison finds
    drift, and `passed` only when the comparison actually ran clean.
    """
    if live_tool_lists is None:
        return RoutingCheckOutcome(
            check=CHECK_ROUTING_OWNERSHIP,
            status=RoutingCheckStatus.SKIPPED,
            reason=REASON_LIVE_DATA_ABSENT,
        )
    drift = validate_routing_against_live(registry, live_tool_lists)
    if drift:
        findings = tuple(
            f"{server_key}: {message}"
            for server_key, messages in drift.items()
            for message in messages
        )
        return RoutingCheckOutcome(
            check=CHECK_ROUTING_OWNERSHIP,
            status=RoutingCheckStatus.FAILED,
            findings=findings,
        )
    return RoutingCheckOutcome(
        check=CHECK_ROUTING_OWNERSHIP,
        status=RoutingCheckStatus.PASSED,
    )


def verify_tool_safety_tiers(
    registry: ToolRegistry | None = None,
    runtime_registry: RuntimeToolRegistry | None = None,
) -> RoutingCheckOutcome:
    """Typed entry point for `check_tool_safety_tiers()`.

    Reports `skipped` with `discovery_not_run` when no runtime registry is
    available, so a check that could not run is never reported as `passed`.
    """
    if runtime_registry is None or not runtime_registry.all_tools():
        return RoutingCheckOutcome(
            check=CHECK_SAFETY_TIER_DRIFT,
            status=RoutingCheckStatus.SKIPPED,
            reason=REASON_DISCOVERY_NOT_RUN,
        )
    findings = tuple(check_tool_safety_tiers(registry, runtime_registry))
    if findings:
        return RoutingCheckOutcome(
            check=CHECK_SAFETY_TIER_DRIFT,
            status=RoutingCheckStatus.FAILED,
            findings=findings,
        )
    return RoutingCheckOutcome(
        check=CHECK_SAFETY_TIER_DRIFT,
        status=RoutingCheckStatus.PASSED,
    )


def verify_unknown_tool_safety_tiers(
    registry: ToolRegistry | None = None,
    runtime_registry: RuntimeToolRegistry | None = None,
) -> RoutingCheckOutcome:
    """Typed entry point for `check_unknown_tool_safety_tiers()`.

    Reports `skipped` with `discovery_not_run` when no runtime registry is
    available, so a check that could not run is never reported as `passed`.
    """
    if runtime_registry is None or not runtime_registry.all_tools():
        return RoutingCheckOutcome(
            check=CHECK_UNKNOWN_SAFETY_TIER_DRIFT,
            status=RoutingCheckStatus.SKIPPED,
            reason=REASON_DISCOVERY_NOT_RUN,
        )
    findings = tuple(check_unknown_tool_safety_tiers(registry, runtime_registry))
    if findings:
        return RoutingCheckOutcome(
            check=CHECK_UNKNOWN_SAFETY_TIER_DRIFT,
            status=RoutingCheckStatus.FAILED,
            findings=findings,
        )
    return RoutingCheckOutcome(
        check=CHECK_UNKNOWN_SAFETY_TIER_DRIFT,
        status=RoutingCheckStatus.PASSED,
    )
