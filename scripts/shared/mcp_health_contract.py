#!/usr/bin/env python3
"""scripts/shared/mcp_health_contract.py — Shared MCP `/health` body contract.

One definition of the health body shape for both sides of the contract: the MCP
servers produce it and the Agent parses it. `shared` is the only layer both may
import (import-linter contract "mcp_servers must not import from agent"), so this
module stays a pure data/vocabulary leaf: no I/O, no logging, no imports from
`agent` or `mcp_servers`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from shared.mcp_health import (
    HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
    HEALTH_REASON_SERVER_UNAVAILABLE,
)
from shared.security.result_dto import (
    REASON_CAPABILITY_UNAVAILABLE,
    REASON_CAPACITY_CRITICAL,
    REASON_CONFIG_INVALID,
    REASON_CONFIG_MISSING,
    REASON_CONTRACT_COVERAGE_GAP,
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CONTRACT_VERSION_UNSUPPORTED,
    REASON_CWD_NOT_VALIDATED,
    REASON_CWD_POLICY_MISMATCH,
    REASON_DUPLICATE_BASENAME,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_IDENTITY_UNAVAILABLE,
    REASON_LIMITS_NOT_APPLIABLE,
    REASON_NOT_APPLICABLE,
    REASON_OK,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_READINESS_SCOPE_MISMATCH,
    REASON_SANDBOX_BACKEND_MISSING,
    REASON_SANDBOX_BACKEND_UNSUPPORTED,
    REASON_SANDBOX_OPTION_UNSUPPORTED,
    REASON_SANDBOX_VERSION_BELOW_POLICY,
    REASON_SYMLINK_ESCAPE,
    SECURITY_REASON_CODES,
    SecurityCheckResult,
    SecurityCheckStatus,
)

__all__ = [
    "AUDIT_AVAILABILITY_DEFAULT",
    "CAPABILITY_STATE_BY_NAME",
    "CAPABILITY_STATE_DEGRADED",
    "CAPABILITY_STATE_OK",
    "CAPABILITY_STATE_UNAVAILABLE",
    "CapabilityState",
    "CapabilityStateName",
    "HEALTH_DEGRADED_REASON_CODES",
    "HEALTH_FIELD_AUDIT_AVAILABILITY",
    "HEALTH_FIELD_COUNTS",
    "HEALTH_REASON_CAPACITY_CRITICAL",
    "HEALTH_REASON_CONFIG_MISSING",
    "HEALTH_REASON_SERVER_UNAVAILABLE",
    "HEALTH_SCHEMA_VERSION",
    "HealthReport",
    "LEGACY_HEALTH_SCHEMA_VERSION",
    "PREREQUISITE_NAME_BY_CHECK_ID",
    "PREREQUISITE_REASON_CODES",
    "PREREQUISITE_RULE_REASON_CODES",
    "PREREQUISITE_STATE_BY_STATUS",
    "PREREQUISITE_STATUS_BY_STATE",
    "PREREQUISITE_STATUS_ORDER",
    "READINESS_COUNT_PROVEN",
    "READINESS_PREREQUISITE_NAMES",
    "ReadinessDerivation",
    "derive_readiness",
    "parse_health_body",
    "prerequisite_result",
    "prerequisites_by_name",
    "prerequisites_from_report",
    "readiness_from_report",
    "result_from_capability_state",
]

# Version 1 is the current contract. A body with no capability block parses as a
# legacy report, reported as version 0.
HEALTH_SCHEMA_VERSION = 1
LEGACY_HEALTH_SCHEMA_VERSION = 0

# Closed degraded reason-code vocabulary, documented in
# docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md. Every code here is the canonical
# constant owned by shared.security.result_dto: `config_missing` and the three availability-hint
# codes are referenced through their owners, and the availability-hint strings are referenced from
# shared.mcp_health, which references result_dto (decision recorded 2026-12-09). Referencing the
# constants here makes a mistyped name fail at import, not at comparison.
HEALTH_REASON_CONFIG_MISSING = REASON_CONFIG_MISSING
HEALTH_REASON_CAPACITY_CRITICAL = REASON_CAPACITY_CRITICAL

# Static-prerequisite codes (shellmcp005) are owned by scripts/shared/security/result_dto.py
# and referenced here, never redefined. `static_prerequisite_denied` is deliberately absent:
# REQ-007 reports a bind refusal as a posture failure, so a code the startup gate owns cannot
# travel through the health path.
# The codes the prerequisite rules themselves emit are shellmcp001's, and a prerequisite result
# carries the code its owning rule decided. Decision recorded 2026-12-09: those codes are members
# too, because `derive_readiness()` reports the derivation's codes unchanged and AC-8 requires the
# four readers to report the same code for the same state; a code the derivation can report must be
# a member, otherwise the parser refuses it at read time. These are the codes the prerequisite-
# mapped ids can emit: `server.sandbox_binary` resolves through the path-boundary, symlink, and
# duplicate-basename rules, and the other mapped ids through the rules named here. A code a rule
# that is not a prerequisite emits stays out (`server.path_composition`, `server.command_allowlist`).
PREREQUISITE_RULE_REASON_CODES: frozenset[str] = frozenset(
    {
        REASON_CONFIG_INVALID,
        REASON_CONTRACT_ENTRY_MISSING,
        REASON_CWD_NOT_VALIDATED,
        REASON_DUPLICATE_BASENAME,
        REASON_IDENTITY_NOT_APPLIED,
        REASON_PATH_OUT_OF_BOUNDARY,
        REASON_SANDBOX_BACKEND_MISSING,
        REASON_SANDBOX_BACKEND_UNSUPPORTED,
        REASON_SYMLINK_ESCAPE,
    }
)

PREREQUISITE_REASON_CODES: frozenset[str] = frozenset(
    {
        REASON_CONTRACT_VERSION_UNSUPPORTED,
        REASON_SANDBOX_OPTION_UNSUPPORTED,
        REASON_SANDBOX_VERSION_BELOW_POLICY,
        REASON_CAPABILITY_UNAVAILABLE,
        REASON_CWD_POLICY_MISMATCH,
        REASON_CONTRACT_COVERAGE_GAP,
        REASON_IDENTITY_UNAVAILABLE,
        REASON_LIMITS_NOT_APPLIABLE,
        REASON_READINESS_SCOPE_MISMATCH,
    }
)

HEALTH_DEGRADED_REASON_CODES: frozenset[str] = frozenset(
    {
        HEALTH_REASON_CONFIG_MISSING,
        HEALTH_REASON_SERVER_UNAVAILABLE,
        HEALTH_REASON_HALF_OPEN_TRIAL_IN_PROGRESS,
        HEALTH_REASON_CAPACITY_CRITICAL,
        *PREREQUISITE_REASON_CODES,
        *PREREQUISITE_RULE_REASON_CODES,
    }
)

# Closed capability-state vocabulary.
CapabilityStateName = Literal["ok", "degraded", "unavailable"]
CAPABILITY_STATE_OK: CapabilityStateName = "ok"
CAPABILITY_STATE_DEGRADED: CapabilityStateName = "degraded"
CAPABILITY_STATE_UNAVAILABLE: CapabilityStateName = "unavailable"

# The lookup keeps the Literal values resolvable from a parsed string without a cast.
CAPABILITY_STATE_BY_NAME: dict[str, CapabilityStateName] = {
    CAPABILITY_STATE_OK: CAPABILITY_STATE_OK,
    CAPABILITY_STATE_DEGRADED: CAPABILITY_STATE_DEGRADED,
    CAPABILITY_STATE_UNAVAILABLE: CAPABILITY_STATE_UNAVAILABLE,
}

# The audit-availability field (REQ-010): one contract field, not a per-server field, so
# availability reaches the Agent through the contract and every reader reads the same
# source. The field name is the health-contract owner's decision, recorded 2026-12-04 for
# Plan auditsql003 row 4 and stated in
# docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md (Plan row 61).
# A body that omits the field parses as `unavailable`: the unavailable state is always
# represented, never omitted (fail-closed).
HEALTH_FIELD_AUDIT_AVAILABILITY = "audit_availability"
AUDIT_AVAILABILITY_DEFAULT: CapabilityStateName = CAPABILITY_STATE_UNAVAILABLE
HEALTH_FIELD_COUNTS = "counts"

# The static prerequisites the single derivation reads (REQ-005). One name per readiness
# state, so `/health`, tool availability, the status display, and dispatch report the same
# state for the same prerequisite. Names only: no path, user name, or binary location is
# part of the vocabulary (AC-5).
READINESS_PREREQUISITE_NAMES: frozenset[str] = frozenset(
    {
        "sandbox_contract",
        "executable_resolution",
        "cwd_policy",
        "command_contract_coverage",
        "execution_identity",
        "resource_limits",
        "dedup_readiness",
        "audit_writer_readiness",
    }
)

# The count the derivation always carries. The other entries are the per-prerequisite counts
# the caller supplies, for example the number of command-contract entries covered.
READINESS_COUNT_PROVEN = "prerequisites_proven"

# The prerequisite each published check id reports. Decision recorded 2026-12-09: producers
# supply results by check id and the derivation reads them by prerequisite name, so the mapping
# is defined once in this file instead of in each producer. The ids are the names
# `scripts/shared/security/posture_contract.py` publishes (plan row 3), referenced as names only.
# `server.sandbox_binary` is the executable-resolution id, and the four contract ids all report
# `sandbox_contract`, which is why the grouping rule below keeps the most severe status.
PREREQUISITE_NAME_BY_CHECK_ID: Mapping[str, str] = {
    "server.sandbox_binary": "executable_resolution",
    "server.sandbox_contract": "sandbox_contract",
    "server.sandbox_option_support": "sandbox_contract",
    "server.sandbox_version_policy": "sandbox_contract",
    "server.capability_support": "sandbox_contract",
    "server.cwd_policy": "cwd_policy",
    "server.allowlist_contract_coverage": "command_contract_coverage",
    "server.execution_identity": "execution_identity",
    "server.resource_limits": "resource_limits",
}

# The severity order the grouping uses, so several ids reporting one prerequisite produce one
# result (decision recorded 2026-12-09).
PREREQUISITE_STATUS_ORDER: tuple[SecurityCheckStatus, ...] = (
    SecurityCheckStatus.FAILED,
    SecurityCheckStatus.WARNING,
    SecurityCheckStatus.NOT_APPLICABLE,
    SecurityCheckStatus.OK,
)

# The render mapping from a check status to the capability state the block reports for one
# prerequisite (plan row 8). Decision recorded 2026-12-09: the mapping is the contract's, so the
# builder and the consumers read the same one. `not_applicable` has no member in the capability
# vocabulary, so an unprovable prerequisite writes no entry, which matches the derivation counting
# it neither proven nor degraded.
PREREQUISITE_STATE_BY_STATUS: dict[SecurityCheckStatus, CapabilityStateName] = {
    SecurityCheckStatus.OK: CAPABILITY_STATE_OK,
    SecurityCheckStatus.WARNING: CAPABILITY_STATE_DEGRADED,
    SecurityCheckStatus.FAILED: CAPABILITY_STATE_UNAVAILABLE,
}

# The same mapping read the other way, so a parsed capability entry becomes a prerequisite result.
PREREQUISITE_STATUS_BY_STATE: dict[CapabilityStateName, SecurityCheckStatus] = {
    CAPABILITY_STATE_OK: SecurityCheckStatus.OK,
    CAPABILITY_STATE_DEGRADED: SecurityCheckStatus.WARNING,
    CAPABILITY_STATE_UNAVAILABLE: SecurityCheckStatus.FAILED,
}


@dataclass(frozen=True)
class CapabilityState:
    """One capability's reported state plus its optional reason code."""

    state: CapabilityStateName
    reason_code: str | None = None


