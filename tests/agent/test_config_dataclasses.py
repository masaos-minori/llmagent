"""tests/test_config_dataclasses.py
Unit tests for validation logic in agent/config_dataclasses.py:
LLMConfig, ToolConfig, ApprovalConfig, AgentConfig.
"""

from __future__ import annotations

import dataclasses
import inspect
import re
from typing import Any, cast

import pytest
from agent.config_dataclasses import (
    AgentConfig,
    ApprovalConfig,
    DiagnosticsConfig,
    LLMConfig,
    MCPConfig,
    MemoryConfig,
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
    ToolConfig,
)
from agent.services.config_validators import (
    validate_approval_medium_preview_fallback,
    validate_diagnostics_encryption_key,
    validate_diagnostics_retention_days,
    validate_diagnostics_sensitive_fields,
    validate_disabled_tools,
    validate_gitops_push_blocked,
    validate_llm_context_protected_tokens,
    validate_memory_embed_enabled,
    validate_memory_local_only,
    validate_repository_context_max_files,
    validate_repository_context_max_total_chars,
    validate_tool_policy_mode,
    validate_use_memory_layer,
)
from cryptography.fernet import Fernet
from shared.tool_registry import ToolDefinition, get_registry

from tests.agent._config_test_defaults import (
    MEMORY_RETENTION_DEFAULTS,
    MIN_DB_CONFIG,
    MIN_MAINTENANCE_CONFIG,
)


class TestLLMConfigValidation:
    def test_defaults_are_valid(self) -> None:
        cfg = LLMConfig()
        assert cfg.llm_url == ""
        assert cfg.llm_temperature == 0.2
        assert cfg.budget_warn_ratio == 0.8

    def test_budget_warn_ratio_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="budget_warn_ratio"):
            LLMConfig(budget_warn_ratio=0.0)

    def test_budget_warn_ratio_above_one_raises(self) -> None:
        with pytest.raises(ValueError, match="budget_warn_ratio"):
            LLMConfig(budget_warn_ratio=1.1)

    def test_budget_warn_ratio_one_is_valid(self) -> None:
        cfg = LLMConfig(budget_warn_ratio=1.0)
        assert cfg.budget_warn_ratio == 1.0

    def test_llm_retry_base_delay_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="llm_retry_base_delay"):
            LLMConfig(llm_retry_base_delay=0.0)

    def test_llm_retry_base_delay_negative_raises(self) -> None:
        with pytest.raises(ValueError, match="llm_retry_base_delay"):
            LLMConfig(llm_retry_base_delay=-1.0)

    def test_llm_temperature_negative_raises(self) -> None:
        with pytest.raises(ValueError, match="llm_temperature"):
            LLMConfig(llm_temperature=-0.1)

    def test_llm_temperature_above_max_raises(self) -> None:
        with pytest.raises(ValueError, match="llm_temperature"):
            LLMConfig(llm_temperature=2.1)

    def test_llm_temperature_at_max_is_valid(self) -> None:
        cfg = LLMConfig(llm_temperature=2.0)
        assert cfg.llm_temperature == 2.0

    def test_llm_context_protected_tokens_negative_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("context_protected_tokens must be >= 0, got -1")
        ):
            LLMConfig(context_protected_tokens=-1)

    def test_sse_heartbeat_timeout_negative_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("sse_heartbeat_timeout must be >= 0, got -1")
        ):
            LLMConfig(sse_heartbeat_timeout=-1)

    def test_llm_retry_base_delay_full_message(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("llm_retry_base_delay must be > 0, got 0.0")
        ):
            LLMConfig(llm_retry_base_delay=0.0)

    def test_llm_max_tokens_full_message(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("llm_max_tokens must be >= 1, got 0")
        ):
            LLMConfig(llm_max_tokens=0)

    def test_sse_malformed_retry_full_message(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("sse_malformed_retry must be >= 0, got -1")
        ):
            LLMConfig(sse_malformed_retry=-1)

    def test_sse_reconnect_max_full_message(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("sse_reconnect_max must be >= 0, got -1")
        ):
            LLMConfig(sse_reconnect_max=-1)

    def test_llm_max_tokens_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="llm_max_tokens"):
            LLMConfig(llm_max_tokens=0)

    def test_sse_malformed_retry_negative_raises(self) -> None:
        with pytest.raises(ValueError, match="sse_malformed_retry"):
            LLMConfig(sse_malformed_retry=-1)

    def test_sse_reconnect_max_negative_raises(self) -> None:
        with pytest.raises(ValueError, match="sse_reconnect_max"):
            LLMConfig(sse_reconnect_max=-1)

    # amem007 row 01: the budget fields hold the configured value; None is the
    # automatic-value marker, not a value to validate (REQ-004).
    def test_budget_fields_default_to_none(self) -> None:
        cfg = LLMConfig()
        assert cfg.llm_context_window_tokens is None
        assert cfg.llm_response_reserve_tokens is None
        assert cfg.llm_safety_margin_tokens is None

    def test_configured_window_is_kept_not_derived(self) -> None:
        cfg = LLMConfig(llm_context_window_tokens=32768)
        assert cfg.llm_context_window_tokens == 32768
        assert cfg.llm_response_reserve_tokens is None
        assert cfg.llm_safety_margin_tokens is None

    # The rejection cases are the validators' rules (row 2); the construction path runs
    # them through __post_init__, which is what the startup build uses.
    def test_window_below_the_positive_rule_raises_at_construction(self) -> None:
        with pytest.raises(ValueError, match="llm_context_window_tokens"):
            LLMConfig(llm_context_window_tokens=-1)

    def test_reserve_above_the_cap_raises_at_construction(self) -> None:
        with pytest.raises(ValueError, match="llm_response_reserve_tokens"):
            LLMConfig(llm_response_reserve_tokens=8193)

    def test_margin_below_the_minimum_raises_at_construction(self) -> None:
        with pytest.raises(ValueError, match="llm_safety_margin_tokens"):
            LLMConfig(llm_safety_margin_tokens=0)


