"""scripts/agent/services/config_validators.py

Validation functions extracted from config_dataclasses.py __post_init__ methods.

Each function validates a single field or cross-field invariant on its
corresponding dataclass instance.  The dataclass module imports these at
runtime so the original API surface stays unchanged.

Every validator composes the declared type rule from shared.config_field_types
before its range rule (REQ-001), so the reload path rejects a wrong-typed value
with the same message the startup builders produce.  A type-rule error names the
field path and the rule and never includes the configured value, which can carry
a path or a token (REQ-011); the range rules keep their numeric wording because
the values they echo are numbers, not secrets.

The field path is the config key name, the same string ``typed_validators``
passes to the primitives, because registry field names are unique across sections
and identical text on both paths is what AC-1 pins.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Mapping
from pathlib import PurePath
from typing import TYPE_CHECKING, Any

from cryptography.fernet import Fernet
from db.config import CAPACITY_THRESHOLD_PAIRS, CapacityThresholds
from shared.capacity_metrics import check_pair_direction
from shared.config_field_types import (
    strict_bool,
    strict_float,
    strict_int,
    strict_mapping,
    strict_str,
    strict_str_list,
)
from shared.memory_defaults import MEMORY_MAX_CONTENT_CHARS

if TYPE_CHECKING:
    from agent.config_dataclasses import (
        ApprovalConfig,
        DiagnosticsConfig,
        LLMConfig,
        MemoryConfig,
        RepositoryContextConfig,
        ToolConfig,
    )

# Re-exported constant so validators can reference it without circular import
LLM_TEMPERATURE_MAX = 2.0

# Bounds for the derived budget values (the plan amem007 recommendation, pending
# maintainer confirmation): the response reserve cap and the safety margin minimum.
LLM_RESPONSE_RESERVE_MAX = 8192
LLM_SAFETY_MARGIN_MIN = 512


def _require_non_negative(name: str, value: float) -> None:
    """Require value >= 0."""
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")


def _require_at_least(name: str, value: float, minimum: float) -> None:
    """Require value >= minimum."""
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def _require_positive(name: str, value: float) -> None:
    """Require value > 0."""
    if value <= 0:
        raise ValueError(f"{name} must be > 0, got {value}")


def _require_at_most(name: str, value: float, maximum: float) -> None:
    """Require value <= maximum."""
    if value > maximum:
        raise ValueError(f"{name} must be <= {maximum}, got {value}")


def validate_llm_context_watermarks(cfg: LLMConfig) -> None:
    """Validate 0 < context_low_watermark < context_high_watermark <= 1."""
    high = strict_float(cfg.context_high_watermark, "context_high_watermark")
    low = strict_float(cfg.context_low_watermark, "context_low_watermark")
    if not 0.0 < low < high <= 1.0:
        raise ValueError(
            "context watermarks must satisfy 0 < context_low_watermark"
            " < context_high_watermark <= 1.0"
        )


def validate_llm_context_protected_tokens(cfg: LLMConfig) -> None:
    """Validate that context_protected_tokens is a non-negative int."""
    _require_non_negative(
        "context_protected_tokens",
        strict_int(cfg.context_protected_tokens, "context_protected_tokens"),
    )


def validate_llm_budget_warn_ratio(cfg: LLMConfig) -> None:
    """Validate that budget_warn_ratio is in (0.0, 1.0]."""
    ratio = strict_float(cfg.budget_warn_ratio, "budget_warn_ratio")
    if not 0.0 < ratio <= 1.0:
        raise ValueError("budget_warn_ratio must be in (0.0, 1.0]")


def validate_llm_retry_base_delay(cfg: LLMConfig) -> None:
    """Validate that llm_retry_base_delay is positive."""
    _require_positive(
        "llm_retry_base_delay",
        strict_float(cfg.llm_retry_base_delay, "llm_retry_base_delay"),
    )


def validate_llm_temperature(cfg: LLMConfig) -> None:
    """Validate that llm_temperature is in [0.0, LLM_TEMPERATURE_MAX]."""
    temperature = strict_float(cfg.llm_temperature, "llm_temperature")
    if not 0.0 <= temperature <= LLM_TEMPERATURE_MAX:
        raise ValueError(
            f"llm_temperature must be in [0.0, {LLM_TEMPERATURE_MAX}], got {temperature}"
        )


def validate_llm_max_tokens(cfg: LLMConfig) -> None:
    """Validate that llm_max_tokens is at least 1 and within a configured window.

    The upper bound is llm_context_window_tokens when it is a configured int. A None
    window is the automatic-value marker, so the cap is skipped; a malformed window
    value (including a non-positive int) is refused by
    validate_llm_context_window_tokens, not here.
    """
    max_tokens = strict_int(cfg.llm_max_tokens, "llm_max_tokens")
    _require_at_least("llm_max_tokens", max_tokens, 1)
    window = cfg.llm_context_window_tokens
    if isinstance(window, int) and not isinstance(window, bool) and window > 0:
        _require_at_most("llm_max_tokens", max_tokens, window)


def validate_llm_sse_heartbeat_timeout(cfg: LLMConfig) -> None:
    """Validate that sse_heartbeat_timeout is non-negative."""
    _require_non_negative(
        "sse_heartbeat_timeout",
        strict_float(cfg.sse_heartbeat_timeout, "sse_heartbeat_timeout"),
    )


def validate_llm_sse_malformed_retry(cfg: LLMConfig) -> None:
    """Validate that sse_malformed_retry is a non-negative int."""
    _require_non_negative(
        "sse_malformed_retry",
        strict_int(cfg.sse_malformed_retry, "sse_malformed_retry"),
    )


def validate_llm_sse_reconnect_max(cfg: LLMConfig) -> None:
    """Validate that sse_reconnect_max is a non-negative int."""
    _require_non_negative(
        "sse_reconnect_max", strict_int(cfg.sse_reconnect_max, "sse_reconnect_max")
    )


def validate_llm_context_window_tokens(cfg: LLMConfig) -> None:
    """Validate that llm_context_window_tokens is a positive int when configured.

    None is the automatic-value marker, so it is not a value to validate here; the
    model context window is required by the budget model, which is where an unset
    window becomes a fail-closed condition (REQ-003).
    """
    if cfg.llm_context_window_tokens is None:
        return
    _require_positive(
        "llm_context_window_tokens",
        strict_int(cfg.llm_context_window_tokens, "llm_context_window_tokens"),
    )


def validate_llm_response_reserve_tokens(cfg: LLMConfig) -> None:
    """Validate the response reserve rule for llm_response_reserve_tokens.

    None is the automatic-value marker; a configured value must be positive and
    within the recorded cap (REQ-004).
    """
    if cfg.llm_response_reserve_tokens is None:
        return
    reserve = strict_int(cfg.llm_response_reserve_tokens, "llm_response_reserve_tokens")
    _require_positive("llm_response_reserve_tokens", reserve)
    if reserve > LLM_RESPONSE_RESERVE_MAX:
        raise ValueError(
            f"llm_response_reserve_tokens must be <= {LLM_RESPONSE_RESERVE_MAX}, "
            f"got {reserve}"
        )


def validate_llm_reserve_covers_max_tokens(cfg: LLMConfig) -> None:
    """Validate that a configured reserve holds the longest allowed response.

    None is the automatic-value marker, so only a resolved reserve is compared.
    """
    reserve = cfg.llm_response_reserve_tokens
    if reserve is not None and reserve < cfg.llm_max_tokens:
        raise ValueError(
            f"llm_response_reserve_tokens must be >= llm_max_tokens "
            f"({cfg.llm_max_tokens}), got {reserve}"
        )


def validate_llm_safety_margin_tokens(cfg: LLMConfig) -> None:
    """Validate the safety margin rule for llm_safety_margin_tokens.

    None is the automatic-value marker; a configured value must be at least the
    recorded minimum, which is positive, so no zero-as-disabled meaning is read
    here (REQ-004).
    """
    if cfg.llm_safety_margin_tokens is None:
        return
    _require_at_least(
        "llm_safety_margin_tokens",
        strict_int(cfg.llm_safety_margin_tokens, "llm_safety_margin_tokens"),
        LLM_SAFETY_MARGIN_MIN,
    )


_AGENT_REFINER_KEYS = (
    "use_refiner",
    "refiner_max_tokens",
    "refiner_timeout",
    "refiner_max_chars_per_chunk",
)


def check_agent_refiner_keys(raw_cfg: Mapping[str, Any]) -> list[str]:
    """Return an error when config/agent.toml still carries refiner keys.

    The refiner runs inside the rag-pipeline MCP server and is configured only in
    config/rag_pipeline_mcp_server.toml (ADR-002); an Agent-side value would be
    silently ignored.
    """
    found = [k for k in _AGENT_REFINER_KEYS if k in raw_cfg]
    if not found:
        return []
    return [
        f"config/agent.toml: {', '.join(found)} is not an Agent setting; "
        "the refiner is configured in config/rag_pipeline_mcp_server.toml"
    ]


def validate_tool_dedup_max_repeats(cfg: ToolConfig) -> None:
    """Validate that tool_dedup_max_repeats is at least 1."""
    _require_at_least(
        "tool_dedup_max_repeats",
        strict_int(cfg.tool_dedup_max_repeats, "tool_dedup_max_repeats"),
        1,
    )


def validate_tool_cycle_detect_window(cfg: ToolConfig) -> None:
    """Validate that tool_cycle_detect_window is a non-negative int."""
    _require_non_negative(
        "tool_cycle_detect_window",
        strict_int(cfg.tool_cycle_detect_window, "tool_cycle_detect_window"),
    )


def validate_tool_error_max_consecutive(cfg: ToolConfig) -> None:
    """Validate that tool_error_max_consecutive is a non-negative int."""
    _require_non_negative(
        "tool_error_max_consecutive",
        strict_int(cfg.tool_error_max_consecutive, "tool_error_max_consecutive"),
    )


def validate_tool_error_retry_max(cfg: ToolConfig) -> None:
    """Validate that tool_error_retry_max is a non-negative int."""
    _require_non_negative(
        "tool_error_retry_max",
        strict_int(cfg.tool_error_retry_max, "tool_error_retry_max"),
    )


def validate_progress_stagnation_window(cfg: ToolConfig) -> None:
    """Validate that progress_stagnation_window is a non-negative int."""
    _require_non_negative(
        "progress_stagnation_window",
        strict_int(cfg.progress_stagnation_window, "progress_stagnation_window"),
    )


def validate_allowed_tools(cfg: ToolConfig) -> None:
    """Validate that allowed_tools is a list of strings (an empty list is valid)."""
    strict_str_list(cfg.allowed_tools, "allowed_tools", allow_empty=True)


def validate_tool_policy_mode(cfg: ToolConfig) -> None:
    """Validate that tool_policy_mode is one of the allowed enum values."""
    strict_str(cfg.tool_policy_mode, "tool_policy_mode")
    if cfg.tool_policy_mode not in {"discovered", "explicit_allowlist"}:
        raise ValueError(
            "tool_policy_mode must be 'discovered' or 'explicit_allowlist'"
        )


def validate_disabled_tools(cfg: ToolConfig) -> None:
    """Validate that disabled_tools is a list of registered tool names."""
    tools = strict_str_list(cfg.disabled_tools, "disabled_tools", allow_empty=True)
    try:
        from shared.tool_registry import get_registry

        known = set(get_registry().get_all_tool_names())
    except ImportError as exc:
        msg = (
            "Tool registry resolution failed: cannot determine authoritative "
            "tool set for disabled_tools validation"
        )
        raise ValueError(msg) from exc
    unknown = [t for t in tools if t not in known]
    if unknown:
        raise ValueError(
            f"disabled_tools references unregistered tool names: {unknown!r}"
        )


def validate_memory_fts_limit(cfg: MemoryConfig) -> None:
    """Validate that memory_fts_limit is at least 1."""
    _require_at_least(
        "memory_fts_limit",
        strict_int(cfg.memory_fts_limit, "memory_fts_limit"),
        1,
    )


def validate_memory_rrf_k(cfg: MemoryConfig) -> None:
    """Validate that memory_rrf_k is at least 1."""
    _require_at_least("memory_rrf_k", strict_int(cfg.memory_rrf_k, "memory_rrf_k"), 1)


def validate_memory_embed_dim(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_dim is at least 1."""
    _require_at_least(
        "memory_embed_dim",
        strict_int(cfg.memory_embed_dim, "memory_embed_dim"),
        1,
    )