@dataclass(frozen=True)
class HealthReport:
    """Parsed `/health` body. `capabilities` is read-only (the parser returns a proxy)."""

    health_schema_version: int
    liveness: bool
    ready: bool
    degraded_reasons: tuple[str, ...]
    capabilities: Mapping[str, CapabilityState]
    audit_availability: CapabilityStateName = AUDIT_AVAILABILITY_DEFAULT
    counts: Mapping[str, int] = MappingProxyType({})

    @property
    def is_legacy(self) -> bool:
        """True when the body carries no capability block (D-6 legacy rule)."""
        return not self.capabilities


@dataclass(frozen=True)
class ReadinessDerivation:
    """The single readiness result: state, codes, and counts. A consumer cannot recompute a field."""

    state: CapabilityStateName
    codes: tuple[str, ...]
    counts: Mapping[str, int]
    statuses: Mapping[str, SecurityCheckStatus] = MappingProxyType({})

    def proven(self, name: str | None) -> bool:
        """Whether the derivation proves one prerequisite or the declared required capability.

        Decision recorded 2026-12-09 (plan row 2): the derivation carries the state it decided for
        each name it read, so a reader that must prove one named capability reads this instead of
        comparing states itself. `name` is None when the server declares no required capability,
        which is the aggregate state; an entry the derivation did not read is not proof.
        """
        if name is None:
            return self.state == CAPABILITY_STATE_OK
        return self.statuses.get(name) is SecurityCheckStatus.OK