# ── ToolConfig ────────────────────────────────────────────────────────────────


class TestToolConfigValidation:
    def test_defaults_are_valid(self) -> None:
        cfg = ToolConfig()
        assert cfg.tool_dedup_max_repeats == 3

    def test_tool_dedup_max_repeats_zero_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("tool_dedup_max_repeats must be >= 1, got 0")
        ):
            ToolConfig(tool_dedup_max_repeats=0)

    def test_tool_cycle_detect_window_full_message(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("tool_cycle_detect_window must be >= 0, got -1")
        ):
            ToolConfig(tool_cycle_detect_window=-1)

    def test_tool_error_max_consecutive_full_message(self) -> None:
        with pytest.raises(
            match=re.escape("tool_error_max_consecutive must be >= 0, got -1"),
        ):
            ToolConfig(tool_error_max_consecutive=-1)

    def test_tool_error_retry_max_negative_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("tool_error_retry_max must be >= 0, got -1")
        ):
            ToolConfig(tool_error_retry_max=-1)

    def test_progress_stagnation_window_negative_raises(self) -> None:
        with pytest.raises(
            match=re.escape("progress_stagnation_window must be >= 0, got -1"),
        ):
            ToolConfig(progress_stagnation_window=-1)

    def test_tool_policy_mode_defaults_to_explicit_allowlist(self) -> None:
        """REQ-001: an absent config key resolves to explicit_allowlist without
        special-casing."""
        cfg = ToolConfig()
        assert cfg.tool_policy_mode == "explicit_allowlist"

    def test_disabled_tools_defaults_to_empty_list(self) -> None:
        """REQ-001: disabled_tools is a hard denylist defaulting to empty."""
        cfg = ToolConfig()
        assert cfg.disabled_tools == []

    def test_exposure_fields_populate_from_kwargs(self) -> None:
        """The two new fields populate from raw config values."""
        cfg = ToolConfig(tool_policy_mode="discovered", disabled_tools=["shell_run"])
        assert cfg.tool_policy_mode == "discovered"
        assert cfg.disabled_tools == ["shell_run"]


# ── config_validators tool-field validators ─────────────────────────────────--