def validate_memory_recency_days(cfg: MemoryConfig) -> None:
    """Validate that memory_recency_days is positive."""
    _require_positive(
        "memory_recency_days",
        strict_float(cfg.memory_recency_days, "memory_recency_days"),
    )


def validate_memory_max_inject_episodic(cfg: MemoryConfig) -> None:
    """Validate that memory_max_inject_episodic is a non-negative int."""
    _require_non_negative(
        "memory_max_inject_episodic",
        strict_int(cfg.memory_max_inject_episodic, "memory_max_inject_episodic"),
    )


def validate_memory_max_content_chars(cfg: MemoryConfig) -> None:
    """Validate memory_max_content_chars is an int in 1..MEMORY_MAX_CONTENT_CHARS.

    A stored event's content is truncated at the schema limit, so a larger configured
    value would be accepted and silently ineffective.
    """
    value = strict_int(cfg.memory_max_content_chars, "memory_max_content_chars")
    _require_positive("memory_max_content_chars", value)
    if value > MEMORY_MAX_CONTENT_CHARS:
        raise ValueError(
            f"memory_max_content_chars must be <= {MEMORY_MAX_CONTENT_CHARS} "
            f"(the stored event content limit), got {value}"
        )


def validate_memory_embed_timeout_sec(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_timeout_sec is positive."""
    _require_positive(
        "memory_embed_timeout_sec",
        strict_float(cfg.memory_embed_timeout_sec, "memory_embed_timeout_sec"),
    )


def validate_memory_embed_query_max_chars(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_query_max_chars is a positive int."""
    _require_positive(
        "memory_embed_query_max_chars",
        strict_int(cfg.memory_embed_query_max_chars, "memory_embed_query_max_chars"),
    )


def validate_memory_episodic_retention_periods(cfg: MemoryConfig) -> None:
    """Validate that each retention period is an int of at least 1."""
    field_path = "memory_episodic_retention_periods"
    periods = strict_mapping(
        cfg.memory_episodic_retention_periods, field_path, allow_empty=True
    )
    for key, period in periods.items():
        item_path = f"{field_path}[{key!r}]"
        _require_at_least(item_path, strict_int(period, item_path), 1)


def validate_memory_episodic_retention_batch_size(cfg: MemoryConfig) -> None:
    """Validate that retention batch size is at least 1 and within the cycle bound."""
    field_path = "memory_episodic_retention_batch_size"
    batch = strict_int(cfg.memory_episodic_retention_batch_size, field_path)
    _require_at_least(field_path, batch, 1)
    cycle_field = "memory_episodic_retention_max_rows_per_cycle"
    cycle = strict_int(cfg.memory_episodic_retention_max_rows_per_cycle, cycle_field)
    if batch > cycle:
        raise ValueError(
            f"{field_path} must be <= {cycle_field}, got {batch} > {cycle}"
        )


def validate_memory_episodic_retention_max_rows_per_cycle(cfg: MemoryConfig) -> None:
    """Validate that the per-cycle bound is at least 1."""
    _require_at_least(
        "memory_episodic_retention_max_rows_per_cycle",
        strict_int(
            cfg.memory_episodic_retention_max_rows_per_cycle,
            "memory_episodic_retention_max_rows_per_cycle",
        ),
        1,
    )


def validate_memory_episodic_retention_importance_threshold(cfg: MemoryConfig) -> None:
    """Validate that the importance threshold is a positive float within 0.0 to 1.0."""
    field_path = "memory_episodic_retention_importance_threshold"
    threshold = strict_float(
        cfg.memory_episodic_retention_importance_threshold, field_path
    )
    _require_positive(field_path, threshold)
    if threshold > 1.0:
        raise ValueError(f"{field_path} must be <= 1.0, got {threshold}")


def validate_memory_episodic_retention_recurrence_step(cfg: MemoryConfig) -> None:
    """Validate that the recurrence step is an int of at least 0 (0 extends nothing)."""
    _require_non_negative(
        "memory_episodic_retention_recurrence_step",
        strict_int(
            cfg.memory_episodic_retention_recurrence_step,
            "memory_episodic_retention_recurrence_step",
        ),
    )


def validate_memory_max_events_per_session(cfg: MemoryConfig) -> None:
    """Validate that memory_max_events_per_session is at least 1."""
    _require_at_least(
        "memory_max_events_per_session",
        strict_int(cfg.memory_max_events_per_session, "memory_max_events_per_session"),
        1,
    )


def validate_diagnostics_encryption_key(cfg: DiagnosticsConfig) -> None:
    """Validate encryption_key is a valid Fernet key when configured (empty = disabled)."""
    key = strict_str(cfg.encryption_key, "encryption_key", allow_empty=True)
    if not key:
        return
    try:
        Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise ValueError(f"encryption_key is not a valid Fernet key: {exc}") from exc


def validate_diagnostics_retention_days(cfg: DiagnosticsConfig) -> None:
    """Validate retention_days is an int (<= 0 disables purge).

    The rule is the shared int rule (bool rejected); the wording is kept because
    ``tests/agent/test_config_dataclasses.py`` pins it and the field is not a
    registry entry, so the parity contract does not reach it.
    """
    if isinstance(cfg.retention_days, bool) or not isinstance(cfg.retention_days, int):
        raise ValueError(
            f"retention_days must be an int, got {type(cfg.retention_days).__name__}"
        )


def validate_diagnostics_sensitive_fields(cfg: DiagnosticsConfig) -> None:
    """Validate sensitive_fields is a frozenset of strings."""
    fields = cfg.sensitive_fields
    if not isinstance(fields, frozenset) or not all(
        isinstance(field, str) for field in fields
    ):
        raise ValueError("sensitive_fields must be a frozenset of strings")


def validate_allowed_root(cfg: ApprovalConfig) -> None:
    """Validate that allowed_root is a non-empty absolute path.

    An empty value would disable the path jail.
    """
    root = strict_str(cfg.allowed_root, "allowed_root", allow_empty=True)
    if not root.strip():
        raise ValueError(
            "allowed_root must not be empty; an empty value disables the path jail"
        )
    if not PurePath(root).is_absolute():
        raise ValueError("allowed_root must be an absolute path")


def validate_llm_http_timeout(cfg: LLMConfig) -> None:
    """Validate that http_timeout is positive."""
    _require_positive("http_timeout", strict_float(cfg.http_timeout, "http_timeout"))


def validate_tool_max_tool_turns(cfg: ToolConfig) -> None:
    """Validate that max_tool_turns is positive."""
    _require_positive(
        "max_tool_turns", strict_int(cfg.max_tool_turns, "max_tool_turns")
    )


def validate_tool_result_max_llm_tokens(cfg: ToolConfig) -> None:
    """Validate that tool_result_max_llm_tokens is positive."""
    _require_positive(
        "tool_result_max_llm_tokens",
        strict_int(cfg.tool_result_max_llm_tokens, "tool_result_max_llm_tokens"),
    )


# Validators for the registry entries that had none (REQ-010). They are named
# after the field they validate, matching the existing convention.


def validate_llm_url(cfg: LLMConfig) -> None:
    """Validate that llm_url is a string (an empty value means no LLM endpoint)."""
    strict_str(cfg.llm_url, "llm_url", allow_empty=True)


def validate_llm_stream_retry_on_heartbeat_timeout(cfg: LLMConfig) -> None:
    """Validate that llm_stream_retry_on_heartbeat_timeout is a bool."""
    strict_bool(
        cfg.llm_stream_retry_on_heartbeat_timeout,
        "llm_stream_retry_on_heartbeat_timeout",
    )


def validate_llm_stream_retry_on_malformed_chunk(cfg: LLMConfig) -> None:
    """Validate that llm_stream_retry_on_malformed_chunk is a bool."""
    strict_bool(
        cfg.llm_stream_retry_on_malformed_chunk,
        "llm_stream_retry_on_malformed_chunk",
    )


def validate_serial_tool_calls(cfg: ToolConfig) -> None:
    """Validate that serial_tool_calls is a bool."""
    strict_bool(cfg.serial_tool_calls, "serial_tool_calls")


def validate_plan_blocked_tools(cfg: ToolConfig) -> None:
    """Validate that plan_blocked_tools is a list of strings (an empty list is valid)."""
    strict_str_list(cfg.plan_blocked_tools, "plan_blocked_tools", allow_empty=True)


def validate_approval_protected_paths(cfg: ApprovalConfig) -> None:
    """Validate that approval_protected_paths is a list of strings (an empty list is valid)."""
    strict_str_list(
        cfg.approval_protected_paths,
        "approval_protected_paths",
        allow_empty=True,
    )


def validate_approval_high_risk_branches(cfg: ApprovalConfig) -> None:
    """Validate that approval_high_risk_branches is a list of strings (an empty list is valid)."""
    strict_str_list(
        cfg.approval_high_risk_branches,
        "approval_high_risk_branches",
        allow_empty=True,
    )


def validate_approval_shell_safe_prefixes(cfg: ApprovalConfig) -> None:
    """Validate that approval_shell_safe_prefixes is a list of strings.

    ``allow_empty`` applies at both levels: the tool policy skips an empty or
    whitespace-only prefix instead of failing startup, which
    ``tests/agent/test_tool_policy.py`` pins.
    """
    strict_str_list(
        cfg.approval_shell_safe_prefixes,
        "approval_shell_safe_prefixes",
        allow_empty=True,
    )


def validate_approval_github_allowed_repos(cfg: ApprovalConfig) -> None:
    """Validate that approval_github_allowed_repos is a list of strings (an empty list is valid)."""
    strict_str_list(
        cfg.approval_github_allowed_repos,
        "approval_github_allowed_repos",
        allow_empty=True,
    )


def validate_gitops_push_blocked(cfg: ApprovalConfig) -> None:
    """Validate that gitops_push_blocked is a bool."""
    strict_bool(cfg.gitops_push_blocked, "gitops_push_blocked")


def validate_approval_medium_preview_fallback(cfg: ApprovalConfig) -> None:
    """Validate that approval_medium_preview_fallback is a bool."""
    strict_bool(
        cfg.approval_medium_preview_fallback,
        "approval_medium_preview_fallback",
    )


def validate_memory_local_only(cfg: MemoryConfig) -> None:
    """Validate that memory_local_only is a bool."""
    strict_bool(cfg.memory_local_only, "memory_local_only")


def validate_memory_recall_unscoped(cfg: MemoryConfig) -> None:
    """Validate that memory_recall_unscoped is a bool."""
    strict_bool(cfg.memory_recall_unscoped, "memory_recall_unscoped")


def validate_memory_vector_max_distance(cfg: MemoryConfig) -> None:
    """Validate that memory_vector_max_distance is finite and not negative."""
    value = strict_float(cfg.memory_vector_max_distance, "memory_vector_max_distance")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"memory_vector_max_distance must be >= 0, got {value}")