def prerequisites_by_name(
    results: Sequence[SecurityCheckResult],
) -> Mapping[str, SecurityCheckResult]:
    """Group producer results by the prerequisite name each check id reports.

    Decision recorded 2026-12-09: several published ids can report one prerequisite, so the grouped
    result is the most severe status among them (`PREREQUISITE_STATUS_ORDER`). An id with no
    prerequisite name is left out, because the derivation reads prerequisites only, and a rule the
    derivation does not read stays reported by the rule that owns it.

    Args:
        results: the check results a producer validated.

    Returns:
        Prerequisite name to the result that reports it, read-only.

    Raises:
        ValueError: a value is not a check result.
    """
    if not isinstance(results, Sequence) or isinstance(results, str):
        raise ValueError("results: expected a sequence of check results")
    grouped: dict[str, SecurityCheckResult] = {}
    for result in results:
        if not isinstance(result, SecurityCheckResult):
            raise ValueError("results: expected a sequence of check results")
        name = PREREQUISITE_NAME_BY_CHECK_ID.get(result.check_id)
        if name is None:
            continue
        current = grouped.get(name)
        if current is None or PREREQUISITE_STATUS_ORDER.index(
            result.status
        ) < PREREQUISITE_STATUS_ORDER.index(current.status):
            grouped[name] = result
    return MappingProxyType(grouped)