class TestConfigValidatorsToolFields:
    def test_tool_policy_mode_accepts_known_values(self) -> None:
        for mode in ("discovered", "explicit_allowlist"):
            validate_tool_policy_mode(ToolConfig(tool_policy_mode=mode))

    def test_tool_policy_mode_rejects_unknown(self) -> None:
        with pytest.raises(ValueError, match="tool_policy_mode must be"):
            validate_tool_policy_mode(ToolConfig(tool_policy_mode="bogus"))

    def test_disabled_tools_accepts_registered_name(self) -> None:
        get_registry().register(
            ToolDefinition(name="zzz_fixture_tool", server_key="fixture")
        )
        validate_disabled_tools(ToolConfig(disabled_tools=["zzz_fixture_tool"]))

    def test_disabled_tools_rejects_unregistered_name(self) -> None:
        with pytest.raises(ValueError, match="unregistered tool names"):
            validate_disabled_tools(ToolConfig(disabled_tools=["not_a_real_tool"]))

    def test_disabled_tools_empty_is_valid(self) -> None:
        validate_disabled_tools(ToolConfig(disabled_tools=[]))


# ── ApprovalConfig ────────────────────────────────────────────────────────────


class TestApprovalConfigValidation:
    """Agentcfg003 REQ-005: the four removed per-tool maps have no fields and no
    validators; the operational-exception fields remain asserted."""

    def test_defaults_are_valid(self) -> None:
        cfg = ApprovalConfig()
        assert "write_file" not in getattr(cfg, "approval_protected_paths", [])
        assert cfg.approval_high_risk_branches == ["main", "master"]

    @pytest.mark.parametrize(
        "removed_field",
        [
            "approval_risk_rules",
            "tool_safety_tiers",
            "approval_resource_keys",
            "approval_dry_run_tools",
        ],
    )
    def test_removed_map_fields_are_gone(self, removed_field: str) -> None:
        """REQ-005: the dataclass no longer carries the removed maps (REQ-011:
        no compatibility field)."""
        assert not hasattr(ApprovalConfig(), removed_field)
        with pytest.raises(TypeError, match="unexpected keyword argument"):
            ApprovalConfig(**cast("Any", {removed_field: {}}))

    def test_operational_exception_fields_accepted(self) -> None:
        cfg = ApprovalConfig(
            approval_protected_paths=["/opt/"],
            approval_shell_safe_prefixes=["ls"],
            approval_github_allowed_repos=[],
        )
        assert cfg.approval_protected_paths == ["/opt/"]
        assert cfg.approval_shell_safe_prefixes == ["ls"]


# ── AgentConfig cross-field validation ────────────────────────────────────────


def _agent_config(**kwargs: Any) -> AgentConfig:
    """Build AgentConfig with the typed configuration its required fields now take."""
    return AgentConfig(db=MIN_DB_CONFIG, maintenance=MIN_MAINTENANCE_CONFIG, **kwargs)


class TestAgentConfigValidation:
    def test_defaults_are_valid(self) -> None:
        # memory_embed_enabled defaults to True, so memory_embed_url must be
        # non-empty (mirrors config/agent.toml always supplying it in practice).
        cfg = _agent_config(
            memory=MemoryConfig(memory_embed_url="http://localhost:8080")
        )
        assert isinstance(cfg, AgentConfig)

    def test_agent_config_has_no_workflow_mode_field(self) -> None:
        assert not hasattr(
            _agent_config(
                memory=MemoryConfig(memory_embed_url="http://localhost:8080")
            ),
            "workflow_mode",
        )

    def test_agent_config_has_no_workflow_require_approval_field(self) -> None:
        assert not hasattr(
            _agent_config(
                memory=MemoryConfig(memory_embed_url="http://localhost:8080")
            ),
            "workflow_require_approval",
        )

    def test_default_diagnostics_config(self) -> None:
        cfg = _agent_config(
            memory=MemoryConfig(memory_embed_url="http://localhost:8080")
        )
        assert cfg.diagnostics.encryption_key == ""
        assert cfg.diagnostics.retention_days == 30

    def test_approval_grant_ttl_seconds_default_and_declared_field(self) -> None:
        # mcpdl003 REQ-002: grant horizon is a config field, default equal to
        # the retired tool_approval._GRANT_TTL_SECONDS constant.
        cfg = _agent_config(
            memory=MemoryConfig(memory_embed_url="http://localhost:8080")
        )
        assert cfg.approval_grant_ttl_seconds == 300.0
        assert "approval_grant_ttl_seconds" in {
            f.name for f in dataclasses.fields(AgentConfig)
        }


# ── DiagnosticsConfig ─────────────────────────────────────────────────────────