def validate_use_memory_layer(cfg: MemoryConfig) -> None:
    """Validate that use_memory_layer is a bool."""
    strict_bool(cfg.use_memory_layer, "use_memory_layer")


def validate_memory_embed_enabled(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_enabled is a bool."""
    strict_bool(cfg.memory_embed_enabled, "memory_embed_enabled")


def validate_memory_embed_url(cfg: MemoryConfig) -> None:
    """Validate that memory_embed_url is a string.

    An empty value is a type-level pass: the cross-field rule that requires a
    non-empty endpoint when embedding is enabled lives in
    ``MemoryConfig.__post_init__``.
    """
    strict_str(cfg.memory_embed_url, "memory_embed_url", allow_empty=True)


# Approved authority values for a Repository Context source. Defined here because
# the validator that enforces the set is its only consumer (owner decision of
# 2026-12-01).
REPOSITORY_CONTEXT_AUTHORITIES: frozenset[str] = frozenset({"canonical", "observed"})


def _source_entry_value(entry: object, key: str) -> object:
    """Read one source-entry field in either shape the two paths deliver it.

    The startup builders pass the built ``RepositoryContextSourceConfig`` entry,
    while the reload candidate replaces the section with the raw config mapping,
    so both shapes have to reach the same rule (REQ-001, AC-1).
    """
    if isinstance(entry, Mapping):
        return entry.get(key)
    return getattr(entry, key, None)


def validate_repository_context_enabled(cfg: RepositoryContextConfig) -> None:
    """Validate that repository_context_enabled is a bool."""
    strict_bool(cfg.repository_context_enabled, "repository_context_enabled")


def validate_repository_context_sources(cfg: RepositoryContextConfig) -> None:
    """Validate the source list: entry shape, path, authority, and duplicates.

    An empty list is accepted only while the section is disabled; the registry
    entry's ``allow_empty=True`` is the single source of that decision. The container is
    the registry's ``RULE_LIST``, not this validator's. Messages name the key and the
    entry position, never the configured value (REQ-011).
    """
    sources = cfg.repository_context_sources
    if not sources:
        if cfg.repository_context_enabled:
            raise ValueError(
                "repository_context_sources must not be empty while "
                "repository_context_enabled is true"
            )
        return

    seen: set[str] = set()
    for index, entry in enumerate(sources):
        position = f"repository_context_sources.entry[{index}]"
        if not isinstance(entry, Mapping) and not dataclasses.is_dataclass(entry):
            raise ValueError(
                f"config key '{position}' must be dict, got {type(entry).__name__}"
            )
        path = strict_str(_source_entry_value(entry, "path"), f"{position}.path")
        if PurePath(path).is_absolute():
            raise ValueError(f"config key '{position}.path' must be a relative path")
        if path in seen:
            raise ValueError(f"config key '{position}' duplicates a configured path")
        seen.add(path)
        authority = strict_str(
            _source_entry_value(entry, "authority"), f"{position}.authority"
        )
        if authority not in REPOSITORY_CONTEXT_AUTHORITIES:
            raise ValueError(
                f"config key '{position}.authority' must be one of "
                f"{', '.join(sorted(REPOSITORY_CONTEXT_AUTHORITIES))}"
            )


def validate_repository_context_max_files(cfg: RepositoryContextConfig) -> None:
    """Validate that repository_context_max_files is a non-negative int.

    0 is the row 1 default and means "not configured", the same reading
    `validate_llm_context_protected_tokens` gives to 0, so only a negative value
    is rejected.
    """
    _require_non_negative(
        "repository_context_max_files",
        strict_int(cfg.repository_context_max_files, "repository_context_max_files"),
    )


def validate_repository_context_max_total_chars(cfg: RepositoryContextConfig) -> None:
    """Validate that repository_context_max_total_chars is a non-negative int.

    0 is the row 1 default and means "not configured"; only a negative value is
    rejected, so a section nobody has configured yet stays inert.
    """
    _require_non_negative(
        "repository_context_max_total_chars",
        strict_int(
            cfg.repository_context_max_total_chars, "repository_context_max_total_chars"
        ),
    )


def validate_repository_context_max_tokens(cfg: RepositoryContextConfig) -> None:
    """Validate that repository_context_max_tokens is a non-negative int."""
    _require_non_negative(
        "repository_context_max_tokens",
        strict_int(cfg.repository_context_max_tokens, "repository_context_max_tokens"),
    )


def validate_repository_context_reload_behavior(cfg: RepositoryContextConfig) -> None:
    """Validate that repository_context_reload_behavior is the approved value.

    The candidate-snapshot model is the only documented behavior, so the value set
    has one member and no merge step exists in the first implementation.
    """
    strict_str(
        cfg.repository_context_reload_behavior, "repository_context_reload_behavior"
    )
    if cfg.repository_context_reload_behavior != "atomic_candidate":
        raise ValueError(
            "repository_context_reload_behavior must be 'atomic_candidate'"
        )


def validate_capacity_thresholds(cfg: CapacityThresholds) -> None:
    """Validate that every configured capacity pair follows the severity direction.

    Each capacity entry declares its type rule in the registry (`RULE_INT` or
    `RULE_FLOAT`), and `build_capacity_thresholds()` applies that rule through
    `get_typed`, so the only semantic rule left for the registry is the cross-field
    direction invariant. It is not restated here: the validator calls the single
    definition in `scripts/shared/capacity_metrics.py` (REQ-002), which is what keeps the
    startup build, the reload candidate, and the mdq server rejecting the same pair the
    same way. A pair with either side unconfigured (`None`, the shipped default) is not
    checked, because an unconfigured metric carries no invariant to violate.
    """
    for metric, warning_field, critical_field in CAPACITY_THRESHOLD_PAIRS:
        warning = getattr(cfg, warning_field)
        critical = getattr(cfg, critical_field)
        if warning is None or critical is None:
            continue
        check_pair_direction(metric, warning, critical)