def prerequisite_result(
    name: str,
    status: SecurityCheckStatus,
    reason_code: str,
    *,
    required_capability: str | None = None,
) -> SecurityCheckResult:
    """Build one prerequisite result from a state observed at an existing boundary.

    Decision recorded 2026-12-09: `dedup_readiness` and `audit_writer_readiness` have no published
    check id, so the prerequisite name is the identifier the result carries. Nothing is decided
    here: the function puts a state the caller already observed into the shape `derive_readiness()`
    reads, and it carries a code, never a path or a username (AC-5).

    Args:
        name: a prerequisite name in `READINESS_PREREQUISITE_NAMES`, or the caller's declared
            `required_capability`, which is the one name outside the set the derivation reads
            because the readiness proof is about it (plan row 10).
        status: the observed status.
        reason_code: the code for the observation, from the closed vocabulary.
        required_capability: the declared capability that makes `name` readable.

    Returns:
        A check result the derivation can read.

    Raises:
        ValueError: `name` is neither a known prerequisite nor `required_capability`, or
            `reason_code` is outside the closed reason-code vocabulary.
    """
    if name not in READINESS_PREREQUISITE_NAMES and name != required_capability:
        raise ValueError(f"name: {name!r} is not a known prerequisite")
    if reason_code not in SECURITY_REASON_CODES:
        raise ValueError(
            f"reason_code: {reason_code!r} is outside the closed vocabulary"
        )
    return SecurityCheckResult(
        check_id=name, status=status, reason_code=reason_code, message=""
    )


