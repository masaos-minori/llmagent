#!/usr/bin/env python3
"""scripts/agent/config_section_builders.py — Default-resolution helpers and per-section config builders.

Owns the key-reading half of agent config construction: `_or_default`,
`_get_or_default`, `_get_str_or_default`, `_get_entry_list`, `_derive_budget_values`,
`_validate_dry_run_tools`, `_build_model`, and the `_build_*_config` functions for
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
from collections.abc import Callable
from typing import Any

from db.config import CapacityThresholds, build_capacity_thresholds
from shared.config_field_types import strict_list
from shared.memory_defaults import (
    MEMORY_DEDUP_THRESHOLD,
    MEMORY_EMBED_TIMEOUT_SEC,
    MEMORY_FTS_LIMIT,
    MEMORY_MAX_CONTENT_CHARS,
    MEMORY_MAX_EVENTS_PER_SESSION,
    MEMORY_MAX_INJECT_EPISODIC,
    MEMORY_RECENCY_DAYS,
    MEMORY_RRF_K,
)

from agent.config_dataclasses import (
    ApprovalConfig,
    DiagnosticsConfig,
    LLMConfig,
    MemoryConfig,
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
    ToolConfig,
)
from agent.constants import (
    _DEFAULT_PLAN_BLOCKED_TOOLS,
    _DEFAULT_PROTECTED_PATHS,
    _DEFAULT_SHELL_SAFE_PREFIXES,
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


def _or_default[T](value: T | None, default: T) -> T:
    """Return *default* when a config value supplies nothing.

    Nothing means an absent key (the typed getters report None) or an explicit
    empty string: every builder treats the two the same way.
    """
    if value is None or value == "":
        return default
    return value


def _get_or_default(
    cfg: dict[str, Any],
    key: str,
    getter: Callable[[dict[str, Any], str], Any],
    default: Any,
) -> Any:
    """Extract a value from cfg using *getter*, falling back to *default* when unset.

    Unset means the key is absent or the value is an empty string; see `_or_default`.
    """
    return _or_default(getter(cfg, key), default)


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


def get_str_or_default(cfg: dict[str, Any], key: str, default: str = "") -> str:
    """Public wrapper around ``_get_str_or_default`` for cross-module use."""
    return _get_str_or_default(cfg, key, default)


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
        llm_url=_get_str_or_default(cfg, "llm_url"),
        http_timeout=_get_or_default(cfg, "http_timeout", _get_float, 30.0),
        llm_retry_base_delay=_get_or_default(
            cfg, "llm_retry_base_delay", _get_float, 1.0
        ),
        sse_heartbeat_timeout=_get_or_default(
            cfg, "sse_heartbeat_timeout", _get_float, 30.0
        ),
        sse_malformed_retry=_get_or_default(cfg, "sse_malformed_retry", _get_int, 2),
        sse_reconnect_max=_get_or_default(cfg, "sse_reconnect_max", _get_int, 1),
        llm_stream_retry_on_heartbeat_timeout=_get_or_default(
            cfg, "llm_stream_retry_on_heartbeat_timeout", _get_bool, True
        ),
        llm_stream_retry_on_malformed_chunk=_get_or_default(
            cfg, "llm_stream_retry_on_malformed_chunk", _get_bool, False
        ),
        llm_temperature=_get_or_default(cfg, "llm_temperature", _get_float, 0.2),
        llm_max_tokens=_get_or_default(cfg, "llm_max_tokens", _get_int, 1024),
        title_llm_temperature=_get_or_default(
            cfg, "title_llm_temperature", _get_float, 0.1
        ),
        title_llm_max_tokens=_get_or_default(cfg, "title_llm_max_tokens", _get_int, 20),
        llm_compress_temperature=_get_or_default(
            cfg, "llm_compress_temperature", _get_float, 0.3
        ),
        llm_compress_max_tokens=_get_or_default(
            cfg, "llm_compress_max_tokens", _get_int, 300
        ),
        tokenize_url=_get_str_or_default(cfg, "tokenize_url"),
        context_token_limit=_get_or_default(cfg, "context_token_limit", _get_int, 0),
        llm_context_window_tokens=window,
        llm_response_reserve_tokens=reserve,
        llm_safety_margin_tokens=margin,
        context_char_limit=_get_or_default(cfg, "context_char_limit", _get_int, 8000),
        context_compress_turns=_get_or_default(
            cfg, "context_compress_turns", _get_int, 4
        ),
        history_protect_turns=_get_or_default(
            cfg, "history_protect_turns", _get_int, 2
        ),
        budget_warn_ratio=_get_or_default(cfg, "budget_warn_ratio", _get_float, 0.8),
    )


def _build_tool_config(cfg: dict[str, Any]) -> ToolConfig:
    """Build ToolConfig from a raw config dict."""
    return _build_model(
        ToolConfig,
        serial_tool_calls=_get_or_default(cfg, "serial_tool_calls", _get_bool, False),
        tool_dedup_max_repeats=_get_or_default(
            cfg, "tool_dedup_max_repeats", _get_int, 3
        ),
        tool_cycle_detect_window=_get_or_default(
            cfg, "tool_cycle_detect_window", _get_int, 2
        ),
        tool_error_max_consecutive=_get_or_default(
            cfg, "tool_error_max_consecutive", _get_int, 3
        ),
        tool_error_retry_max=_get_or_default(cfg, "tool_error_retry_max", _get_int, 1),
        tool_unavailable_repeat_max_repeats=_get_or_default(
            cfg, "tool_unavailable_repeat_max_repeats", _get_int, 0
        ),
        progress_stagnation_window=_get_or_default(
            cfg, "progress_stagnation_window", _get_int, 3
        ),
        tool_empty_result_max_repeats=_get_or_default(
            cfg, "tool_empty_result_max_repeats", _get_int, 0
        ),
        tool_concurrency_limits=_get_or_default(
            cfg, "tool_concurrency_limits", _get_dict, {}
        ),
        masked_fields=_get_or_default(
            cfg, "masked_fields", _get_list, ["content", "old_text", "new_text"]
        ),
        plan_blocked_tools=_get_or_default(
            cfg, "plan_blocked_tools", _get_list, list(_DEFAULT_PLAN_BLOCKED_TOOLS)
        ),
        max_tool_turns=_get_or_default(cfg, "max_tool_turns", _get_int, 5),
        tool_result_max_llm_chars=_get_or_default(
            cfg, "tool_result_max_llm_chars", _get_int, 8000
        ),
        tool_results_turn_max_chars=_get_or_default(
            cfg, "tool_results_turn_max_chars", _get_int, 50000
        ),
        allowed_tools=_get_or_default(cfg, "allowed_tools", _get_list, []),
        tool_policy_mode=_get_or_default(
            cfg, "tool_policy_mode", _get_str, "explicit_allowlist"
        ),
        disabled_tools=_get_or_default(cfg, "disabled_tools", _get_list, []),
    )


def _build_memory_config(cfg: dict[str, Any]) -> MemoryConfig:
    """Build MemoryConfig from a raw config dict."""
    use_memory_layer = _get_or_default(cfg, "use_memory_layer", _get_bool, True)
    memory_max_inject_episodic = _get_or_default(
        cfg, "memory_max_inject_episodic", _get_int, MEMORY_MAX_INJECT_EPISODIC
    )
    memory_max_content_chars = _get_or_default(
        cfg, "memory_max_content_chars", _get_int, MEMORY_MAX_CONTENT_CHARS
    )
    memory_embed_enabled = _get_or_default(cfg, "memory_embed_enabled", _get_bool, True)
    memory_embed_url = _get_str_or_default(cfg, "memory_embed_url")
    memory_dedup_threshold = _get_or_default(
        cfg, "memory_dedup_threshold", _get_float, MEMORY_DEDUP_THRESHOLD
    )
    memory_embed_timeout_sec = _get_or_default(
        cfg, "memory_embed_timeout_sec", _get_float, MEMORY_EMBED_TIMEOUT_SEC
    )
    memory_embed_dim = _get_or_default(cfg, "memory_embed_dim", _get_int, 1024)
    memory_fts_limit = _get_or_default(
        cfg, "memory_fts_limit", _get_int, MEMORY_FTS_LIMIT
    )
    memory_rrf_k = _get_or_default(cfg, "memory_rrf_k", _get_int, MEMORY_RRF_K)
    memory_recency_days = _get_or_default(
        cfg, "memory_recency_days", _get_float, MEMORY_RECENCY_DAYS
    )
    memory_local_only = _get_or_default(cfg, "memory_local_only", _get_bool, False)
    memory_max_events_per_session = _get_or_default(
        cfg, "memory_max_events_per_session", _get_int, MEMORY_MAX_EVENTS_PER_SESSION
    )
    # An absent key keeps the approved policy, so this mapping default is the same
    # table the MemoryConfig factory carries (Plan row 2); values are checked by the
    # validators, not here (REQ-004).
    memory_episodic_retention_periods = _get_or_default(
        cfg,
        "memory_episodic_retention_periods",
        _get_dict,
        {
            "failure": 180,
            "resolution": 180,
            "review_finding": 180,
            "investigation_result": 90,
            "work_result": 90,
            "decision_history": 365,
        },
    )
    memory_episodic_retention_batch_size = _get_or_default(
        cfg, "memory_episodic_retention_batch_size", _get_int, 500
    )
    memory_episodic_retention_max_rows_per_cycle = _get_or_default(
        cfg, "memory_episodic_retention_max_rows_per_cycle", _get_int, 1000
    )
    memory_episodic_retention_importance_threshold = _get_or_default(
        cfg, "memory_episodic_retention_importance_threshold", _get_float, 0.8
    )
    memory_episodic_retention_recurrence_step = _get_or_default(
        cfg, "memory_episodic_retention_recurrence_step", _get_int, 0
    )
    return _build_model(
        MemoryConfig,
        use_memory_layer=use_memory_layer,
        memory_max_inject_episodic=memory_max_inject_episodic,
        memory_max_content_chars=memory_max_content_chars,
        memory_embed_enabled=memory_embed_enabled,
        memory_embed_url=memory_embed_url,
        memory_embed_dim=memory_embed_dim,
        memory_dedup_threshold=memory_dedup_threshold,
        memory_embed_timeout_sec=memory_embed_timeout_sec,
        memory_fts_limit=memory_fts_limit,
        memory_rrf_k=memory_rrf_k,
        memory_recency_days=memory_recency_days,
        memory_local_only=memory_local_only,
        memory_max_events_per_session=memory_max_events_per_session,
        memory_episodic_retention_periods=memory_episodic_retention_periods,
        memory_episodic_retention_batch_size=memory_episodic_retention_batch_size,
        memory_episodic_retention_max_rows_per_cycle=(
            memory_episodic_retention_max_rows_per_cycle
        ),
        memory_episodic_retention_importance_threshold=(
            memory_episodic_retention_importance_threshold
        ),
        memory_episodic_retention_recurrence_step=(
            memory_episodic_retention_recurrence_step
        ),
    )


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
        required=_get_or_default(entry, "required", _get_bool, False),
        authority=_get_str_or_default(entry, "authority", "observed"),
        max_chars=_get_or_default(entry, "max_chars", _get_int, 0),
    )


def _build_repository_context_config(cfg: dict[str, Any]) -> RepositoryContextConfig:
    """Build RepositoryContextConfig from a raw config dict.

    Unconfigured keys fall back to the dataclass defaults, which keeps the section inert
    until the owner sets values; the limit and authority rules are row 2's validators.
    """
    sources = _get_entry_list(cfg, "repository_context_sources")
    return _build_model(
        RepositoryContextConfig,
        repository_context_enabled=_get_or_default(
            cfg, "repository_context_enabled", _get_bool, False
        ),
        repository_context_sources=[_build_source_entry(entry) for entry in sources],
        repository_context_max_files=_get_or_default(
            cfg, "repository_context_max_files", _get_int, 0
        ),
        repository_context_max_total_chars=_get_or_default(
            cfg, "repository_context_max_total_chars", _get_int, 0
        ),
        repository_context_reload_behavior=_get_str_or_default(
            cfg, "repository_context_reload_behavior", "atomic_candidate"
        ),
    )


def _build_approval_config(cfg: dict[str, Any]) -> ApprovalConfig:
    """Build ApprovalConfig from a raw config dict.

    Agentcfg003 REQ-005: the removed per-tool maps are not built here; a stale
    key in the config is rejected as an unknown key by ProductionConfigValidator
    (REQ-011).
    """
    approval_protected_paths = _get_or_default(
        cfg, "approval_protected_paths", _get_list, list(_DEFAULT_PROTECTED_PATHS)
    )
    approval_high_risk_branches = _get_or_default(
        cfg, "approval_high_risk_branches", _get_list, ["main", "master"]
    )
    approval_shell_safe_prefixes = _get_or_default(
        cfg,
        "approval_shell_safe_prefixes",
        _get_list,
        list(_DEFAULT_SHELL_SAFE_PREFIXES),
    )
    allowed_root = _get_str_or_default(cfg, "allowed_root")
    if not allowed_root.strip():
        raise ConfigReloadValidationError(
            "allowed_root is empty or absent; an empty value would disable the path jail"
        )
    approval_github_allowed_repos = _get_or_default(
        cfg, "approval_github_allowed_repos", _get_list, []
    )
    gitops_push_blocked = _get_or_default(cfg, "gitops_push_blocked", _get_bool, False)
    approval_medium_preview_fallback = _get_or_default(
        cfg, "approval_medium_preview_fallback", _get_bool, True
    )
    return _build_model(
        ApprovalConfig,
        approval_protected_paths=approval_protected_paths,
        approval_high_risk_branches=approval_high_risk_branches,
        approval_shell_safe_prefixes=approval_shell_safe_prefixes,
        allowed_root=allowed_root,
        approval_github_allowed_repos=approval_github_allowed_repos,
        gitops_push_blocked=gitops_push_blocked,
        approval_medium_preview_fallback=approval_medium_preview_fallback,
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
    encryption_key = _get_str_or_default(diagnostics_raw, "encryption_key")
    retention_days = _get_or_default(diagnostics_raw, "retention_days", _get_int, 30)
    raw_sf = diagnostics_raw.get("sensitive_fields", [])
    # A non-list value means "no sensitive fields"; it is not a validation error.
    sensitive_fields = frozenset(raw_sf) if isinstance(raw_sf, list) else frozenset()
    return _build_model(
        DiagnosticsConfig,
        encryption_key=encryption_key,
        retention_days=retention_days,
        sensitive_fields=sensitive_fields,
    )