class TestDiagnosticsConfigValidation:
    def test_defaults(self) -> None:
        cfg = DiagnosticsConfig()
        assert cfg.encryption_key == ""
        assert cfg.retention_days == 30

    def test_custom_values(self) -> None:
        cfg = DiagnosticsConfig(
            encryption_key=Fernet.generate_key().decode(), retention_days=7
        )
        assert cfg.encryption_key != ""
        assert cfg.retention_days == 7

    def test_construction_non_fernet_key_raises(self) -> None:
        with pytest.raises(
            ValueError, match="encryption_key is not a valid Fernet key"
        ):
            DiagnosticsConfig(encryption_key="not-a-valid-fernet-key")

    def test_construction_wrong_typed_retention_raises(self) -> None:
        with pytest.raises(
            ValueError, match="retention_days must be an int, got float"
        ):
            DiagnosticsConfig(retention_days=cast("Any", 30.0))

    def test_construction_non_frozenset_fields_raises(self) -> None:
        with pytest.raises(ValueError, match="sensitive_fields must be a frozenset"):
            DiagnosticsConfig(sensitive_fields=cast("Any", ["artifacts"]))

    def test_encryption_key_empty_passes(self) -> None:
        cfg = DiagnosticsConfig(encryption_key="")
        validate_diagnostics_encryption_key(cfg)

    def test_encryption_key_valid_fernet_passes(self) -> None:
        cfg = DiagnosticsConfig(encryption_key=Fernet.generate_key().decode())
        validate_diagnostics_encryption_key(cfg)

    def test_encryption_key_non_fernet_raises(self) -> None:
        cfg = DiagnosticsConfig.__new__(DiagnosticsConfig)
        cfg.encryption_key = "not-a-valid-fernet-key"
        with pytest.raises(
            ValueError, match="encryption_key is not a valid Fernet key"
        ):
            validate_diagnostics_encryption_key(cfg)

    def test_retention_days_int_passes(self) -> None:
        cfg = DiagnosticsConfig(retention_days=30)
        validate_diagnostics_retention_days(cfg)

    def test_retention_days_float_raises(self) -> None:
        cfg = DiagnosticsConfig.__new__(DiagnosticsConfig)
        setattr(cfg, "retention_days", 30.0)
        with pytest.raises(
            ValueError, match="retention_days must be an int, got float"
        ):
            validate_diagnostics_retention_days(cfg)

    def test_retention_days_bool_raises(self) -> None:
        cfg = DiagnosticsConfig.__new__(DiagnosticsConfig)
        cfg.retention_days = True
        with pytest.raises(ValueError, match="retention_days must be an int, got bool"):
            validate_diagnostics_retention_days(cfg)

    def test_sensitive_fields_frozenset_of_strings_passes(self) -> None:
        cfg = DiagnosticsConfig(sensitive_fields=frozenset(("artifacts",)))
        validate_diagnostics_sensitive_fields(cfg)

    def test_sensitive_fields_non_frozenset_raises(self) -> None:
        cfg = DiagnosticsConfig.__new__(DiagnosticsConfig)
        setattr(cfg, "sensitive_fields", ["artifacts"])
        with pytest.raises(ValueError, match="sensitive_fields must be a frozenset"):
            validate_diagnostics_sensitive_fields(cfg)

    def test_sensitive_fields_non_string_members_raises(self) -> None:
        cfg = DiagnosticsConfig.__new__(DiagnosticsConfig)
        setattr(cfg, "sensitive_fields", frozenset((1, 2)))
        with pytest.raises(ValueError, match="sensitive_fields must be a frozenset"):
            validate_diagnostics_sensitive_fields(cfg)


# ── MCPConfig removed-mode fields stay absent ─────────────────────────────────


class TestMCPConfigValidation:
    def test_removed_fields_are_absent(self) -> None:
        cfg = MCPConfig()
        assert not hasattr(cfg, "security_profile")
        tool = ToolConfig()
        assert not hasattr(tool, "tool_definitions_strict")
        assert not hasattr(tool, "routing_drift_strict")


# ── MemoryConfig ──────────────────────────────────────────────────────────────