def result_from_capability_state(
    name: str,
    state: CapabilityStateName,
    reason_code: str | None = None,
    *,
    required_capability: str | None = None,
) -> SecurityCheckResult:
    """Read one parsed capability entry as a prerequisite result.

    A parsed entry carries a state and an optional code: the code an entry names is kept, and an
    entry with no code gets the vocabulary's code for an unproven capability. `ok` requires the `ok`
    code, which is what keeps the value a valid check result.

    Raises:
        ValueError: `state` is outside the capability vocabulary, or the code is outside the closed
            reason-code vocabulary.
    """
    status = PREREQUISITE_STATUS_BY_STATE.get(state)
    if status is None:
        raise ValueError(f"state: {state!r} is not a known capability state")
    if reason_code is None:
        reason_code = (
            REASON_OK
            if status is SecurityCheckStatus.OK
            else REASON_CAPABILITY_UNAVAILABLE
        )
    return prerequisite_result(
        name, status, reason_code, required_capability=required_capability
    )


def prerequisites_from_report(
    report: HealthReport,
    required_capability: str | None = None,
) -> Mapping[str, SecurityCheckResult]:
    """Read a parsed report as the prerequisite results the derivation reads.

    Decision recorded 2026-12-09: this is the single route from a parsed report to the derivation,
    so the consumers that hold a report do not each keep a copy of the mapping. A capability name
    that is not a prerequisite is left out, and the audit-availability field is the fail-closed case:
    it always supplies `audit_writer_readiness`.

    The declared `required_capability` is the one name outside the prerequisite set the route adds,
    because the readiness proof is about that capability and a reader that must prove it cannot read
    a state the derivation refused (plan row 10, AC-6). A declared capability the report does not
    carry is `not_applicable`: the report cannot prove it, and an unprovable prerequisite is not a
    denial.

    Raises:
        ValueError: `report` is not a parsed report, or an entry is outside the vocabularies.
    """
    if not isinstance(report, HealthReport):
        raise ValueError("report: expected a parsed health report")
    results: dict[str, SecurityCheckResult] = {
        name: result_from_capability_state(
            name,
            entry.state,
            entry.reason_code,
            required_capability=required_capability,
        )
        for name, entry in report.capabilities.items()
        if name in READINESS_PREREQUISITE_NAMES
    }
    if required_capability is not None and not report.is_legacy:
        entry = report.capabilities.get(required_capability)
        if entry is None:
            results[required_capability] = prerequisite_result(
                required_capability,
                SecurityCheckStatus.NOT_APPLICABLE,
                REASON_NOT_APPLICABLE,
                required_capability=required_capability,
            )
        else:
            results[required_capability] = result_from_capability_state(
                required_capability,
                entry.state,
                entry.reason_code,
                required_capability=required_capability,
            )
    # A legacy body proves nothing through its entries, so the consumers read it through its
    # `ready` flag and the derivation is not called on it (D-6).
    if not report.is_legacy:
        results.setdefault(
            "audit_writer_readiness",
            result_from_capability_state(
                "audit_writer_readiness", report.audit_availability
            ),
        )
    return MappingProxyType(results)


