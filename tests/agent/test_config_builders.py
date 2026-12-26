"""tests/test_config_builders.py
Unit tests for agent/config_builders.py and agent/config_section_builders.py:
_build_llm_config, _build_approval_config, _build_memory_config,
_build_repository_context_config, _build_tool_config, build_agent_config, load_config,
and their error handling.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import inspect
import logging
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from agent import config_builders, config_dataclasses, config_section_builders
from agent.config_builders import (
    ConfigLoadError,
    agent_config_payload,
    build_agent_config,
    load_config,
)
from agent.config_dataclasses import (
    AgentConfig,
    ApprovalConfig,
    DiagnosticsConfig,
    LLMConfig,
    MemoryConfig,
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
    ToolConfig,
)
from agent.config_section_builders import (
    _build_approval_config,
    _build_diagnostics_config,
    _build_llm_config,
    _build_memory_config,
    _build_repository_context_config,
    _build_source_entry,
    _build_tool_config,
    _configured,
    _get_str_or_default,
)
from agent.services.config_validators import LLM_RESPONSE_RESERVE_MAX
from agent.services.exceptions import ConfigReloadValidationError
from agent.services.typed_validators import _get_int, _get_str
from cryptography.fernet import Fernet

from tests.agent._config_test_defaults import (
    MIN_DB_CONFIG,
    MIN_MAINTENANCE_CONFIG,
    SHIPPED_DB_PATH_KEYS,
    SHIPPED_MEMORY_EMBED_URL,
)

pytestmark = pytest.mark.contract

# Minimal config satisfying _build_mcp_servers (needs at least one HTTP server with url) and
# build_agent_config(): the typed DB configuration is built from the mapping, so the shipped
# path keys come from the shared mirror, and memory_embed_enabled defaults to True, so
# memory_embed_url must be non-empty.
_MIN_CFG: dict = {
    "mcp_servers": {
        "test-server": {
            "transport": "http",
            "url": "http://127.0.0.1:9999",
            "auth_token": "test-token",
        }
    },
    **SHIPPED_DB_PATH_KEYS,
    "memory_embed_url": "http://127.0.0.1:9999",
    "allowed_root": "/opt/llm",
}

# Floor a section builder needs on its own: the approval builder rejects an empty or
# absent allowed_root, so the rejection cases below supply it and vary one field.
_SECTION_FLOOR: dict = {"allowed_root": "/opt/llm"}

_LLM_DEFAULTS = {
    "llm_url": "",
    "http_timeout": 30.0,
    "llm_retry_base_delay": 1.0,
    "llm_temperature": 0.2,
    "llm_max_tokens": 1024,
    "title_llm_temperature": 0.1,
    "title_llm_max_tokens": 20,
    "sse_heartbeat_timeout": 30.0,
    "sse_malformed_retry": 2,
    "sse_reconnect_max": 1,
    "llm_stream_retry_on_heartbeat_timeout": True,
    "llm_stream_retry_on_malformed_chunk": False,
    "tokenize_url": "",
    "context_high_watermark": 0.8,
    "context_low_watermark": 0.6,
    "context_protected_tokens": 4000,
    "budget_warn_ratio": 0.8,
}


class TestBuildLLMConfig:
    def test_empty_dict_returns_defaults(self) -> None:
        cfg = _build_llm_config({})
        for key, value in _LLM_DEFAULTS.items():
            assert getattr(cfg, key) == value, key

    def test_overrides_are_applied(self) -> None:
        cfg = _build_llm_config({"llm_url": "http://llm.local", "llm_max_tokens": 512})
        assert cfg.llm_url == "http://llm.local"
        assert cfg.llm_max_tokens == 512

    def test_type_coercion_for_numeric_fields(self) -> None:
        with pytest.raises(ConfigReloadValidationError):
            _build_llm_config({"llm_max_tokens": "5", "llm_temperature": "0.5"})

    def test_every_field_override_is_independently_reflected(self) -> None:
        # Guards each individual cfg-key -> field mapping (not just a couple of
        # spot-checked fields) so a typo'd key string in the extraction helper
        # calls is caught.
        overrides = {
            "llm_url": "http://override",
            "http_timeout": 99.0,
            "llm_retry_base_delay": 9.0,
            "llm_temperature": 0.9,
            "llm_max_tokens": 999,
            "title_llm_temperature": 0.9,
            "title_llm_max_tokens": 99,
            "sse_heartbeat_timeout": 99.0,
            "sse_malformed_retry": 9,
            "sse_reconnect_max": 9,
            "llm_stream_retry_on_heartbeat_timeout": False,
            "llm_stream_retry_on_malformed_chunk": True,
            "tokenize_url": "http://tok",
            "context_high_watermark": 0.7,
            "context_low_watermark": 0.4,
            "context_protected_tokens": 99,
            "budget_warn_ratio": 0.5,
        }
        cfg = _build_llm_config(overrides)
        for key, value in overrides.items():
            assert getattr(cfg, key) == value, key

    # amem007: presence is the automatic-value marker, so an absent budget key stays
    # `None` here and only an absent reserve or margin is derived from the window.
    def test_absent_budget_keys_stay_none(self) -> None:
        cfg = _build_llm_config({})
        assert cfg.llm_context_window_tokens is None
        assert cfg.llm_response_reserve_tokens is None
        assert cfg.llm_safety_margin_tokens is None

    def test_budget_keys_are_read_from_the_window_when_absent(self) -> None:
        cfg = _build_llm_config({"llm_context_window_tokens": 32768})
        assert cfg.llm_context_window_tokens == 32768
        assert cfg.llm_response_reserve_tokens == 6553  # 20% of the window
        assert cfg.llm_safety_margin_tokens == 1638  # 5% of the window

    def test_derived_reserve_uses_the_recorded_cap(self) -> None:
        cfg = _build_llm_config({"llm_context_window_tokens": 131072})
        assert cfg.llm_response_reserve_tokens == LLM_RESPONSE_RESERVE_MAX
        assert cfg.llm_safety_margin_tokens == 6553

    def test_configured_budget_keys_are_not_derived(self) -> None:
        cfg = _build_llm_config(
            {
                "llm_context_window_tokens": 32768,
                "llm_response_reserve_tokens": 4096,
                "llm_safety_margin_tokens": 512,
            }
        )
        assert cfg.llm_response_reserve_tokens == 4096
        assert cfg.llm_safety_margin_tokens == 512

    def test_window_below_the_recorded_minimum_is_rejected(self) -> None:
        # Clamping to the minimum would make the margin larger than the window, so the
        # window is rejected instead of silently clamped.
        with pytest.raises(
            ConfigReloadValidationError, match="llm_context_window_tokens"
        ):
            _build_llm_config({"llm_context_window_tokens": 256})


# ── _build_tool_config ────────────────────────────────────────────────────────


_TOOL_DEFAULTS = {
    "serial_tool_calls": False,
    "tool_dedup_max_repeats": 3,
    "tool_cycle_detect_window": 2,
    "tool_error_max_consecutive": 3,
    "tool_error_retry_max": 1,
    "tool_unavailable_repeat_max_repeats": 0,
    "tool_concurrency_limits": {},
    "masked_fields": ["content", "old_text", "new_text"],
    "plan_blocked_tools": [
        "write_file",
        "create_directory",
        "delete_file",
        "delete_directory",
    ],
    "max_tool_turns": 5,
    "tool_result_max_llm_tokens": 2000,
    "tool_results_turn_max_tokens": 12000,
    "allowed_tools": [],
}


class TestBuildToolConfig:
    def test_empty_dict_returns_defaults(self) -> None:
        cfg = _build_tool_config({})
        for key, value in _TOOL_DEFAULTS.items():
            assert getattr(cfg, key) == value, key

    def test_every_field_override_is_independently_reflected(self) -> None:
        overrides = {
            "serial_tool_calls": True,
            "tool_dedup_max_repeats": 9,
            "tool_cycle_detect_window": 9,
            "tool_error_max_consecutive": 9,
            "tool_error_retry_max": 9,
            "tool_unavailable_repeat_max_repeats": 9,
            "progress_stagnation_window": 0,
            "tool_empty_result_max_repeats": 5,
            "tool_concurrency_limits": {"srv": 2},
            "masked_fields": ["custom_field"],
            "plan_blocked_tools": ["custom_tool"],
            "max_tool_turns": 9,
            "tool_result_max_llm_tokens": 9,
            "tool_results_turn_max_tokens": 9,
            "allowed_tools": ["tool_a"],
        }
        cfg = _build_tool_config(overrides)
        for key, value in overrides.items():
            assert getattr(cfg, key) == value, key


class TestRepeatGuardKeys:
    """The stagnation and empty-result keys reach ToolConfig and its reload candidate."""

    def test_values_survive_a_reload_candidate_build(self) -> None:
        from tests.agent._config_test_defaults import reload_fixture_config

        first = reload_fixture_config(
            progress_stagnation_window=0, tool_empty_result_max_repeats=5
        )
        second = build_agent_config(agent_config_payload(first))

        for cfg in (first, second):
            assert cfg.tool.progress_stagnation_window == 0
            assert cfg.tool.tool_empty_result_max_repeats == 5

    def test_absent_keys_give_the_defaults(self) -> None:
        cfg = _build_tool_config({})

        assert cfg.progress_stagnation_window == 3
        assert cfg.tool_empty_result_max_repeats == 0

    @pytest.mark.parametrize(
        "overrides",
        [
            {"progress_stagnation_window": -1},
            {"progress_stagnation_window": "2"},
            {"tool_empty_result_max_repeats": "2"},
        ],
    )
    def test_invalid_values_are_rejected(self, overrides: dict[str, Any]) -> None:
        with pytest.raises(ConfigReloadValidationError):
            _build_tool_config(overrides)

    def test_negative_empty_result_limit_is_accepted(self) -> None:
        cfg = _build_tool_config({"tool_empty_result_max_repeats": -1})

        assert cfg.tool_empty_result_max_repeats == -1


# ── built defaults come from the dataclasses ─────────────────────────────────

_SECTION_CASES = [
    (_build_llm_config, LLMConfig, {}),
    (_build_tool_config, ToolConfig, {}),
    (_build_memory_config, MemoryConfig, {"memory_embed_url": "http://127.0.0.1:9999"}),
    (_build_repository_context_config, RepositoryContextConfig, {}),
    (_build_approval_config, ApprovalConfig, {"allowed_root": "/opt/llm"}),
    (_build_diagnostics_config, DiagnosticsConfig, {}),
]
# Values that intentionally differ from the dataclass default.
_DEFAULT_EXCEPTIONS: dict[str, Any] = {
    "allowed_root": "/opt/llm",
    "memory_embed_url": "http://127.0.0.1:9999",
    "sensitive_fields": frozenset(),
    "llm_context_window_tokens": None,
    "llm_response_reserve_tokens": None,
    "llm_safety_margin_tokens": None,
}
_STRING_KEYS = (
    "llm_url",
    "tokenize_url",
    "tool_policy_mode",
    "repository_context_reload_behavior",
)


class TestBuiltDefaults:
    """An unset key builds the dataclass default, whether absent or an empty string."""

    @pytest.mark.parametrize(("builder", "model", "base"), _SECTION_CASES)
    @pytest.mark.parametrize("empty_strings", [False, True])
    def test_unset_keys_build_the_dataclass_default(
        self,
        builder: Callable[[dict[str, Any]], Any],
        model: type,
        base: dict[str, Any],
        empty_strings: bool,
    ) -> None:
        cfg = dict(base)
        if empty_strings:
            cfg.update(dict.fromkeys(_STRING_KEYS, ""))
        built = builder(cfg)
        default = model(**base)

        for f in dataclasses.fields(model):
            if f.name in _DEFAULT_EXCEPTIONS:
                expected = _DEFAULT_EXCEPTIONS[f.name]
                if expected is None:
                    continue
            else:
                expected = getattr(default, f.name)
            assert getattr(built, f.name) == expected, f.name

    def test_source_entry_with_only_a_path_builds_the_dataclass_default(self) -> None:
        built = _build_source_entry({"path": "a.md"})

        assert built == RepositoryContextSourceConfig(path="a.md")


# ── builder/field agreement ──────────────────────────────────────────────────

# `messages` is runtime state, not a configuration value.
_UNREAD_FIELDS = {("AgentConfig", "messages")}


def _mapping_keys(module: Any, value: ast.expr) -> list[str]:
    """Keys of the module-level mapping passed as `**_configured(cfg, MAPPING)`."""
    assert isinstance(value, ast.Call) and isinstance(value.args[1], ast.Name)
    return list(getattr(module, value.args[1].id))


def _constructed_fields() -> dict[str, set[str]]:
    """Keyword names passed to each section dataclass by the two builder modules."""
    found: dict[str, set[str]] = {}
    for module in (config_builders, config_section_builders):
        tree = ast.parse(inspect.getsource(module))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else ""
            if name == "_build_model" and isinstance(node.args[0], ast.Name):
                name = node.args[0].id
            if not dataclasses.is_dataclass(getattr(config_dataclasses, name, None)):
                continue
            found.setdefault(name, set()).update(
                kw.arg for kw in node.keywords if kw.arg is not None
            )
            found[name].update(
                key
                for kw in node.keywords
                if kw.arg is None
                for key in _mapping_keys(module, kw.value)
            )
    return found


class TestBuilderFieldAgreement:
    """A section field that no builder passes would be silently unconfigurable."""

    def test_every_field_of_a_built_dataclass_is_passed(self) -> None:
        constructed = _constructed_fields()
        assert "ToolConfig" in constructed and "AgentConfig" in constructed

        missing = [
            (name, f.name)
            for name, passed in constructed.items()
            for f in dataclasses.fields(getattr(config_dataclasses, name))
            if f.init and f.name not in passed and (name, f.name) not in _UNREAD_FIELDS
        ]

        assert missing == []


# ── _build_memory_config ──────────────────────────────────────────────────────


_MEMORY_DEFAULTS = {
    "use_memory_layer": True,
    "memory_max_inject_episodic": 3,
    "memory_embed_enabled": True,
    "memory_dedup_threshold": 0.3,
    "memory_max_content_chars": 500,
    "memory_embed_timeout_sec": 5.0,
    "memory_embed_query_max_chars": 2000,
    "memory_fts_limit": 50,
    "memory_rrf_k": 60,
    "memory_recency_days": 7.0,
    "memory_local_only": False,
    "memory_embed_url": "",
    "memory_embed_dim": 1024,
    "memory_max_events_per_session": 20,
    # Approved Episodic retention defaults (amem005, Plan row 17). The same table is
    # pinned in tests/agent/_config_test_defaults.py for the dataclass assertions.
    "memory_episodic_retention_periods": {
        "failure": 180,
        "resolution": 180,
        "review_finding": 180,
        "investigation_result": 90,
        "work_result": 90,
        "decision_history": 365,
    },
    "memory_episodic_retention_batch_size": 500,
    "memory_episodic_retention_max_rows_per_cycle": 1000,
    "memory_episodic_retention_importance_threshold": 0.8,
    "memory_episodic_retention_recurrence_step": 0,
}


class TestBuildMemoryConfig:
    def test_empty_dict_returns_defaults(self) -> None:
        # The enabled-gated URL check now lives in MemoryConfig with the key (Plan
        # row 1), so the URL must be supplied for the defaults to be reachable; its
        # default is asserted by the disabled case below.
        cfg = _build_memory_config({"memory_embed_url": "http://localhost:8080"})
        for key, value in _MEMORY_DEFAULTS.items():
            if key == "memory_embed_url":
                continue
            assert getattr(cfg, key) == value, key

    def test_memory_embed_url_defaults_to_empty(self) -> None:
        # Read with embedding disabled: the default alone is what is being asserted.
        cfg = _build_memory_config({"memory_embed_enabled": False})
        assert cfg.memory_embed_url == ""

    def test_memory_embed_url_reflects_a_supplied_value(self) -> None:
        cfg = _build_memory_config({"memory_embed_url": "http://embed"})
        assert cfg.memory_embed_url == "http://embed"

    def test_memory_embed_dim_reflects_a_supplied_value(self) -> None:
        """A configured dimension reaches the field instead of the builder default (REQ-002)."""
        # The URL is supplied because the enabled-gated URL check in MemoryConfig runs
        # on these payloads; the value under test is the dimension.
        cfg = _build_memory_config(
            {"memory_embed_url": "http://embed", "memory_embed_dim": 768}
        )
        assert cfg.memory_embed_dim == 768

    def test_overrides_are_applied(self) -> None:
        cfg = _build_memory_config(
            {"use_memory_layer": False, "memory_embed_enabled": False}
        )
        assert cfg.use_memory_layer is False
        assert cfg.memory_embed_enabled is False

    def test_every_field_override_is_independently_reflected(self) -> None:
        overrides = {
            "use_memory_layer": False,
            "memory_max_inject_episodic": 9,
            "memory_embed_enabled": False,
            "memory_embed_dim": 768,
            "memory_dedup_threshold": 0.9,
            "memory_max_content_chars": 9,
            "memory_embed_timeout_sec": 9.0,
            "memory_embed_query_max_chars": 9,
            "memory_fts_limit": 9,
            "memory_rrf_k": 9,
            "memory_recency_days": 9.0,
            "memory_local_only": True,
            # Retention overrides (amem005, Plan row 17). Values are distinct from the
            # approved defaults and accepted by the validators: positive ints, threshold
            # within 0.0 to 1.0, per-cycle at least the batch size, step >= 0.
            "memory_episodic_retention_periods": {"failure": 9},
            "memory_episodic_retention_batch_size": 9,
            "memory_episodic_retention_max_rows_per_cycle": 9,
            "memory_episodic_retention_importance_threshold": 0.9,
            "memory_episodic_retention_recurrence_step": 9,
        }
        cfg = _build_memory_config(overrides)
        for key, value in overrides.items():
            assert getattr(cfg, key) == value, key


# ── _build_repository_context_config (amem002 row 19) ─────────────────────────

_REPO_CONTEXT_DEFAULTS: dict = {
    "repository_context_enabled": False,
    "repository_context_sources": [],
    "repository_context_max_files": 0,
    "repository_context_max_total_chars": 0,
    "repository_context_reload_behavior": "atomic_candidate",
}


class TestBuildRepositoryContextConfig:
    """REQ-001: the new keys reach the typed model through the section builder."""

    def test_empty_dict_returns_defaults(self) -> None:
        cfg = _build_repository_context_config({})
        for key, value in _REPO_CONTEXT_DEFAULTS.items():
            assert getattr(cfg, key) == value, key

    def test_overrides_are_applied(self) -> None:
        overrides = {
            "repository_context_enabled": True,
            "repository_context_max_files": 3,
            "repository_context_max_total_chars": 1200,
            "repository_context_reload_behavior": "atomic_candidate",
        }
        cfg = _build_repository_context_config(overrides)
        for key, value in overrides.items():
            assert getattr(cfg, key) == value, key

    def test_source_entry_keeps_defaults_when_only_path_given(self) -> None:
        cfg = _build_repository_context_config(
            {"repository_context_sources": [{"path": "docs/AGENTS.md"}]}
        )
        entry = cfg.repository_context_sources[0]
        assert entry.path == "docs/AGENTS.md"
        assert entry.required is False
        # The approved authority default; membership itself is row 2's validator rule.
        assert entry.authority == "observed"
        assert entry.max_chars == 0

    def test_source_entry_overrides_are_reflected(self) -> None:
        cfg = _build_repository_context_config(
            {
                "repository_context_sources": [
                    {
                        "path": "docs/AGENTS.md",
                        "required": True,
                        "authority": "canonical",
                        "max_chars": 200,
                    }
                ]
            }
        )
        entry = cfg.repository_context_sources[0]
        assert entry.required is True
        assert entry.authority == "canonical"
        assert entry.max_chars == 200


# ── _build_approval_config ────────────────────────────────────────────────────


class TestBuildApprovalConfig:
    """agentcfg003 REQ-005: the builder produces only the kept operational
    fields; the removed per-tool maps are rejected upstream as unknown keys."""

    def test_empty_dict_returns_defaults(self) -> None:
        cfg = _build_approval_config({"allowed_root": "/opt/llm"})
        assert cfg.approval_protected_paths == [
            "/opt/",
            "/etc/",
            "/boot/",
            "/usr/",
            "/bin/",
            "/sbin/",
        ]
        assert cfg.approval_high_risk_branches == ["main", "master"]
        assert cfg.approval_shell_safe_prefixes == [
            "ls",
            "cat",
            "echo",
            "pwd",
            "find",
            "grep",
        ]
        assert cfg.allowed_root == "/opt/llm"
        assert cfg.approval_github_allowed_repos == []
        assert cfg.gitops_push_blocked is False
        assert cfg.approval_medium_preview_fallback is True

    def test_removed_map_fields_are_not_built(self) -> None:
        cfg = _build_approval_config({"allowed_root": "/opt/llm"})
        for removed in (
            "approval_risk_rules",
            "approval_resource_keys",
            "approval_dry_run_tools",
            "tool_safety_tiers",
        ):
            assert not hasattr(cfg, removed), removed

    @pytest.mark.parametrize(
        "key",
        [
            "tool_safety_tiers",
            "approval_risk_rules",
            "approval_resource_keys",
            "approval_dry_run_tools",
        ],
    )
    def test_removed_key_is_rejected_as_unknown_key(self, key: str) -> None:
        """REQ-011: a stale deployed config still naming a removed map is
        rejected with the key named, not silently ignored."""
        from agent.production_config_validator import ProductionConfigValidator

        result = ProductionConfigValidator().validate({**_MIN_CFG, key: {}})
        assert any(key in e for e in result.errors), result.errors

    def test_empty_allowed_root_rejected(self) -> None:
        with pytest.raises(ValueError, match="allowed_root"):
            _build_approval_config({"allowed_root": ""})

    def test_absent_allowed_root_rejected(self) -> None:
        with pytest.raises(ValueError, match="allowed_root"):
            _build_approval_config({})

    def test_every_field_override_is_independently_reflected(self) -> None:
        overrides: dict = {
            "approval_protected_paths": ["/custom/"],
            "approval_high_risk_branches": ["custom-branch"],
            "approval_shell_safe_prefixes": ["custom-cmd"],
            "allowed_root": "/custom/root",
            "approval_github_allowed_repos": ["org/repo"],
            "gitops_push_blocked": True,
            "approval_medium_preview_fallback": False,
        }
        cfg = _build_approval_config(overrides)
        for key, value in overrides.items():
            assert getattr(cfg, key) == value, key


# ── _build_diagnostics_config ─────────────────────────────────────────────────


class TestBuildDiagnosticsConfig:
    def test_empty_dict_returns_defaults(self) -> None:
        cfg = _build_diagnostics_config({})
        assert cfg.encryption_key == ""
        assert cfg.retention_days == 30

    def test_overrides_are_applied(self) -> None:
        key = Fernet.generate_key().decode("utf-8")
        cfg = _build_diagnostics_config(
            {"diagnostics": {"encryption_key": key, "retention_days": 7}}
        )
        assert cfg.encryption_key == key
        assert cfg.retention_days == 7

    def test_missing_diagnostics_table_returns_defaults(self) -> None:
        cfg = _build_diagnostics_config({"llm_url": "http://llm.local"})
        assert cfg.encryption_key == ""
        assert cfg.retention_days == 30

    def test_sensitive_fields_override_is_reflected(self) -> None:
        cfg = _build_diagnostics_config(
            {"diagnostics": {"sensitive_fields": ["custom_field", "another_field"]}}
        )
        # Union with defaults happens in _filter_sensitive_fields() at use time,
        # not in _build_diagnostics_config(). Assert raw configured value.
        assert cfg.sensitive_fields == frozenset(["custom_field", "another_field"])

    def test_invalid_fernet_key_raises_config_reload_validation_error(self) -> None:
        # REQ-002 / AC-3: a malformed DiagnosticsConfig value fails the build path
        # with a named error (via _build_model wrapping __post_init__'s ValueError).
        with pytest.raises(ConfigReloadValidationError, match="encryption_key"):
            _build_diagnostics_config(
                {"diagnostics": {"encryption_key": "not-a-valid-fernet-key"}}
            )

    def test_wrong_typed_retention_raises_config_reload_validation_error(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="retention_days"):
            _build_diagnostics_config({"diagnostics": {"retention_days": 30.0}})


# ── build_agent_config ────────────────────────────────────────────────────────


class TestBuildAgentConfig:
    def test_returns_agent_config_instance(self) -> None:
        cfg = build_agent_config(
            {
                **_MIN_CFG,
            }
        )
        assert isinstance(cfg, AgentConfig)

    def test_approval_grant_ttl_seconds_default_when_absent(self) -> None:
        # mcpdl003 REQ-002: absent key keeps the retired constant's value.
        cfg = build_agent_config({**_MIN_CFG})
        assert cfg.approval_grant_ttl_seconds == 300.0

    def test_approval_grant_ttl_seconds_read_from_mapping(self) -> None:
        cfg = build_agent_config({**_MIN_CFG, "approval_grant_ttl_seconds": 120})
        assert cfg.approval_grant_ttl_seconds == 120.0

    def test_pending_timeout_minutes_default_when_absent(self) -> None:
        # flowrev017 REQ-001: the dataclass default is the only declaration.
        cfg = build_agent_config({**_MIN_CFG})
        assert cfg.pending_timeout_minutes == AgentConfig.pending_timeout_minutes

    def test_pending_timeout_minutes_read_from_mapping(self) -> None:
        cfg = build_agent_config({**_MIN_CFG, "pending_timeout_minutes": 120})
        assert cfg.pending_timeout_minutes == 120

    def test_mdq_rag_mode_default_when_absent(self) -> None:
        # replrev006 REQ-003: the dataclass default is the only declaration.
        cfg = build_agent_config({**_MIN_CFG})
        assert cfg.mdq_rag_mode == AgentConfig.mdq_rag_mode == "auto"

    def test_mdq_rag_mode_read_from_mapping(self) -> None:
        cfg = build_agent_config({**_MIN_CFG, "mdq_rag_mode": "mdq"})
        assert cfg.mdq_rag_mode == "mdq"

    def test_mdq_rag_mode_survives_the_reload_payload_round_trip(self) -> None:
        from tests.agent._config_test_defaults import reload_fixture_config

        cfg = reload_fixture_config(mdq_rag_mode="rag")
        rebuilt = build_agent_config(agent_config_payload(cfg))
        assert rebuilt.mdq_rag_mode == "rag"

    @pytest.mark.parametrize("value", [0, -5])
    def test_pending_timeout_minutes_rejected_by_build_agent_config(
        self, value: int
    ) -> None:
        # flowrev017 REQ-003: out-of-range values are rejected at config load.
        with pytest.raises(
            ConfigReloadValidationError, match="pending_timeout_minutes"
        ):
            build_agent_config({**_MIN_CFG, "pending_timeout_minutes": value})

    @pytest.mark.parametrize(
        "key",
        ["tool_definitions_strict", "routing_drift_strict", "security_profile"],
    )
    def test_removed_keys_rejected_by_build_agent_config(self, key: str) -> None:
        # Removed keys are no longer in the allowed set: the production
        # validator rejects them and the build raises.
        with pytest.raises(ConfigReloadValidationError, match="Unknown config keys"):
            build_agent_config({**_MIN_CFG, key: True})

    def test_repository_context_section_renders_into_the_flat_payload(self) -> None:
        """REQ-004: the reload candidate reads the section through the flat payload.

        The config is assembled directly so this assertion does not depend on the
        accepted-key set row 28 registers. `sources` renders as the model entries the
        candidate path re-reads through the section builder, which is what keeps a
        payload that names one field from resetting the others.
        """
        entry = RepositoryContextSourceConfig(
            path="docs/AGENTS.md", authority="canonical", max_chars=200
        )
        cfg = AgentConfig(
            db=MIN_DB_CONFIG,
            maintenance=MIN_MAINTENANCE_CONFIG,
            memory=MemoryConfig(memory_embed_url=SHIPPED_MEMORY_EMBED_URL),
            repository_context=RepositoryContextConfig(
                repository_context_enabled=True,
                repository_context_sources=[entry],
                repository_context_max_files=3,
                repository_context_max_total_chars=1200,
            ),
        )
        payload = agent_config_payload(cfg)
        configured = {
            "repository_context_enabled": True,
            "repository_context_max_files": 3,
            "repository_context_max_total_chars": 1200,
            "repository_context_reload_behavior": "atomic_candidate",
        }
        for key, value in configured.items():
            assert payload[key] == value, key
        assert payload["repository_context_sources"] == [entry]
        assert _build_repository_context_config(payload) == cfg.repository_context

    def test_top_level_bool_and_observability_overrides_reflected(self) -> None:
        cfg = build_agent_config(
            {
                **_MIN_CFG,
                "otel_enabled": True,
                "structured_log": True,
                "otel_endpoint": "http://otel",
                "otel_service_name": "custom-svc",
            }
        )
        assert cfg.obs.otel_enabled is True
        assert cfg.obs.structured_log is True
        assert cfg.obs.otel_endpoint == "http://otel"
        assert cfg.obs.otel_service_name == "custom-svc"

    def test_removed_security_lockdown_field_is_absent(self) -> None:
        """The deny-all suppression knob was removed together with its only consumer,
        agent/services/security_audit.py (ADR-004: no configuration can downgrade a
        Safety/Integrity posture failure)."""
        from dataclasses import fields

        from agent.config_dataclasses import MCPConfig

        assert "security_lockdown_enabled" not in {f.name for f in fields(MCPConfig)}

    def test_production_validation_passes_without_exit(self) -> None:
        # Companion to test_production_validation_errors_raises: proves the
        # ConfigReloadValidationError path is specifically gated on results.errors.
        build_agent_config(
            {
                **_MIN_CFG,
                "allowed_tools": ["some_tool"],
            }
        )

    def test_llm_defaults_reflected(self) -> None:
        cfg = build_agent_config(
            {
                **_MIN_CFG,
            }
        )
        assert cfg.llm.llm_url == ""

    def test_diagnostics_defaults_reflected(self) -> None:
        cfg = build_agent_config(
            {
                **_MIN_CFG,
            }
        )
        assert cfg.diagnostics.encryption_key == ""
        assert cfg.diagnostics.retention_days == 30

    def test_none_cfg_override_calls_load_config(self) -> None:
        with patch("agent.config_builders.ConfigLoader") as MockLoader:
            MockLoader.return_value.load_all.return_value = {
                **_MIN_CFG,
            }
            cfg = build_agent_config(None)
        assert isinstance(cfg, AgentConfig)

    def test_production_validation_errors_raises(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        # A validator stub returning errors makes build_agent_config log and
        # raise ConfigReloadValidationError.
        cfg = {**_MIN_CFG}
        with (
            caplog.at_level(logging.ERROR, logger="agent.config_builders"),
            patch(
                "agent.production_config_validator.ProductionConfigValidator.validate"
            ) as mock_validate,
        ):
            mock_validate.return_value = MagicMock(errors=["error1"], warnings=[])
            with pytest.raises(ConfigReloadValidationError):
                build_agent_config(cfg)
        assert any(
            "Production config validation failed" in r.message for r in caplog.records
        )


# ── cliplc004 shutdown configuration surface ──────────────────────────────────

_SHUTDOWN_FLOAT_DEFAULTS = {
    "shutdown_deadline_seconds": 45.0,
    "shutdown_settle_seconds": 10.0,
    "shutdown_termination_confirm_seconds": 2.0,
}


class TestShutdownConfigSurface:
    """cliplc004 REQ-002 / REQ-011: the four shutdown keys are built with the
    frozen defaults when absent and honored when present."""

    @pytest.mark.parametrize("key, default", _SHUTDOWN_FLOAT_DEFAULTS.items())
    def test_absent_key_keeps_the_frozen_float_default(
        self, key: str, default: float
    ) -> None:
        cfg = build_agent_config({**_MIN_CFG})
        value = getattr(cfg, key)
        assert value == default, key
        assert isinstance(value, float), key

    def test_absent_force_exit_keeps_the_safe_default(self) -> None:
        cfg = build_agent_config({**_MIN_CFG})
        assert cfg.shutdown_force_exit_on_second_sigint is False

    @pytest.mark.parametrize("key", list(_SHUTDOWN_FLOAT_DEFAULTS))
    def test_present_key_is_read_as_float(self, key: str) -> None:
        cfg = build_agent_config({**_MIN_CFG, key: 7.5})
        value = getattr(cfg, key)
        assert value == 7.5, key
        assert isinstance(value, float), key

    def test_force_exit_true_is_honored(self) -> None:
        cfg = build_agent_config(
            {**_MIN_CFG, "shutdown_force_exit_on_second_sigint": True}
        )
        assert cfg.shutdown_force_exit_on_second_sigint is True

    def test_force_exit_false_is_honored_not_only_true(self) -> None:
        # REQ-011: the default is the safe value; an explicit false must stay false.
        cfg = build_agent_config(
            {**_MIN_CFG, "shutdown_force_exit_on_second_sigint": False}
        )
        assert cfg.shutdown_force_exit_on_second_sigint is False

    def test_builder_defaults_match_the_dataclass_defaults(self) -> None:
        # The value built for an absent key and the AgentConfig field default
        # must be the same number (row 17); config/agent.toml declares the same.
        from dataclasses import fields

        cfg = build_agent_config({**_MIN_CFG})
        for f in fields(AgentConfig):
            if f.name.startswith("shutdown_"):
                assert getattr(cfg, f.name) == f.default, f.name


# ── load_config ───────────────────────────────────────────────────────────────


class TestLoadConfig:
    def test_raises_on_os_error(self) -> None:
        with patch("agent.config_builders.ConfigLoader") as MockLoader:
            MockLoader.return_value.load_all.side_effect = OSError("no config file")
            with pytest.raises(ConfigLoadError, match="Config load failed"):
                load_config()

    def test_raises_on_value_error(self) -> None:
        with patch("agent.config_builders.ConfigLoader") as MockLoader:
            MockLoader.return_value.load_all.side_effect = ValueError("bad TOML")
            with pytest.raises(ConfigLoadError, match="Config load failed"):
                load_config()

    def test_raises_on_type_error(self) -> None:
        with patch("agent.config_builders.ConfigLoader") as MockLoader:
            MockLoader.return_value.load_all.side_effect = TypeError("wrong type")
            with pytest.raises(ConfigLoadError, match="Config load failed"):
                load_config()

    def test_raises_on_missing_required_config_file(self) -> None:
        """REQ-002 regression: after REQ-001 makes load_all() strict by default,
        build_agent_config(None) must fail fast when agent.toml is missing,
        preventing the config build from ever running on a stale
        fallback path."""
        from shared.config_loader import ConfigMissingError

        with patch("agent.config_builders.ConfigLoader") as MockLoader:
            MockLoader.return_value.load_all.side_effect = ConfigMissingError(
                "Config file not found: /opt/llm/config/agent.toml"
            )
            with pytest.raises(
                ConfigLoadError, match=r"Config load failed \(ConfigMissingError"
            ):
                build_agent_config(None)


# ── Business Rule Validations ─────────────────────────────────────────────────


class TestBusinessRuleValidations:
    """Tests for business rule validations added via typed validators."""

    def test_memory_embed_timeout_sec_zero_rejected(self) -> None:
        cfg = {**_MIN_CFG, "memory_embed_timeout_sec": 0}
        with pytest.raises(
            ConfigReloadValidationError, match="memory_embed_timeout_sec"
        ):
            _build_memory_config(cfg)

    @pytest.mark.parametrize("value", [0, -1, "10"])
    def test_memory_embed_query_max_chars_invalid_rejected(self, value: object) -> None:
        cfg = {**_MIN_CFG, "memory_embed_query_max_chars": value}
        with pytest.raises(
            (ConfigReloadValidationError, TypeError, ValueError),
            match="memory_embed_query_max_chars",
        ):
            _build_memory_config(cfg)

    def test_memory_max_inject_episodic_negative_rejected(self) -> None:
        cfg = {**_MIN_CFG, "memory_max_inject_episodic": -1}
        with pytest.raises(
            ConfigReloadValidationError, match="memory_max_inject_episodic"
        ):
            _build_memory_config(cfg)


# ── Resolver wiring + PyYAML dependency (REQ-002 / REQ-005) ───────────────────


class TestResolvedConfigDir:
    """REQ-002: resolved_config_dir() delegates to the shared resolver."""

    def test_resolved_config_dir_is_resolver_derived(self) -> None:
        """resolved_config_dir() returns resolve_config_dir() (no stale scripts/config)."""
        from pathlib import Path

        from agent.config_builders import resolved_config_dir
        from shared.runtime_paths import resolve_config_dir

        resolved = resolved_config_dir()
        assert resolved == resolve_config_dir()
        assert isinstance(resolved, Path)


class TestPyYAMLImport:
    """REQ-005: PyYAML is a declared dependency and importable."""

    def test_import_yaml_resolves(self) -> None:
        """import yaml resolves (PyYAML>=6.0 is a direct dependency of llmagent)."""
        import yaml

        assert hasattr(yaml, "safe_load")
        assert hasattr(yaml, "dump")


# ── Characterization tests for the paths the suite left uncovered ─────────────
#
# These lock behavior the refactor of scripts/agent/config_builders.py must
# preserve: the diagnostics sensitive_fields fallback, the tool-registry failure
# conversion, the production-validation warning path, and the single empty-string
# fallback rule (`_or_default`: an absent key and an explicit "" both fall back to
# the default).


class TestDiagnosticsSensitiveFieldsFallback:
    """A wrong-typed sensitive_fields is refused; an absent key stays empty."""

    @pytest.mark.characterization
    def test_list_becomes_a_frozenset(self) -> None:
        cfg = _build_diagnostics_config(
            {"diagnostics": {"sensitive_fields": ["api_key", "token"]}}
        )

        assert cfg.sensitive_fields == frozenset({"api_key", "token"})

    @pytest.mark.characterization
    @pytest.mark.parametrize("raw", ["api_key", {"api_key": 1}, 1, ["api_key", 1]])
    def test_wrong_type_is_refused_without_echoing_the_value(self, raw: object) -> None:
        with pytest.raises(ValueError) as exc_info:
            _build_diagnostics_config({"diagnostics": {"sensitive_fields": raw}})

        assert "diagnostics.sensitive_fields" in str(exc_info.value)
        assert "api_key" not in str(exc_info.value)

    @pytest.mark.characterization
    def test_a_frozenset_from_a_reload_payload_is_accepted(self) -> None:
        cfg = _build_diagnostics_config(
            {"diagnostics": {"sensitive_fields": frozenset({"token"})}}
        )

        assert cfg.sensitive_fields == frozenset({"token"})

    @pytest.mark.characterization
    def test_absent_key_becomes_an_empty_frozenset(self) -> None:
        assert _build_diagnostics_config({}).sensitive_fields == frozenset()


class TestToolRegistryFailureConversion:
    """Characterization: both registry failure modes become ConfigReloadValidationError."""

    @pytest.mark.characterization
    def test_value_error_is_rewrapped_with_the_registry_prefix(self) -> None:
        with patch("agent.config_builders.get_registry") as mock_registry:
            mock_registry.return_value.get_all_tool_names.side_effect = ValueError(
                "duplicate tool name"
            )

            with pytest.raises(
                match="Tool registry resolution failed during config build: duplicate tool name",
            ):
                build_agent_config({**_MIN_CFG})

    @pytest.mark.characterization
    def test_import_error_is_rewrapped_with_the_registry_prefix(self) -> None:
        with patch("agent.config_builders.get_registry") as mock_registry:
            mock_registry.return_value.get_all_tool_names.side_effect = ImportError(
                "registry module missing"
            )

            with pytest.raises(
                match="Tool registry module unavailable during config build: registry module missing",
            ):
                build_agent_config({**_MIN_CFG})


class TestProductionValidationWarningPath:
    """Characterization: warnings are logged and never abort the build."""

    @pytest.mark.characterization
    def test_warnings_are_logged_and_the_build_completes(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        cfg = {
            **_MIN_CFG,
        }
        with (
            caplog.at_level(logging.WARNING, logger="agent.config_builders"),
            patch(
                "agent.production_config_validator.ProductionConfigValidator.validate"
            ) as mock_validate,
        ):
            mock_validate.return_value = MagicMock(errors=[], warnings=["warn one"])
            result = build_agent_config(cfg)

        assert isinstance(result, AgentConfig)
        assert any("warn one" in r.message for r in caplog.records)


class TestEmptyStringFallbackIdioms:
    """Characterization: one fallback rule — absent key and explicit "" both fall back."""

    @pytest.mark.characterization
    def test_empty_string_and_absent_key_both_yield_the_default(self) -> None:
        assert _build_llm_config({"llm_url": ""}).llm_url == ""
        assert _build_llm_config({"llm_url": None}).llm_url == ""

    @pytest.mark.characterization
    def test_non_empty_default_replaces_an_explicit_empty_string(self) -> None:
        """A builder default wins over an explicit "" in the config."""
        cfg = build_agent_config(
            {
                **_MIN_CFG,
                "otel_service_name": "",
            }
        )

        assert cfg.obs.otel_service_name == "llm-agent"

    @pytest.mark.characterization
    def test_get_str_or_default_treats_empty_string_as_unset(self) -> None:
        assert _get_str_or_default({"k": ""}, "k", "fallback") == "fallback"

    @pytest.mark.characterization
    def test_configured_leaves_out_unset_keys(self) -> None:
        getters = {"absent": _get_int, "empty": _get_str, "set": _get_int}

        assert _configured({"empty": "", "set": 7}, getters) == {"set": 7}

    def test_configured_rejects_a_wrong_type(self) -> None:
        with pytest.raises(ConfigReloadValidationError):
            _configured({"k": ""}, {"k": _get_int})


# ── Builder exception type (P22) ──────────────────────────────────────────────


class TestBuilderExceptionTypeUniformity:
    """Every builder reports a rejected value as ConfigReloadValidationError.

    Before `_build_model()` only the memory and approval builders wrapped the failure,
    so `context_protected_tokens=-1` reached the caller as a bare dataclass ValueError while
    `memory_fts_limit=0` arrived as a ConfigReloadValidationError.
    """

    def test_llm_builder_wraps_a_negative_token_amount(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="context_protected_tokens"
        ):
            _build_llm_config({"context_protected_tokens": -1})

    def test_tool_builder_wraps_a_zero_dedup_limit(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="tool_dedup_max_repeats"):
            _build_tool_config({"tool_dedup_max_repeats": 0})


# ── Startup-side rejection of the inputs the reload path used to accept ────────
#
# REQ-001 / AC-1: the startup builders and the reload path run one parser, so every
# input listed in the Plan's "Newly rejected inputs" is rejected here too. The MCP
# table half of that list is pinned by tests/shared/test_mcp_config.py.


class TestStartupRejectsNewlyRejectedInputs:
    """Each newly rejected reload payload value is rejected by the startup builder."""

    @pytest.mark.parametrize(
        ("builder", "key", "value", "expected"),
        [
            # Registry string fields given as a number or a boolean.
            (_build_llm_config, "llm_url", 7, "must be str"),
            (_build_llm_config, "llm_url", True, "must be str, got bool"),
            (_build_memory_config, "memory_embed_url", 7, "must be str"),
            (_build_tool_config, "tool_policy_mode", True, "must be str, got bool"),
            (_build_approval_config, "allowed_root", 7, "must be str"),
            # Registry integer fields given as a string or a boolean.
            (_build_llm_config, "llm_max_tokens", "1024", "must be int"),
            (_build_llm_config, "llm_max_tokens", True, "must be int, got bool"),
            (_build_llm_config, "http_timeout", "30", "must be float"),
            (_build_llm_config, "http_timeout", True, "must be float, got bool"),
            (_build_tool_config, "max_tool_turns", "5", "must be int"),
            (_build_tool_config, "max_tool_turns", True, "must be int"),
            (_build_tool_config, "tool_result_max_llm_tokens", "8000", "must be int"),
            (_build_tool_config, "tool_result_max_llm_tokens", False, "must be int"),
            # Registry float fields given as a boolean.
            (_build_llm_config, "llm_temperature", True, "must be float, got bool"),
            (
                _build_llm_config,
                "llm_retry_base_delay",
                False,
                "must be float, got bool",
            ),
            # Registry bool fields given as a number or a string.
            (_build_memory_config, "memory_local_only", 1, "must be bool"),
            (_build_memory_config, "memory_local_only", "true", "must be bool"),
            (_build_memory_config, "memory_embed_enabled", 0, "must be bool"),
            (_build_tool_config, "serial_tool_calls", 1, "must be bool"),
            (_build_tool_config, "serial_tool_calls", "false", "must be bool"),
            # A list field given as a non-sequence.
            (_build_tool_config, "plan_blocked_tools", "write_file", "must be list"),
            (_build_tool_config, "plan_blocked_tools", 7, "must be list"),
        ],
    )
    def test_value_is_rejected_naming_the_field(
        self,
        builder: Callable[[dict[str, Any]], Any],
        key: str,
        value: Any,
        expected: str,
    ) -> None:
        with pytest.raises(ConfigReloadValidationError, match=expected) as excinfo:
            builder({**_SECTION_FLOOR, key: value})
        assert key in str(excinfo.value)

    def test_the_rejected_value_is_not_in_the_message(self) -> None:
        class SecretValue:
            def __repr__(self) -> str:
                return "<http://secret.internal>"

        with pytest.raises(ConfigReloadValidationError) as excinfo:
            _build_llm_config({**_SECTION_FLOOR, "llm_url": SecretValue()})
        assert "secret.internal" not in str(excinfo.value)

    def test_a_str_field_value_is_accepted_and_not_rewritten(self) -> None:
        cfg = _build_llm_config({**_SECTION_FLOOR, "llm_url": "http://llm.local"})
        assert cfg.llm_url == "http://llm.local"


class TestCandidateBuildEntry:
    """REQ-002: the reload path builds its candidate with the startup entry point."""

    def test_candidate_is_typed_and_the_payload_is_not_mutated(self) -> None:
        payload = {**_MIN_CFG, "llm_max_tokens": 512}
        before = copy.deepcopy(payload)

        candidate = build_agent_config(payload)

        assert isinstance(candidate, AgentConfig)
        assert candidate.llm.llm_max_tokens == 512
        assert payload == before

    def test_candidate_is_a_new_object_not_a_live_section(self) -> None:
        payload = {**_MIN_CFG}
        candidate = build_agent_config(payload)
        rebuilt = build_agent_config(payload)

        assert candidate is not rebuilt
        assert candidate.llm is not rebuilt.llm

    def test_a_wrong_typed_value_aborts_the_candidate_build(self) -> None:
        # The candidate phase must fail before it returns a partial candidate.
        with pytest.raises(ConfigReloadValidationError, match="llm_max_tokens"):
            build_agent_config({**_MIN_CFG, "llm_max_tokens": True})

    def test_renderer_roundtrip_rebuilds_the_same_config(self) -> None:
        """The payload renderer must cover every key the builders read.

        The reload candidate is `build_agent_config` over the live config rendered
        back to payload shape, so a key the renderer omits silently resets to the
        builder default. Round-tripping a fixture config pins the renderer against
        drift.
        """
        from agent.config_builders import agent_config_payload

        from tests.agent._config_test_defaults import reload_fixture_config

        cfg = reload_fixture_config()
        rebuilt = build_agent_config(agent_config_payload(cfg))

        assert dataclasses.asdict(rebuilt) == dataclasses.asdict(cfg)

    def test_production_validation_runs_on_the_candidate_path(self) -> None:
        payload = {**_MIN_CFG}
        with patch(
            "agent.production_config_validator.ProductionConfigValidator.validate"
        ) as mock_validate:
            mock_validate.return_value = MagicMock(errors=[], warnings=[])
            build_agent_config(payload)

        assert mock_validate.call_args.kwargs["known_tools"] is not None
        assert mock_validate.call_args.args[0] is payload


class TestStartupRunsRegistryValidators:
    """Startup applies the registry's semantic rules, not only the declared type rules.

    The reload candidate is built through the same entry point, so a value the
    registry rejects must fail on both paths (REQ-001, REQ-010).
    """

    def test_a_registry_rule_rejects_what_the_dataclass_accepts(self) -> None:
        # max_tool_turns has no range check in ToolConfig.__post_init__: only the
        # registry entry carries the positive rule, so the registry pass is what
        # rejects it. The reload candidate path raises the same error for the same
        # value because it builds through this entry point.
        with pytest.raises(
            ConfigReloadValidationError, match="max_tool_turns"
        ) as excinfo:
            build_agent_config({**_MIN_CFG, "max_tool_turns": 0})

        assert "max_tool_turns" in str(excinfo.value)


# ── MCP payload key ownership (ADR-002 INV-04) ─────────────────────────────────

# Test-owned copy of the Agent-side connection MCP key set. Deliberately not
# derived from scripts/shared/mcp_config.py: widening the source set must fail
# this test rather than widen the expectation with it (REQ-002).
CONNECTION_OWNED_SERVER_KEYS = frozenset(
    {
        "transport",
        "url",
        "startup_mode",
        "cmd",
        "env",
        "credential_env",
        "call_timeout_sec",
        "health_timeout",
        "startup_timeout_sec",
        "startup_stagger_delay_sec",
        "max_stderr_log_size_mb",
        "max_stderr_log_files",
        "auth_token",
        "control_auth_token",
        "role",
        "required",
    }
)


class TestMcpPayloadConnectionOnlyKeys:
    """ADR-002 INV-04: the Agent-side MCP payload carries no server-owned
    setting; each server section holds only the connection-owned keys."""

    def test_payload_server_sections_carry_only_connection_owned_keys(self) -> None:
        cfg_dict = {
            **_MIN_CFG,
            "mcp_servers": {
                "test-server": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9999",
                    "auth_token": "test-token",
                },
                "second-server": {
                    "transport": "http",
                    "url": "http://127.0.0.1:9998",
                    "auth_token": "second-token",
                    "role": "search",
                    "env": {"SECOND": "value"},
                    "credential_env": ("SECOND_TOKEN",),
                    "required": False,
                },
            },
        }
        payload = agent_config_payload(build_agent_config(cfg_dict))
        servers = payload["mcp_servers"]
        assert set(servers) == {"test-server", "second-server"}
        for server_key, section in servers.items():
            extra = sorted(set(section) - CONNECTION_OWNED_SERVER_KEYS)
            missing = sorted(CONNECTION_OWNED_SERVER_KEYS - set(section))
            assert not extra, f"{server_key}: unexpected keys {extra}"
            assert not missing, f"{server_key}: missing keys {missing}"