class TestMemoryConfigValidation:
    def test_enabled_without_embed_url_raises(self) -> None:
        with pytest.raises(
            match=re.escape(
                "memory_embed_enabled=True requires memory_embed_url to be non-empty",
            ),
        ):
            MemoryConfig(memory_embed_enabled=True)

    def test_enabled_with_embed_url_passes(self) -> None:
        cfg = MemoryConfig(memory_embed_url="http://localhost:8080")
        assert cfg.memory_embed_url == "http://localhost:8080"

    def test_disabled_without_embed_url_passes(self) -> None:
        cfg = MemoryConfig(memory_embed_enabled=False)
        assert cfg.memory_embed_url == ""

    def test_defaults_valid(self) -> None:
        # memory_embed_enabled defaults to True, so the enabled-gated check runs;
        # construct with a non-empty url, as config/agent.toml always supplies one.
        cfg = MemoryConfig(memory_embed_url="http://localhost:8080")
        assert cfg.memory_fts_limit == 50
        assert cfg.memory_rrf_k == 60
        assert cfg.memory_recency_days == 7.0
        assert cfg.memory_max_events_per_session == 20
        assert cfg.memory_embed_dim == 1024

    def test_retention_defaults_match_the_shared_table(self) -> None:
        # The approved retention defaults are pinned in tests/agent/_config_test_defaults.py
        # so this assertion and the reload fixture read one table (Plan rows 16, 18). The
        # enabled-gated URL check runs on the defaults, so the URL is supplied as in
        # test_defaults_valid; the retention fields are read from the constructed defaults.
        cfg = MemoryConfig(memory_embed_url="http://localhost:8080")
        for key, value in MEMORY_RETENTION_DEFAULTS.items():
            assert getattr(cfg, key) == value, key

    def test_memory_embed_dim_default_matches_the_store_constant(self) -> None:
        """The two records the startup check compares must not drift silently.

        The dataclass default and `shared.vector_validation`' accessor are separate records by
        design (Plan Assumption); this pin is what detects one moving away from the other.
        """
        from shared.vector_validation import get_embedding_dims

        cfg = MemoryConfig(
            memory_embed_url="http://localhost:8080", memory_embed_dim=1024
        )
        assert cfg.memory_embed_dim == get_embedding_dims()

    def test_package_defaults_equal_the_config_defaults(self) -> None:
        """One definition per default: the package literals read the shared module."""
        from agent.memory.embedding_client import EmbeddingClientConfig
        from agent.memory.extract import ExtractionPolicy
        from agent.memory.injection import InjectionPolicy
        from agent.memory.models import CONTENT_MAX_CHARS
        from agent.memory.retriever import RRF_K, FtsRetriever, HybridRetriever

        cfg = MemoryConfig(memory_embed_url="http://localhost:8080")
        assert ExtractionPolicy().max_events_per_session == (
            cfg.memory_max_events_per_session
        )
        assert InjectionPolicy().max_episodic == cfg.memory_max_inject_episodic
        assert InjectionPolicy().max_snippet_length == cfg.memory_max_content_chars
        assert CONTENT_MAX_CHARS == cfg.memory_max_content_chars
        assert EmbeddingClientConfig().timeout == cfg.memory_embed_timeout_sec
        assert RRF_K == cfg.memory_rrf_k
        for retriever in (FtsRetriever, HybridRetriever):
            params = inspect.signature(retriever).parameters
            assert params["fts_limit"].default == cfg.memory_fts_limit
            assert params["recency_days"].default == cfg.memory_recency_days

    def test_max_content_chars_bounds(self) -> None:
        url = "http://localhost:8080"
        for bad in (0, -1, 501):
            with pytest.raises(ValueError, match="memory_max_content_chars"):
                MemoryConfig(memory_embed_url=url, memory_max_content_chars=bad)
        assert (
            MemoryConfig(
                memory_embed_url=url, memory_max_content_chars=500
            ).memory_max_content_chars
            == 500
        )

    def test_fts_limit_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="memory_fts_limit must be >= 1"):
            MemoryConfig(memory_fts_limit=0)

    def test_rrf_k_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="memory_rrf_k must be >= 1"):
            MemoryConfig(memory_rrf_k=0)

    @pytest.mark.parametrize("value", [-0.1, float("nan"), float("inf")])
    def test_invalid_vector_max_distance_raises(self, value: float) -> None:
        with pytest.raises(ValueError, match="memory_vector_max_distance"):
            MemoryConfig(memory_vector_max_distance=value)

    def test_recency_days_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="memory_recency_days must be > 0"):
            MemoryConfig(memory_recency_days=0.0)

    def test_recency_days_negative_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("memory_recency_days must be > 0, got -1.0")
        ):
            MemoryConfig(memory_recency_days=-1.0)

    def test_memory_max_inject_episodic_negative_raises(self) -> None:
        with pytest.raises(
            match=re.escape("memory_max_inject_episodic must be >= 0, got -1"),
        ):
            MemoryConfig(memory_max_inject_episodic=-1)

    def test_memory_embed_timeout_sec_zero_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("memory_embed_timeout_sec must be > 0, got 0.0")
        ):
            MemoryConfig(memory_embed_timeout_sec=0.0)

    def test_memory_embed_dim_zero_raises(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("memory_embed_dim must be >= 1, got 0")
        ):
            MemoryConfig(memory_embed_dim=0)

    def test_memory_embed_dim_non_integer_raises(self) -> None:
        """A str is rejected by the type rule, which names the key and never the value."""
        with pytest.raises(
            ValueError,
            match=re.escape("config key 'memory_embed_dim' must be int, got str"),
        ):
            MemoryConfig(memory_embed_dim=cast("Any", "1024"))