def readiness_from_report(
    report: HealthReport,
    required_capability: str | None = None,
    counts: Mapping[str, int] | None = None,
) -> ReadinessDerivation:
    """The readiness result for a parsed report: the single route the Agent readers call.

    Decision recorded 2026-12-09 (plan rows 9, 10): the derivation owns the D-6 fallback, so the
    legacy rule is decided here in the same module as the derivation and no reader keeps its own
    copy. A legacy body, or a server that declares no required capability, is read through its
    `ready` flag; otherwise the derivation's entry for the declared capability is the proof.
    `liveness` alone is never proof. Counts come from the body unless the caller supplies them.

    Args:
        report: a parsed health report.
        required_capability: the capability the caller's catalog names for this server.
        counts: optional counts; the parsed body's counts are used when the caller supplies none.

    Returns:
        The derivation, read-only.

    Raises:
        ValueError: `report` is not a parsed report, or an entry is outside the vocabularies.
    """
    derivation = derive_readiness(
        prerequisites_from_report(report, required_capability),
        report.counts if counts is None else counts,
        required_capability=required_capability,
    )
    if not (report.is_legacy or required_capability is None):
        return derivation
    # D-6: the body cannot prove a named capability, so its own flag is the state.
    status = SecurityCheckStatus.OK if report.ready else SecurityCheckStatus.FAILED
    state = CAPABILITY_STATE_OK if report.ready else CAPABILITY_STATE_UNAVAILABLE
    codes = derivation.codes
    if not codes and not report.ready:
        codes = report.degraded_reasons
    statuses = (
        MappingProxyType({required_capability: status})
        if required_capability is not None
        else MappingProxyType({})
    )
    return ReadinessDerivation(
        state=state, codes=codes, counts=derivation.counts, statuses=statuses
    )


def parse_health_body(body: Mapping[str, object]) -> HealthReport:
    """Parse a raw `/health` body into a `HealthReport`.

    Strict typing with no truthy coercion: a present field of the wrong type, a
    reason code outside the closed vocabulary, or an unknown capability state raises
    `ValueError` naming the field. An absent field is not a wrong type: it parses as
    its default, which is what makes a legacy body (only `liveness`/`ready`) parseable.
    The audit-availability field is the fail-closed case: its default is `unavailable`,
    so an omitted field still reports the state rather than omitting it.

    Args:
        body: The decoded JSON body of a `/health` response.

    Returns:
        The parsed report; `capabilities` is empty for a legacy body.

    Raises:
        ValueError: A field, a reason code, or a capability state is not as the contract defines it.
    """
    if not isinstance(body, Mapping):
        raise ValueError("body: expected an object")

    return HealthReport(
        health_schema_version=_int_field(
            body, "health_schema_version", LEGACY_HEALTH_SCHEMA_VERSION
        ),
        liveness=_bool_field(body, "liveness", False),
        ready=_bool_field(body, "ready", False),
        degraded_reasons=_reason_codes(body.get("degraded_reasons")),
        capabilities=_capability_states(body.get("capabilities")),
        audit_availability=_capability_state_name(
            body, HEALTH_FIELD_AUDIT_AVAILABILITY, AUDIT_AVAILABILITY_DEFAULT
        ),
        counts=_counts_field(body),
    )


