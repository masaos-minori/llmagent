#!/usr/bin/env python3
"""scripts/agent/config_section_builders.py — Default-resolution helpers and per-section config builders.

Owns the key-reading half of agent config construction: `_or_default`,
`_configured`, `_get_str_or_default`, `_get_entry_list`, `_derive_budget_values`,
`_build_model`, and the `_build_*_config` functions for
the llm, tool, memory, repository_context, approval, capacity and diagnostics sections.
`agent.config_builders` delegates to them; the assembly entry point
(`build_agent_config`, `load_config`, `resolved_config_dir`) stays there.

Import from here:  from agent.config_section_builders import (
    _build_llm_config, _build_tool_config,
    _build_memory_config, _build_repository_context_config,
    _build_approval_config, _build_capacity_config, _build_diagnostics_config,
)
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from db.config import CapacityThresholds, build_capacity_thresholds
from shared.config_field_types import strict_list

from agent.config_dataclasses import (
    ApprovalConfig,
    DiagnosticsConfig,
    LLMConfig,
    MemoryConfig,
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
    ToolConfig,
)
from agent.services.config_validators import (
    LLM_RESPONSE_RESERVE_MAX,
    LLM_SAFETY_MARGIN_MIN,
)
from agent.services.exceptions import ConfigReloadValidationError
from agent.services.typed_validators import (
    _get_bool,
    _get_dict,
    _get_float,
    _get_int,
    _get_list,
    _get_str,
)

logger = logging.getLogger(__name__)

# Budget derivation ratios (amem007). They are the plan's recommendation, pending
# maintainer confirmation (UNK-02), so the numbers are not a documented contract.
# The cap and the minimum live in `agent.services.config_validators`, the module that
# owns the value rules; this module only owns the presence read and the derivation.
_DERIVED_RESERVE_RATIO = 0.20
_DERIVED_MARGIN_RATIO = 0.05


# Keys each section reads; an unset key takes the dataclass default.
_LLM_KEYS: Mapping[str, Callable[..., Any]] = {
    "http_timeout": _get_float,
    "llm_retry_base_delay": _get_float,
    "sse_heartbeat_timeout": _get_float,
    "sse_malformed_retry": _get_int,
    "sse_reconnect_max": _get_int,
    "llm_stream_retry_on_heartbeat_timeout": _get_bool,
    "llm_stream_retry_on_malformed_chunk": _get_bool,
    "llm_temperature": _get_float,
    "llm_max_tokens": _get_int,
    "title_llm_temperature": _get_float,
    "title_llm_max_tokens": _get_int,
    "llm_compress_temperature": _get_float,
    "llm_compress_max_tokens": _get_int,
    "context_high_watermark": _get_float,
    "context_low_watermark": _get_float,
    "context_protected_tokens": _get_int,
    "budget_warn_ratio": _get_float,
    "llm_url": _get_str,
    "tokenize_url": _get_str,
}
_TOOL_KEYS: Mapping[str, Callable[..., Any]] = {
    "serial_tool_calls": _get_bool,
    "tool_dedup_max_repeats": _get_int,
    "tool_cycle_detect_window": _get_int,
    "tool_error_max_consecutive": _get_int,
    "tool_error_retry_max": _get_int,
    "tool_unavailable_repeat_max_repeats": _get_int,
    "progress_stagnation_window": _get_int,
    "tool_empty_result_max_repeats": _get_int,
    "tool_concurrency_limits": _get_dict,
    "masked_fields": _get_list,
    "plan_blocked_tools": _get_list,
    "max_tool_turns": _get_int,
    "tool_result_max_llm_tokens": _get_int,
    "tool_results_turn_max_tokens": _get_int,
    "allowed_tools": _get_list,
    "tool_policy_mode": _get_str,
    "disabled_tools": _get_list,
}
_MEMORY_KEYS: Mapping[str, Callable[..., Any]] = {
    "use_memory_layer": _get_bool,
    "memory_max_inject_episodic": _get_int,
    "memory_max_content_chars": _get_int,
    "memory_embed_enabled": _get_bool,
    "memory_dedup_threshold": _get_float,
    "memory_embed_timeout_sec": _get_float,
    "memory_embed_query_max_chars": _get_int,
    "memory_embed_dim": _get_int,
    "memory_fts_limit": _get_int,
    "memory_rrf_k": _get_int,
    "memory_vector_max_distance": _get_float,
    "memory_recency_days": _get_float,
    "memory_local_only": _get_bool,
    "memory_recall_unscoped": _get_bool,
    "memory_max_events_per_session": _get_int,
    "memory_episodic_retention_periods": _get_dict,
    "memory_episodic_retention_batch_size": _get_int,
    "memory_episodic_retention_max_rows_per_cycle": _get_int,
    "memory_episodic_retention_importance_threshold": _get_float,
    "memory_episodic_retention_recurrence_step": _get_int,
    "memory_embed_url": _get_str,
}
_SOURCE_ENTRY_KEYS: Mapping[str, Callable[..., Any]] = {
    "required": _get_bool,
    "authority": _get_str,
    "max_chars": _get_int,
}
_REPOSITORY_CONTEXT_KEYS: Mapping[str, Callable[..., Any]] = {
    "repository_context_enabled": _get_bool,
    "repository_context_max_files": _get_int,
    "repository_context_max_total_chars": _get_int,
    "repository_context_max_tokens": _get_int,
    "repository_context_reload_behavior": _get_str,
}
_APPROVAL_KEYS: Mapping[str, Callable[..., Any]] = {
    "approval_protected_paths": _get_list,
    "approval_high_risk_branches": _get_list,
    "approval_shell_safe_prefixes": _get_list,
    "approval_github_allowed_repos": _get_list,
    "gitops_push_blocked": _get_bool,
    "approval_medium_preview_fallback": _get_bool,
}
_DIAGNOSTICS_KEYS: Mapping[str, Callable[..., Any]] = {
    "encryption_key": _get_str,
    "retention_days": _get_int,
}


def _or_default[T](value: T | None, default: T) -> T:
    """Return *default* when a config value supplies nothing.

    Nothing means an absent key (the typed getters report None) or an explicit
    empty string: every builder treats the two the same way.
    """
    if value is None or value == "":
        return default
    return value


def _configured(
    cfg: dict[str, Any], getters: Mapping[str, Callable[..., Any]]
) -> dict[str, Any]:
    """Return the keys of *getters* that *cfg* sets, read with their typed getter.

    Unset means absent or an empty string; an unset key is left out so the model's
    own default applies. The getter runs either way, so a wrong-typed value is
    rejected.
    """
    values = {key: getter(cfg, key) for key, getter in getters.items()}
    return {
        key: value for key, value in values.items() if value is not None and value != ""
    }


def _get_str_or_default(cfg: dict[str, Any], key: str, default: str = "") -> str:
    """Extract a str from cfg, falling back to *default* when the key is unset.

    Unset means absent or an explicit empty string, the same rule the
    `_get_str(cfg, key) or default` call sites used before they were folded here.
    """
    return _or_default(_get_str(cfg, key), default)


def _get_entry_list(cfg: dict[str, Any], key: str) -> list[Any]:
    """Extract a list of structured entries, falling back to an empty list when unset.

    Only the container has a rule (`RULE_LIST`): no item rule applies to a structured
    entry, so the entry shape is checked by the section validator that owns it. The
    container check goes through `strict_list` so the startup builder and the reload
    candidate raise the same wording for the same wrong-typed value.
    """
    value = cfg.get(key)
    return [] if value is None else strict_list(value, key, allow_empty=True)


# ---------------------------------------------------------------------------
# Builder functions
# ---------------------------------------------------------------------------


def _build_model[T](model: type[T], **fields: Any) -> T:
    """Construct a config model, reporting a rejected value as ConfigReloadValidationError.

    Every builder reports a rejected value the same way. A pydantic ValidationError
    arrives as a plain ValueError, which the config-reload path cannot tell apart from
    any other ValueError; wrapping it names the failure the way the typed getters do.
    """
    try:
        return model(**fields)
    except ValueError as e:
        raise ConfigReloadValidationError(str(e)) from e


def _derive_budget_values(
    cfg: dict[str, Any],
) -> tuple[int | None, int | None, int | None]:
    """Resolve the window, reserve and margin as the effective values (amem007).

    Presence is the automatic-value marker: an absent key reads as `None`, so no
    numeric default is supplied here. A configured value is kept as it is; only an
    absent reserve or margin is derived from the window. The window itself is never
    invented, so an unset window stays `None` and the enforcement point fails closed
    (REQ-003). A window below the recorded minimum is rejected rather than clamped,
    because clamping would make the derived margin larger than the window.
    """
    window = _get_int(cfg, "llm_context_window_tokens")
    reserve = _get_int(cfg, "llm_response_reserve_tokens")
    margin = _get_int(cfg, "llm_safety_margin_tokens")
    if window is None:
        return window, reserve, margin
    if reserve is None:
        reserve = min(int(window * _DERIVED_RESERVE_RATIO), LLM_RESPONSE_RESERVE_MAX)
    if margin is None:
        if window < LLM_SAFETY_MARGIN_MIN:
            raise ConfigReloadValidationError(
                f"llm_context_window_tokens must be >= {LLM_SAFETY_MARGIN_MIN} to "
                f"derive llm_safety_margin_tokens, got {window}"
            )
        margin = max(int(window * _DERIVED_MARGIN_RATIO), LLM_SAFETY_MARGIN_MIN)
    return window, reserve, margin


def _build_llm_config(cfg: dict[str, Any]) -> LLMConfig:
    """Build LLMConfig from a raw config dict."""
    window, reserve, margin = _derive_budget_values(cfg)
    return _build_model(
        LLMConfig,
        **_configured(cfg, _LLM_KEYS),
        llm_context_window_tokens=window,
        llm_response_reserve_tokens=reserve,
        llm_safety_margin_tokens=margin,
    )


def _build_tool_config(cfg: dict[str, Any]) -> ToolConfig:
    """Build ToolConfig from a raw config dict."""
    return _build_model(ToolConfig, **_configured(cfg, _TOOL_KEYS))


def _build_memory_config(cfg: dict[str, Any]) -> MemoryConfig:
    """Build MemoryConfig from a raw config dict.

    Values are checked by the field validators, not here (REQ-004).
    """
    return _build_model(MemoryConfig, **_configured(cfg, _MEMORY_KEYS))


def _build_source_entry(
    entry: dict[str, Any] | RepositoryContextSourceConfig,
) -> RepositoryContextSourceConfig:
    """Build one configured source entry from a mapping, or pass through a built entry.

    Unconfigured fields fall back to the `RepositoryContextSourceConfig` defaults, the
    same values `tests/agent/_config_test_defaults.py` mirrors; the path, authority, and
    entry-shape rules are `config_validators.validate_repository_context_sources`, which
    runs before assembly on both paths.

    The entry reaches this builder in two shapes: the config file holds a mapping, while
    `agent_config_payload` renders the section's entries as the entries startup built, so
    the reload candidate hands back what startup produced. Both shapes must give the same
    result, otherwise the payload round trip breaks for the structured list.
    """
    if isinstance(entry, RepositoryContextSourceConfig):
        return entry
    return _build_model(
        RepositoryContextSourceConfig,
        path=_get_str_or_default(entry, "path"),
        **_configured(entry, _SOURCE_ENTRY_KEYS),
    )


def _build_repository_context_config(cfg: dict[str, Any]) -> RepositoryContextConfig:
    """Build RepositoryContextConfig from a raw config dict.

    Unconfigured keys take the dataclass defaults, which keeps the section inert
    until the owner sets values; the limit and authority rules are row 2's validators.
    """
    sources = _get_entry_list(cfg, "repository_context_sources")
    return _build_model(
        RepositoryContextConfig,
        repository_context_sources=[_build_source_entry(entry) for entry in sources],
        **_configured(cfg, _REPOSITORY_CONTEXT_KEYS),
    )


def _build_approval_config(cfg: dict[str, Any]) -> ApprovalConfig:
    """Build ApprovalConfig from a raw config dict.

    Agentcfg003 REQ-005: the removed per-tool maps are not built here; a stale
    key in the config is rejected as an unknown key by ProductionConfigValidator
    (REQ-011).
    """
    allowed_root = _get_str_or_default(cfg, "allowed_root")
    if not allowed_root.strip():
        raise ConfigReloadValidationError(
            "allowed_root is empty or absent; an empty value would disable the path jail"
        )
    return _build_model(
        ApprovalConfig,
        allowed_root=allowed_root,
        **_configured(cfg, _APPROVAL_KEYS),
    )


def _build_capacity_config(cfg: dict[str, Any]) -> CapacityThresholds:
    """Build CapacityThresholds from the capacity keys of the raw config dict.

    The capacity keys are top-level keys of the file the process owns, not a table: the
    field registry validates one field at a time, so a threshold change has to be
    expressible as one key in a `/reload` payload (amem006 REQ-003). An absent key stays
    `None`, which is unconfigured and assigns no level (UNK-01). The typed builder lives
    in the DB layer that owns the keys, and this module reads no configuration file.
    """
    return build_capacity_thresholds(cfg)


def _build_diagnostics_config(cfg: dict[str, Any]) -> DiagnosticsConfig:
    """Build DiagnosticsConfig from a raw config dict's [diagnostics] table."""
    diagnostics_raw = _get_dict(cfg, "diagnostics") or {}
    raw_sf = diagnostics_raw.get("sensitive_fields", [])
    # An absent key builds an empty set, not the dataclass default. A wrong type is
    # refused, because ignoring it would leave the named fields unredacted.
    # A config reload hands the built frozenset back to this builder.
    if not isinstance(raw_sf, list | frozenset) or not all(
        isinstance(f, str) for f in raw_sf
    ):
        raise ValueError(
            "diagnostics.sensitive_fields must be a list of strings, "
            f"got {type(raw_sf).__name__}"
        )
    sensitive_fields = frozenset(raw_sf)
    return _build_model(
        DiagnosticsConfig,
        **_configured(diagnostics_raw, _DIAGNOSTICS_KEYS),
        sensitive_fields=sensitive_fields,
    )