# ── Repository Context models (amem002 row 17) ────────────────────────────────


class TestRepositoryContextConfigValidation:
    """REQ-001, REQ-005: the model path for the Repository Context models.

    Parsing and defaults only. The path, duplicate, and authority rules are row 2's
    validators and are asserted in `tests/agent/services/test_typed_validators.py`; the
    derived accepted-key set is asserted in row 29. The limit cases below are the ones
    the plan assigns to this file because they reject a value before any file is read.
    """

    def test_defaults_are_valid(self) -> None:
        cfg = RepositoryContextConfig()
        assert cfg.repository_context_enabled is False
        assert cfg.repository_context_sources == []
        assert cfg.repository_context_max_files == 0
        assert cfg.repository_context_max_total_chars == 0
        assert cfg.repository_context_reload_behavior == "atomic_candidate"

    def test_source_entry_defaults_use_the_approved_authority(self) -> None:
        entry = RepositoryContextSourceConfig(path="docs/AGENTS.md")
        assert entry.required is False
        assert entry.authority == "observed"
        assert entry.max_chars == 0

    def test_unknown_key_is_rejected_by_the_model(self) -> None:
        # REQ-011: a key the model does not declare is rejected, not ignored. The
        # accepted-key set itself is row 28's, asserted in row 29.
        with pytest.raises(TypeError, match="unexpected keyword argument"):
            RepositoryContextConfig(
                **cast("Any", {"repository_context_authority": "canonical"})
            )
        with pytest.raises(TypeError, match="unexpected keyword argument"):
            RepositoryContextSourceConfig(
                path="docs/AGENTS.md", **cast("Any", {"authority_level": 1})
            )

    def test_negative_max_files_is_rejected_before_any_file_is_read(self) -> None:
        with pytest.raises(
            ValueError,
            match=re.escape("repository_context_max_files must be >= 0, got -1"),
        ):
            validate_repository_context_max_files(
                RepositoryContextConfig(repository_context_max_files=-1)
            )

    def test_negative_max_total_chars_is_rejected_before_any_file_is_read(self) -> None:
        with pytest.raises(
            ValueError,
            match=re.escape("repository_context_max_total_chars must be >= 0, got -1"),
        ):
            validate_repository_context_max_total_chars(
                RepositoryContextConfig(repository_context_max_total_chars=-1)
            )

    def test_zero_limits_mean_not_configured_and_pass(self) -> None:
        # The row 1 default is 0, so an unconfigured section stays inert rather than
        # being rejected; the limit check runs at load time, not at construction.
        cfg = RepositoryContextConfig()
        validate_repository_context_max_files(cfg)
        validate_repository_context_max_total_chars(cfg)

    def test_limit_fields_reject_a_non_int_before_the_range_rule(self) -> None:
        with pytest.raises(
            ValueError,
            match=re.escape(
                "config key 'repository_context_max_files' must be int, got str"
            ),
        ):
            validate_repository_context_max_files(
                RepositoryContextConfig(repository_context_max_files=cast("Any", "10"))
            )