def derive_readiness(
    prerequisites: Mapping[str, SecurityCheckResult],
    counts: Mapping[str, int] | None = None,
    *,
    required_capability: str | None = None,
) -> ReadinessDerivation:
    """Derive readiness once from the static prerequisites (REQ-005).

    Every consumer reads this result instead of computing its own predicate (AC-6), so
    `/health`, tool availability, the status display, and dispatch report the same state,
    code, and counts for the same prerequisite state (AC-8). `statuses` records the status the
    derivation read for each name, so a reader that must prove one named capability reads the
    derivation instead of comparing states itself (plan rows 9, 10, 12).

    Args:
        prerequisites: prerequisite name to its check result. A name outside
            `READINESS_PREREQUISITE_NAMES` is refused, except the caller's declared
            `required_capability`, which is the name the proof is about.
        counts: the per-prerequisite counts the caller supplies, for example the number of
            command-contract entries covered. The derivation adds `prerequisites_proven`, the
            number of prerequisites proven. A body the producer wrote carries that member, so
            the same key is accepted on read-back; the derivation's own computation is the value
            a reader sees (decision recorded 2026-12-10, AC-8).

    Returns:
        The derivation: `state` is `unavailable` when a prerequisite failed, `degraded` when
        one warned, otherwise `ok`; `codes` are the reason codes of the unproven prerequisites
        in name order, empty for a ready derivation (AC-2); `counts` is read-only and holds
        numbers only (AC-5).

    Raises:
        ValueError: a name is outside the prerequisite set, a value is not a check result, a
            code for a failed or warning prerequisite is outside the closed vocabulary, or a
            count is not a non-negative integer. A code the startup gate owns
            (`static_prerequisite_denied`) is refused here, which is what keeps a bind refusal
            distinct from a runtime degradation (`REQ-007`).
    """
    if not isinstance(prerequisites, Mapping):
        raise ValueError("prerequisites: expected a mapping of names to check results")
    unknown = sorted(set(prerequisites) - READINESS_PREREQUISITE_NAMES)
    if required_capability is not None:
        unknown = [name for name in unknown if name != required_capability]
    if unknown:
        raise ValueError(
            f"prerequisites: {', '.join(unknown)} is not a known prerequisite"
        )

    codes: list[str] = []
    proven = 0
    warned = False
    failed = False
    statuses: dict[str, SecurityCheckStatus] = {}
    for name in sorted(prerequisites):
        result = prerequisites[name]
        if not isinstance(result, SecurityCheckResult):
            raise ValueError(f"prerequisites.{name}: expected a check result")
        statuses[name] = result.status
        if result.status is SecurityCheckStatus.OK:
            proven += 1
            continue
        if result.status is SecurityCheckStatus.NOT_APPLICABLE:
            continue
        if result.reason_code not in HEALTH_DEGRADED_REASON_CODES:
            raise ValueError(
                f"prerequisites.{name}: {result.reason_code!r} is outside the closed vocabulary"
            )
        codes.append(result.reason_code)
        if result.status is SecurityCheckStatus.FAILED:
            failed = True
        else:
            warned = True

    derived: dict[str, int] = {}
    if counts is not None:
        if not isinstance(counts, Mapping):
            raise ValueError(
                "counts: expected a mapping of prerequisite names to numbers"
            )
        for name, value in counts.items():
            if not isinstance(name, str) or (
                name not in READINESS_PREREQUISITE_NAMES
                and name != required_capability
                and name != READINESS_COUNT_PROVEN
            ):
                raise ValueError(f"counts: {name!r} is not a known prerequisite")
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"counts.{name}: expected a non-negative integer")
            derived[name] = value
    # The derivation owns this value, so a body the producer wrote, which carries it as the
    # derivation's own member, reads back through the same route. The computation below is what
    # the readers see, not the number the body carried (decision recorded 2026-12-10).
    derived[READINESS_COUNT_PROVEN] = proven

    if failed:
        state: CapabilityStateName = CAPABILITY_STATE_UNAVAILABLE
    elif warned:
        state = CAPABILITY_STATE_DEGRADED
    else:
        state = CAPABILITY_STATE_OK

    return ReadinessDerivation(
        state=state,
        codes=tuple(codes),
        counts=MappingProxyType(derived),
        statuses=MappingProxyType(statuses),
    )


def _bool_field(body: Mapping[str, object], name: str, default: bool) -> bool:
    """Read one boolean field; a JSON null is treated as absent."""
    value = body.get(name)
    if value is None:
        return default
    if not isinstance(value, bool):
        raise ValueError(f"{name}: expected a boolean")
    return value


