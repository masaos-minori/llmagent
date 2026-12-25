#!/usr/bin/env python3
"""scripts/mcp_servers/health_response.py — Common health response builder for MCP servers.

All MCP servers share the same /health endpoint JSON structure; this module
eliminates duplication of the JSONResponse payload construction.

The producer-side mapping from a shared capacity level to the contract's capability state and
reason code lives here too, because every server composes its body through this builder (REQ-007).

Usage:
    from mcp_servers.health_response import make_health_response

    @app.get("/health")
    async def health() -> JSONResponse:
        deps = _check_my_deps()
        details = {"service": "my-mcp"}
        return make_health_response(deps, details, security=_security_posture)
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from fastapi.responses import JSONResponse
from shared.capacity_metrics import CapacityLevel
from shared.mcp_dedup import collect_dedup_metrics
from shared.mcp_health_contract import (
    CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_OK,
    CAPABILITY_STATE_UNAVAILABLE,
    HEALTH_FIELD_AUDIT_AVAILABILITY,
    HEALTH_REASON_CAPACITY_CRITICAL,
    HEALTH_SCHEMA_VERSION,
    PREREQUISITE_STATE_BY_STATUS,
    CapabilityState,
    CapabilityStateName,
    derive_readiness,
    parse_health_body,
)
from shared.security.posture_contract import SecurityPosture
from shared.security.result_dto import SecurityCheckResult, SecurityCheckStatus

logger = logging.getLogger(__name__)

HEALTH_STATUS_OK = "ok"
HEALTH_STATUS_DEGRADED = "degraded"

# A prerequisite status of `not_applicable` has no member in the capability vocabulary, so an
# unprovable prerequisite writes no entry, which matches the derivation counting it neither proven
# nor degraded (decision recorded 2026-12-09). The status-to-state mapping itself is the contract's,
# so the builder renders the same mapping the consumers read.


def capability_state_for_level(level: CapacityLevel | None) -> CapabilityState:
    """Map one shared capacity level to the capability state and reason code (REQ-007, AC-3).

    The two axes stay separate, as the contract defines them: `critical` reports `degraded` and
    names why through the contract's capacity code, `warning` reports `degraded` with no code
    because the closed vocabulary has one capacity code and it names the critical condition, and
    `ok` or a `None` level reports `ok` with no code, which is how an unconfigured or unmeasured
    metric stays unreported. The store remains serviceable at critical, because the safe reads stay
    available (AC-4), so `degraded` is the state that describes it, not `unavailable`. The mapping
    decides nothing else: readiness is the consumer's decision, and this module only reports.

    The producer calls this before passing the capability map, because the builder's arguments are
    the contract shape and gain no capacity key.
    """
    if level is CapacityLevel.CRITICAL:
        return CapabilityState(
            CAPABILITY_STATE_DEGRADED, HEALTH_REASON_CAPACITY_CRITICAL
        )
    if level is CapacityLevel.WARNING:
        return CapabilityState(CAPABILITY_STATE_DEGRADED)
    return CapabilityState(CAPABILITY_STATE_OK)


def audit_availability_state() -> CapabilityStateName:
    """Report the audit capability from the client bound at the call boundary (REQ-010, AC-10).

    The client is the single source of the state; this module maps that state to the contract's
    capability names and decides nothing about thresholds. The mapping is three-way plus the
    unreachable case: a bound, reachable client reports `ok` as `ok` and `warning` as
    `degraded`; `critical` reports `unavailable`, because that state means new side-effecting
    operations are refused even though the store may still serve an append, and that is the state
    the Agent reads to drop side-effecting tools. A client that reports no state reports `ok`, the
    state a Writer that answers without the field has always reported, and an unbound or
    unreachable client reports `unavailable`, the fail-closed reading AC-5 keeps.

    The state names are the shared `CapacityLevel` members, so a mistyped name fails at import. Only
    a state name is returned here: no reason code can be attached to the audit field, since the
    closed vocabulary's capacity code names the store-level condition of the capability block, not
    this field.

    The boundary import is function-local, as in `dedup_health_details()`, so module import order
    stays as it is.
    """
    from mcp_servers import dispatch

    client = dispatch.audit_client()
    if client is None or not client.is_available():
        return CAPABILITY_STATE_UNAVAILABLE
    state = client.capacity_state()
    if state == CapacityLevel.WARNING:
        return CAPABILITY_STATE_DEGRADED
    if state == CapacityLevel.CRITICAL:
        return CAPABILITY_STATE_UNAVAILABLE
    return CAPABILITY_STATE_OK


@dataclass(frozen=True)
class _HealthResponseSpec:
    """Validated inputs of one /health response; the three checks fail closed here."""

    deps: dict[str, str]
    details: dict[str, object] | None = None
    security: SecurityPosture | None = None
    capabilities: Mapping[str, CapabilityState] | None = None
    degraded_reasons: Sequence[str] | None = None
    prerequisites: Mapping[str, SecurityCheckResult] | None = None
    counts: Mapping[str, int] | None = None
    declared_capabilities: Sequence[str] | None = None

    def __post_init__(self) -> None:
        """Run the three interaction checks verbatim at the construction boundary."""
        declared = self.declared_capabilities
        if declared is not None:
            for name in declared:
                if not isinstance(name, str) or not name:
                    raise ValueError(
                        f"declared_capabilities: {name!r} is not a non-empty str"
                    )
            if self.prerequisites is None:
                raise ValueError(
                    "declared_capabilities is only accepted alongside prerequisites: a body "
                    "without prerequisites publishes its names through capabilities"
                )
            collision = sorted(set(declared) & set(self.prerequisites))
            if collision:
                raise ValueError(
                    "declared_capabilities: "
                    f"{', '.join(collision)} is a prerequisite name, not a declared one"
                )


def _build_health_response(spec: _HealthResponseSpec) -> JSONResponse:
    """Assemble the /health JSONResponse from a validated spec (derivation and payload)."""

    deps = spec.deps
    details = spec.details
    security = spec.security
    capabilities = spec.capabilities
    degraded_reasons = spec.degraded_reasons
    prerequisites = spec.prerequisites
    counts = spec.counts
    declared_capabilities = spec.declared_capabilities
    if prerequisites is not None:
        derivation = derive_readiness(prerequisites, counts)
        ready = (
            len(deps) == 0
            and (security is None or security.validated)
            and derivation.state == CAPABILITY_STATE_OK
        )
        entries: dict[str, CapabilityState] = {
            name: CapabilityState(
                PREREQUISITE_STATE_BY_STATUS[result.status],
                None if result.status is SecurityCheckStatus.OK else result.reason_code,
            )
            for name, result in sorted(prerequisites.items())
            if result.status in PREREQUISITE_STATE_BY_STATUS
        }
        if declared_capabilities is not None:
            # A declared name carries the state and reason this same derivation produced (D2):
            # no second predicate, and the code is the derivation's first, which is its own
            # name-ordered degraded reason.
            declared_state = CapabilityState(
                derivation.state,
                derivation.codes[0]
                if derivation.state != CAPABILITY_STATE_OK
                else None,
            )
            for name in declared_capabilities:
                entries[name] = declared_state
        reported: Mapping[str, CapabilityState] | None = entries
        reason_codes: Sequence[str] = derivation.codes
    else:
        derivation = None
        ready = len(deps) == 0 and (security is None or security.validated)
        reported = capabilities
        reason_codes = degraded_reasons or ()
    status = HEALTH_STATUS_OK if ready else HEALTH_STATUS_DEGRADED
    status_code = 200 if ready else 503
    payload: dict[str, object] = {
        "status": status,
        "ready": ready,
        "liveness": True,
        "restart_recommended": False,
        "operator_action_required": not ready,
        "dependencies": deps,
        "details": details or {},
    }
    # The audit-availability field is reported from the client state, never decided here
    # (REQ-010, AC-10). It is written for a legacy body too: the Agent gate reads availability,
    # so a state the producer can observe must not be left to the parser's default.
    availability = audit_availability_state()
    if security is not None:
        payload["security"] = security.to_dict()
    if reported is not None:
        # The new fields are written through the contract parser, so the shape this producer
        # emits is the shape the Agent reads and an out-of-vocabulary value fails here rather
        # than at comparison time. Every existing key above is left as it is (REQ-004).
        block = {
            name: {"state": state.state, "reason_code": state.reason_code}
            for name, state in reported.items()
        }
        report = parse_health_body(
            {
                "health_schema_version": HEALTH_SCHEMA_VERSION,
                "degraded_reasons": list(reason_codes),
                "capabilities": block,
                HEALTH_FIELD_AUDIT_AVAILABILITY: availability,
            }
        )
        payload["health_schema_version"] = report.health_schema_version
        payload["degraded_reasons"] = list(report.degraded_reasons)
        payload["capabilities"] = {
            name: {"state": state.state, "reason_code": state.reason_code}
            for name, state in report.capabilities.items()
        }
        if derivation is not None:
            # Counts are numbers only, never a path or a username (AC-5). The derivation already
            # refused any count outside its rule, so the payload carries the result as it is.
            payload["counts"] = dict(derivation.counts)
        payload[HEALTH_FIELD_AUDIT_AVAILABILITY] = report.audit_availability
    else:
        payload[HEALTH_FIELD_AUDIT_AVAILABILITY] = availability
    return JSONResponse(payload, status_code=status_code)


def make_health_response(
    deps: dict[str, str],
    details: dict[str, object] | None = None,
    security: SecurityPosture | None = None,
    capabilities: Mapping[str, CapabilityState] | None = None,
    degraded_reasons: Sequence[str] | None = None,
    prerequisites: Mapping[str, SecurityCheckResult] | None = None,
    counts: Mapping[str, int] | None = None,
    *,
    declared_capabilities: Sequence[str] | None = None,
) -> JSONResponse:
    """Build a standard MCP /health JSONResponse.

    Args:
        deps: Dependency status dict; empty means healthy, non-empty means degraded.
        details: Optional extra detail fields included in the response body.
        security: Optional Security Posture the server produced at startup. When supplied, ready
            requires its validated flag and the body carries a security block; when omitted the
            security key is absent, which is how an un-migrated server stays unchanged.
        capabilities: Optional capability name to contract state map. When supplied the body
            carries the version-1 capability block; when omitted no new key is written, so the
            body stays a legacy body the Agent reads through the contract's legacy branch (D-6).
        degraded_reasons: Optional reason codes from the contract's closed vocabulary. Read only
            alongside `capabilities`: a legacy body has no reason field.
        prerequisites: Optional prerequisite name to check result map supplied by the handler.
            When supplied, readiness is the state `derive_readiness()` returns for it and the
            capability entries are rendered from it, so the builder computes no predicate of its
            own (AC-6); when omitted the existing predicate stays, which is how a handler that
            passes no prerequisites is unaffected (decision recorded 2026-12-09).
        counts: Optional per-prerequisite counts. The derivation adds `prerequisites_proven` and
            the payload carries the counts as numbers next to `degraded_reasons` (AC-5).
        declared_capabilities: Optional capability names the handler's catalog declares, supplied
            alongside `prerequisites`. A declared name gains the state and reason the same
            `derive_readiness()` call produced, appended after the sorted prerequisite entries, so
            the body proves the names the catalog entry lists (see the capability-naming convention
            in docs/22_mcp/mcp_08_tool_capability_naming_convention.md).

    Returns:
        A JSONResponse with status 200 (healthy) or 503 (degraded).

    Raises:
        ValueError: A capability state or a reason code is outside the contract vocabulary, a
            prerequisite name, value, or count is not as `derive_readiness()` defines it, a
            declared name is not a non-empty str, a declared name collides with a prerequisite
            key, or declared names are supplied on a body that carries no prerequisites.
    """
    spec = _HealthResponseSpec(
        deps=deps,
        details=details,
        security=security,
        capabilities=capabilities,
        degraded_reasons=degraded_reasons,
        prerequisites=prerequisites,
        counts=counts,
        declared_capabilities=declared_capabilities,
    )
    return _build_health_response(spec)


def dedup_health_details() -> dict[str, object]:
    """Build the `details.dedup` block for a server's health response (REQ-004).

    The store and config come from the dispatcher module's `dedup_store_and_config()` accessor,
    read at call time so no module-level name can capture `None` at import time. The dispatcher
    import is function-local so module import order stays as it is.

    Returns:
        `{"dedup": <metrics payload>}`, or `{}` when there is no store, no config, or the read
        cannot complete. Degradation is silent by design, mirroring `_purge_once`: `/health` never
        fails because the store is busy or broken, and a reported status never gates behaviour (D-6).
        The dict returned is new, so the `details` dict a caller passes to `make_health_response`
        is never mutated and each server's `service` key stays as it is.
    """
    from mcp_servers import dispatch

    store, config = dispatch.dedup_store_and_config()
    if store is None or config is None:
        return {}
    try:
        return {"dedup": collect_dedup_metrics(store, config)}
    except (sqlite3.Error, OSError) as exc:
        logger.warning("dedup metrics read failed, no dedup block reported: %s", exc)
        return {}