# ── Registry validators: type rule before range (cliplc005 row 3) ────────────


class TestValidatorTypeRuleBeforeRange:
    """REQ-001, REQ-010: every registry validator applies the declared type rule first."""

    def _llm(self, field: str, value: Any) -> LLMConfig:
        cfg = LLMConfig.__new__(LLMConfig)
        setattr(cfg, field, value)
        return cfg

    def test_context_protected_tokens_str_rejected_by_type_rule(self) -> None:
        with pytest.raises(
            ValueError,
            match=re.escape(
                "config key 'context_protected_tokens' must be int, got str"
            ),
        ):
            validate_llm_context_protected_tokens(
                self._llm("context_protected_tokens", "0")
            )

    def test_context_protected_tokens_bool_rejected_by_type_rule(self) -> None:
        with pytest.raises(
            ValueError,
            match=re.escape(
                "config key 'context_protected_tokens' must be int, got bool"
            ),
        ):
            validate_llm_context_protected_tokens(
                self._llm("context_protected_tokens", True)
            )

    def test_context_protected_tokens_negative_rejected_by_range_rule(self) -> None:
        with pytest.raises(
            ValueError, match=re.escape("context_protected_tokens must be >= 0, got -1")
        ):
            validate_llm_context_protected_tokens(
                self._llm("context_protected_tokens", -1)
            )

    def test_context_protected_tokens_zero_passes(self) -> None:
        validate_llm_context_protected_tokens(self._llm("context_protected_tokens", 0))

    @pytest.mark.parametrize(
        ("validator", "field", "value"),
        [
            (validate_gitops_push_blocked, "gitops_push_blocked", 1),
            (
                validate_approval_medium_preview_fallback,
                "approval_medium_preview_fallback",
                "true",
            ),
            (validate_memory_local_only, "memory_local_only", 1),
            (validate_use_memory_layer, "use_memory_layer", "true"),
            (validate_memory_embed_enabled, "memory_embed_enabled", 0),
        ],
    )
    def test_bool_validators_reject_non_bool(
        self, validator: Any, field: str, value: Any
    ) -> None:
        cfg = ApprovalConfig.__new__(ApprovalConfig)
        target: Any
        if field.startswith("memory_") or field == "use_memory_layer":
            target = MemoryConfig.__new__(MemoryConfig)
        else:
            target = cfg
        setattr(target, field, value)
        with pytest.raises(
            ValueError,
            match=re.escape(
                f"config key '{field}' must be bool, got {type(value).__name__}"
            ),
        ):
            validator(target)

    @pytest.mark.parametrize(
        ("validator", "field", "value"),
        [
            (validate_gitops_push_blocked, "gitops_push_blocked", True),
            (
                validate_approval_medium_preview_fallback,
                "approval_medium_preview_fallback",
                False,
            ),
            (validate_memory_local_only, "memory_local_only", False),
            (validate_use_memory_layer, "use_memory_layer", True),
            (validate_memory_embed_enabled, "memory_embed_enabled", True),
        ],
    )
    def test_bool_validators_accept_bool(
        self, validator: Any, field: str, value: Any
    ) -> None:
        target: Any
        if field.startswith("memory_") or field == "use_memory_layer":
            target = MemoryConfig.__new__(MemoryConfig)
        else:
            target = ApprovalConfig.__new__(ApprovalConfig)
        setattr(target, field, value)
        validator(target)


class TestLLMConfigReserveCoversMaxTokens:
    def test_reserve_below_max_tokens_is_rejected(self) -> None:
        with pytest.raises(ValueError, match="llm_max_tokens"):
            LLMConfig(llm_max_tokens=4096, llm_response_reserve_tokens=3200)

    def test_reserve_equal_to_max_tokens_is_accepted(self) -> None:
        cfg = LLMConfig(llm_max_tokens=4096, llm_response_reserve_tokens=4096)
        assert cfg.llm_response_reserve_tokens == 4096


@pytest.mark.parametrize(
    ("high", "low"), [(0.6, 0.6), (0.5, 0.6), (1.1, 0.6), (0.8, 0.0)]
)
def test_context_watermarks_must_be_ordered_fractions(high: float, low: float) -> None:
    with pytest.raises(ValueError, match="context watermarks"):
        LLMConfig(context_high_watermark=high, context_low_watermark=low)