def _int_field(body: Mapping[str, object], name: str, default: int) -> int:
    """Read one integer field; a boolean is not an integer here."""
    value = body.get(name)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name}: expected an integer")
    return value


def _capability_state_name(
    body: Mapping[str, object], name: str, default: CapabilityStateName
) -> CapabilityStateName:
    """Read one top-level capability-state field against the closed vocabulary.

    A JSON null is treated as absent and parses as `default`; a value outside the closed
    capability-state set raises `ValueError` naming the field.
    """
    value = body.get(name)
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError(f"{name}: expected a capability state")
    state = CAPABILITY_STATE_BY_NAME.get(value)
    if state is None:
        raise ValueError(f"{name}: {value!r} is not a known capability state")
    return state


def _counts_field(body: Mapping[str, object]) -> Mapping[str, int]:
    """Read the `counts` object: prerequisite name to number, numbers only (AC-5).

    An absent field parses as an empty mapping, which is what keeps a legacy body parseable. A value
    that is not a non-negative integer is refused, so a count cannot carry a path, a version, or a
    username through the parser.
    """
    value = body.get(HEALTH_FIELD_COUNTS)
    if value is None:
        return MappingProxyType({})
    if not isinstance(value, Mapping):
        raise ValueError("counts: expected an object of prerequisite names to numbers")
    counts: dict[str, int] = {}
    for name, number in value.items():
        if not isinstance(name, str):
            raise ValueError("counts: count name must be a string")
        if isinstance(number, bool) or not isinstance(number, int) or number < 0:
            raise ValueError(f"counts.{name}: expected a non-negative integer")
        counts[name] = number
    return MappingProxyType(counts)


def _reason_codes(value: object) -> tuple[str, ...]:
    """Read the `degraded_reasons` list against the closed vocabulary."""
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ValueError("degraded_reasons: expected a list of reason codes")
    codes: list[str] = []
    for entry in value:
        if not isinstance(entry, str):
            raise ValueError("degraded_reasons: expected a list of reason codes")
        if entry not in HEALTH_DEGRADED_REASON_CODES:
            raise ValueError(
                f"degraded_reasons: {entry!r} is outside the closed vocabulary"
            )
        codes.append(entry)
    return tuple(codes)


def _capability_states(value: object) -> Mapping[str, CapabilityState]:
    """Read the `capabilities` object: capability name to state, plus optional reason code."""
    if value is None:
        return MappingProxyType({})
    if not isinstance(value, Mapping):
        raise ValueError(
            "capabilities: expected an object of capability names to states"
        )
    states: dict[str, CapabilityState] = {}
    for name, entry in value.items():
        if not isinstance(name, str):
            raise ValueError("capabilities: capability name must be a string")
        if isinstance(entry, str):
            state_name = entry
            reason_code: str | None = None
        elif isinstance(entry, Mapping):
            raw_state = entry.get("state")
            raw_reason = entry.get("reason_code")
            if not isinstance(raw_state, str):
                raise ValueError(f"capabilities.{name}: state must be a string")
            if raw_reason is not None and not isinstance(raw_reason, str):
                raise ValueError(f"capabilities.{name}: reason_code must be a string")
            state_name = raw_state
            reason_code = raw_reason
            if (
                reason_code is not None
                and reason_code not in HEALTH_DEGRADED_REASON_CODES
            ):
                raise ValueError(
                    f"capabilities.{name}: reason_code {reason_code!r} is outside the closed vocabulary"
                )
        else:
            raise ValueError(f"capabilities.{name}: expected a capability state")
        state = CAPABILITY_STATE_BY_NAME.get(state_name)
        if state is None:
            raise ValueError(
                f"capabilities.{name}: {state_name!r} is not a known capability state"
            )
        states[name] = CapabilityState(state=state, reason_code=reason_code)
    return MappingProxyType(states)
