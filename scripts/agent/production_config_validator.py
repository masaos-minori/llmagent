"""scripts/agent/production_config_validator.py"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import fields as dataclass_fields
from typing import TYPE_CHECKING

from shared.component_mandatoriness import (
    ClassificationConflictError,
    UnknownComponentError,
    check_required_agreement,
)
from shared.config_validator import ConfigValidationResult

from agent.services.config_validators import (
    _AGENT_REFINER_KEYS,
    check_agent_refiner_keys,
)

if TYPE_CHECKING:
    from shared.component_mandatoriness import ComponentClassification
    from shared.runtime_tool_registry import RuntimeToolRegistry

logger = logging.getLogger(__name__)

# Keys where explicit false is an error in production (absent is acceptable)
_REQUIRED_NOT_FALSE_KEYS: tuple[str, ...] = ()

# Valid top-level keys derived from dataclass field introspection.
# Includes all sub-config field names + AgentConfig-level keys + build_agent_config() direct keys.
_VALID_PRODUCTION_KEYS: frozenset[str] | None = None


def _resolve_known_tools(known_tools: set[str] | None) -> set[str]:
    """Resolve the known tool name set, falling back to the tool registry.

    Raises `ValueError` if `known_tools` was not provided and the registry lookup
    fails, producing an actionable error message rather than silently skipping.
    """
    if known_tools is not None:
        return known_tools
    try:
        from shared.tool_registry import get_registry

        return set(get_registry().get_all_tool_names())
    except ValueError as exc:
        msg = (
            "Tool registry resolution failed: duplicate registration "
            "(cannot determine authoritative tool set for production validation)"
        )
        raise ValueError(msg) from exc
    except ImportError as exc:
        msg = (
            "Tool registry resolution failed: module import error "
            "(cannot determine authoritative tool set for production validation)"
        )
        raise ValueError(msg) from exc


# Agentcfg003 REQ-011: the removed per-tool maps have no compatibility reader.
# They are subtracted from the introspected valid-key set explicitly so a stale
# deployed config is rejected as an unknown key with the key named, independent
# of when the dataclass fields themselves are removed.
_REMOVED_PRODUCTION_KEYS: frozenset[str] = frozenset(
    {
        "tool_safety_tiers",
        "approval_risk_rules",
        "approval_resource_keys",
        "approval_dry_run_tools",
    }
)

# Agentcfg006 REQ-002: the single-source migration mapping for those removed keys.
# It is read by the per-key error below and by the agent-config-migration generator
# in tools/generate_reference_table.py, which parses this literal from source, so the
# error text and the generated reference table cannot diverge. Each value is the
# landed agentcfg003 replacement: the field each tool's producer declares in
# config/tool_catalog.toml. Keep this a plain dict literal for the ast reader.
_REMOVED_KEY_REPLACEMENTS: dict[str, str] = {
    "tool_safety_tiers": "the per-tool agent_safety_tier field declared by each tool's producer",
    "approval_risk_rules": "the declared agent_safety_tier (the single risk source; no config replacement key)",
    "approval_resource_keys": "the per-tool resource_scope_keys field declared by each tool's producer",
    "approval_dry_run_tools": "the per-tool preview_capability field declared by each tool's producer",
}

# test002 REQ-003: `DbConfig.embedding_dims` is populated in code, not read from a configuration key:
# `build_db_config()` writes `db.store_protocols.get_embedding_dims()` into it and reads no key of that
# name (`scripts/db/config.py`). The `dataclass_fields(DbConfig)` derivation below would otherwise accept
# a `config/agent.toml` key that no reader consumes, so this set subtracts it. Add a `DbConfig` field here
# when it is derived from code rather than from the file.
_DERIVED_DB_CONFIG_KEYS: frozenset[str] = frozenset({"embedding_dims"})

# The named git write tools carry a declared-tier risk floor (see
# _check_approval_risk_floor).
_GIT_RISK_FLOOR_TOOLS: frozenset[str] = frozenset(
    ("git_checkout", "git_pull", "git_push")
)


def _check_approval_risk_floor(
    runtime_tools: RuntimeToolRegistry | None,
    known_tools: set[str] | None = None,
    errors: list[str] | None = None,
) -> list[str]:
    """Return git write tools whose declared tier resolves below the risk floor.

    Agentcfg003 REQ-004/REQ-007 (AC-04): the floor reads each registered tool's
    declared ``agent_safety_tier`` mapped through ``_TIER_TO_RISK`` — the removed
    ``approval_risk_rules``/``tool_safety_tiers`` maps no longer contribute. The
    named git write tools must declare a tier whose mapped risk is above NONE; a
    registered tool with no usable declaration (missing field or unrecognized
    tier value) is reported fail-closed. A tool absent from the runtime registry
    is not flagged: ``classify_risk()`` resolves it to HIGH (UNKNOWN fail-safe),
    exactly as before. When ``runtime_tools`` is None there is no declared source
    to read: config validation runs before /v1/tools discovery, so enforcement
    lives at the discovery schema gate, at ``classify_risk()`` decision time,
    and in the routing drift report. The MEDIUM-to-HIGH escalation via
    ``approval_protected_paths`` remains a runtime decision.
    """
    from agent.tool_policy import _TIER_TO_RISK, RiskLevel

    try:
        resolved_tools = _resolve_known_tools(known_tools)
    except ValueError as exc:
        if errors is not None:
            errors.append(str(exc))
        return []
    targets = _GIT_RISK_FLOOR_TOOLS & resolved_tools
    if runtime_tools is None:
        return []
    below_floor: list[str] = []
    for tool_name in sorted(targets):
        try:
            tool = runtime_tools.get(tool_name)
        except KeyError:
            continue
        tier = getattr(tool, "agent_safety_tier", None)
        if tier is None:
            below_floor.append(f"'{tool_name}' missing declared agent_safety_tier")
            continue
        base = _TIER_TO_RISK.get(str(tier))
        if base is None:
            below_floor.append(f"'{tool_name}' unrecognized declared tier {tier!r}")
        elif base is RiskLevel.NONE:
            below_floor.append(
                f"'{tool_name}' declared tier {tier!r} effective risk {base.value}"
            )
    return below_floor


def _get_valid_production_keys() -> frozenset[str]:
    """Return the set of valid top-level config keys.

    Derived from dataclass field introspection on all sub-config classes
    plus AgentConfig-level keys and build_agent_config() direct keys.
    Cached in _VALID_PRODUCTION_KEYS for efficiency.
    """
    global _VALID_PRODUCTION_KEYS
    if _VALID_PRODUCTION_KEYS is not None:
        return _VALID_PRODUCTION_KEYS

    from agent.config_dataclasses import (
        AgentConfig,
        ApprovalConfig,
        DiagnosticsConfig,
        LLMConfig,
        MCPConfig,
        MemoryConfig,
        MessageRoleConfig,
        ObservabilityConfig,
        RepositoryContextConfig,
        ToolConfig,
    )

    valid_keys: set[str] = set()
    for cls in [
        AgentConfig,
        LLMConfig,
        ToolConfig,
        MemoryConfig,
        MCPConfig,
        ApprovalConfig,
        ObservabilityConfig,
        DiagnosticsConfig,
        MessageRoleConfig,
        RepositoryContextConfig,
    ]:
        for f in dataclass_fields(cls):
            valid_keys.add(f.name)

    # Nested-table section key: _build_diagnostics_config() reads cfg["diagnostics"]
    # as a whole table, so the section name itself (not its inner fields, already
    # added above via DiagnosticsConfig) is a valid top-level key.
    valid_keys.add("diagnostics")

    # Keys consumed by other subsystems (scripts/db/) that share config/agent.toml but
    # are not part of any AgentConfig sub-dataclass. They are derived from the typed
    # configuration classes that read them, so the accepted key set stays in step with
    # the owner map (Plan rows 8 and 9).
    # DbConfig fields are named exactly as the keys `build_db_config()` reads, so they
    # derive directly. `DbMaintenanceConfig.from_mapping()` reads "sqlite_" + field name
    # (the fields are the same settings without the file's prefix), so the prefix is
    # applied when deriving its keys.
    # CapacityThresholds fields are the capacity keys the Agent file carries as top-level
    # keys (amem006), so they derive directly too. No table-name key is added for the
    # section: the capacity keys are one key per threshold, which is what lets a reload
    # payload name a single threshold.
    # The one DbConfig field that code populates rather than the file supplies is the single
    # exception to the direct derivation, and _DERIVED_DB_CONFIG_KEYS subtracts it below.
    from db.config import CapacityThresholds, DbConfig
    from db.maintenance import DbMaintenanceConfig

    for f in dataclass_fields(DbConfig):
        valid_keys.add(f.name)
    for f in dataclass_fields(DbMaintenanceConfig):
        valid_keys.add(f"sqlite_{f.name}")
    for f in dataclass_fields(CapacityThresholds):
        valid_keys.add(f.name)

    _VALID_PRODUCTION_KEYS = frozenset(
        valid_keys - _REMOVED_PRODUCTION_KEYS - _DERIVED_DB_CONFIG_KEYS
    )
    return _VALID_PRODUCTION_KEYS


def _pending_timeout_error(value: object) -> str | None:
    """Return the error for a `pending_timeout_minutes` value, or None when it is accepted.

    `flowrev017` REQ-003: the accepted range is 1..1440 and only `int` counts, so a boolean
    is rejected as a non-integer. Both messages start with the key name, the same shape as
    the grant-TTL rule in `validate()`.
    """
    if type(value) is not int:
        return "pending_timeout_minutes must be an integer"
    if not 1 <= value <= 1440:
        return f"pending_timeout_minutes out of range 1..1440: {value!r}"
    return None


_MDQ_RAG_MODES: frozenset[str] = frozenset({"auto", "mdq", "rag"})


def _mdq_rag_mode_error(value: object) -> str | None:
    """Return the error for an `mdq_rag_mode` value, or None when it is accepted.

    `replrev006` REQ-008: the accepted set is closed (`auto`, `mdq`, `rag`) and only a
    string counts, so a typo cannot silently disable the mode override. Both messages
    start with the key name, the same shape as the pending-timeout rule.
    """
    if type(value) is not str:
        return "mdq_rag_mode must be a string"
    if value not in _MDQ_RAG_MODES:
        return f"mdq_rag_mode must be one of 'auto', 'mdq', 'rag': {value!r}"
    return None


class ProductionConfigValidator:
    """Validate configuration against production security requirements.

    Checks the declared-metadata risk floor and other production-critical
    settings; removed per-tool maps are rejected as unknown keys (REQ-011).
    """

    def validate(
        self,
        config: Mapping[str, object],
        known_tools: set[str] | None = None,
        runtime_tools: RuntimeToolRegistry | None = None,
    ) -> ConfigValidationResult:
        """Validate the full configuration against production security rules.

        ``runtime_tools`` (the live RuntimeToolRegistry) supplies the declared
        tiers for the git risk floor; without it the floor defers to the
        discovery schema gate and decision-time classification (see
        ``_check_approval_risk_floor``).
        """
        errors: list[str] = []
        warnings: list[str] = []

        # Not-false keys: explicit false is an error (absent is acceptable)
        for key in _REQUIRED_NOT_FALSE_KEYS:
            if config.get(key) is False:
                msg = f"{key}=false — strict mode is required in production"
                self._record(errors, warnings, msg)

        # Declared-tier risk floor for the named git write tools. Reads the
        # registry's declared metadata, never a configuration map (REQ-004).
        below_floor = _check_approval_risk_floor(
            runtime_tools,
            known_tools=known_tools,
            errors=errors,
        )
        if below_floor:
            tool_list = "; ".join(below_floor)
            msg = f"Declared risk below floor for git tools: {tool_list}"
            self._record(errors, warnings, msg)

        # allowed_root: an empty or absent root would disable the path jail
        allowed_root = config.get("allowed_root")
        if not (isinstance(allowed_root, str) and allowed_root.strip()):
            msg = (
                "allowed_root is empty or absent (the path jail would be disabled; "
                "set an absolute directory)"
            )
            self._record(errors, warnings, msg)

        # sqlite_vec_so: processes that open rag.sqlite or session.sqlite need the
        # sqlite-vec library path; an empty or absent value breaks those processes.
        sqlite_vec_so = config.get("sqlite_vec_so")
        if not (isinstance(sqlite_vec_so, str) and sqlite_vec_so.strip()):
            msg = (
                "sqlite_vec_so is empty or absent (required for processes that open "
                "rag.sqlite or session.sqlite; set the sqlite-vec library path in "
                "agent.toml)"
            )
            self._record(errors, warnings, msg)

        # Approval grant horizon (mcpdl003 REQ-002/REQ-006): production posture
        # rejects a degenerate near-zero or absurdly long grant TTL; an absent
        # key keeps the 300.0 default.
        if "approval_grant_ttl_seconds" in config:
            grant_ttl = config["approval_grant_ttl_seconds"]
            if isinstance(grant_ttl, bool) or not isinstance(grant_ttl, (int, float)):
                msg = "approval_grant_ttl_seconds must be a number"
                self._record(errors, warnings, msg)
            elif not 60.0 <= float(grant_ttl) <= 3600.0:
                msg = f"approval_grant_ttl_seconds out of range 60..3600: {grant_ttl!r}"
                self._record(errors, warnings, msg)

        # Stale-pending window (flowrev017 REQ-003/REQ-006): the value is checked here at
        # config load, so the engine and the builder never see an out-of-range window; an
        # absent key reports nothing and the dataclass default applies.
        if "pending_timeout_minutes" in config:
            pending_err = _pending_timeout_error(config["pending_timeout_minutes"])
            if pending_err is not None:
                self._record(errors, warnings, pending_err)

        # Mode override (replrev006 REQ-008): an out-of-set mdq_rag_mode is rejected
        # at load; an absent key reports nothing and the dataclass default applies.
        if "mdq_rag_mode" in config:
            mode_err = _mdq_rag_mode_error(config["mdq_rag_mode"])
            if mode_err is not None:
                self._record(errors, warnings, mode_err)

        # Refiner keys: after _build_rag_config() was removed this is the only
        # path that can see the top-level refiner keys, and it is the path that
        # keeps the asserted message instead of a generic unknown-key error, so
        # the unknown-key pass skips the keys this rule already reported.
        errors.extend(check_agent_refiner_keys(config))

        # Unknown top-level key rejection. Agentcfg006 REQ-003 (AC-4): a mapped key
        # gets a per-key error naming its replacement; the prefix is kept so the
        # existing message-substring assertions stay valid. Unmapped keys keep the
        # generic combined message.
        unknown_keys = [
            key
            for key in ProductionConfigValidator._check_unknown_production_keys(config)
            if key not in _AGENT_REFINER_KEYS
        ]
        if unknown_keys:
            unmapped: list[str] = []
            for key in unknown_keys:
                replacement = _REMOVED_KEY_REPLACEMENTS.get(key)
                if replacement is None:
                    unmapped.append(key)
                    continue
                self._record(
                    errors,
                    warnings,
                    f"Unknown config keys: {key!r} — replaced by {replacement}",
                )
            if unmapped:
                unknown_list = ", ".join(repr(k) for k in unmapped)
                self._record(
                    errors,
                    warnings,
                    f"Unknown config keys: {unknown_list}",
                )

        return ConfigValidationResult(errors=errors, warnings=warnings)

    def validate_against_registry(
        self,
        registry: Mapping[str, ComponentClassification],
        mcp_required: Mapping[str, bool],
    ) -> list[str]:
        """Return mandatoriness cross-check errors for the configured MCP servers.

        Compares each configured ``required`` value against the approved
        classification in ``registry``. A ``required`` server configured as
        ``required = false`` yields exactly one conflict error; a configured
        server absent from the registry yields exactly one unknown-classification
        error. Registry entries with no configured server are logged as warnings,
        not errors (a classified-but-not-configured server cannot be used). The
        returned strings are exactly the fatal set the startup pipeline turns into
        failures: ``{conflict, unknown-configured-server}``.

        ``registry`` is passed in by the caller (loaded once); this method never
        loads the registry itself, so it stays pure and testable with synthetic
        maps.
        """
        errors: list[str] = []
        configured = set(mcp_required)
        for server_key, config_required in mcp_required.items():
            try:
                check_required_agreement(registry, server_key, config_required)
            except ClassificationConflictError:
                approved = registry[server_key].classification
                errors.append(
                    f"component mandatoriness: '{server_key}' config "
                    f"required={config_required} conflicts with registry "
                    f"classification '{approved}' "
                    f"(registry: registry/component_mandatoriness.yaml)"
                )
            except UnknownComponentError:
                errors.append(
                    f"component mandatoriness: '{server_key}' is configured but "
                    f"absent from the mandatoriness registry "
                    f"(registry: registry/component_mandatoriness.yaml)"
                )
        for component_id in sorted(set(registry) - configured):
            logger.warning(
                "component mandatoriness: '%s' is classified in the registry but "
                "has no configured server (registry: "
                "registry/component_mandatoriness.yaml)",
                component_id,
            )
        return errors

    @staticmethod
    def _check_unknown_production_keys(config: Mapping[str, object]) -> list[str]:
        """Return top-level keys not found in any sub-config dataclass field."""
        valid_keys = _get_valid_production_keys()
        unknown_keys = sorted(k for k in config if k not in valid_keys)
        return unknown_keys

    @classmethod
    def _record(
        cls,
        errors: list[str],
        warnings: list[str],
        msg: str,
    ) -> None:
        """Format `msg` as an error and append it to the matching list."""
        e, w = cls._format_error_or_warning(msg)
        errors.extend(e)
        warnings.extend(w)

    @staticmethod
    def _format_error_or_warning(msg: str) -> tuple[list[str], list[str]]:
        return [msg], []


__all__ = ["ConfigValidationResult", "ProductionConfigValidator"]
