"""tests/agent/services/test_typed_validators.py

Unit tests for typed boundary extraction helpers.

The type rules live in scripts/shared/config_field_types.py. These tests pin the
delegating layer's contract: the field path in the raised message, the bool rejection,
the values the getters keep accepting, and the *_nonempty helpers' return-None-on-empty
contract (REQ-001, REQ-011).
"""

from __future__ import annotations

import re
from typing import Any

import pytest
from agent.config_dataclasses import (
    LLMConfig,
    RepositoryContextConfig,
    RepositoryContextSourceConfig,
)
from agent.services.config_validators import (
    LLM_RESPONSE_RESERVE_MAX,
    LLM_SAFETY_MARGIN_MIN,
    REPOSITORY_CONTEXT_AUTHORITIES,
    validate_llm_context_window_tokens,
    validate_llm_response_reserve_tokens,
    validate_llm_safety_margin_tokens,
    validate_repository_context_enabled,
    validate_repository_context_max_files,
    validate_repository_context_max_total_chars,
    validate_repository_context_reload_behavior,
    validate_repository_context_sources,
)
from agent.services.exceptions import ConfigReloadValidationError
from agent.services.typed_validators import (
    _apply_dict_nonempty,
    _apply_list_nonempty,
    _apply_str_nonempty,
    _get_bool,
    _get_dict,
    _get_dict_nonempty,
    _get_float,
    _get_int,
    _get_list,
    _get_list_nonempty,
    _get_str,
    _get_str_nonempty,
)

_EMPTY_CFG: dict[str, object] = {}

_REQUIRED_KEYS: dict[str, object] = {
    "int_val": 42,
    "float_val": 3.14,
    "bool_val": True,
    "str_val": "hello",
    "list_val": ["a"],
    "dict_val": {"k": "v"},
}

_MISSING_KEYS: dict[str, object] = {}

# --- _get_int ---


class TestGetInt:
    def test_present_value_returns_int(self) -> None:
        assert _get_int(_REQUIRED_KEYS, "int_val") == 42

    def test_present_value_with_required_true_returns_int(self) -> None:
        assert _get_int(_REQUIRED_KEYS, "int_val", required=True) == 42

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_int(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_false_returns_none(self) -> None:
        assert _get_int(_MISSING_KEYS, "missing_key", required=False) is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_int(_MISSING_KEYS, "missing_key", required=True)

    def test_bool_subclass_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be int"):
            _get_int({"key": True}, "key")

    def test_string_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be int"):
            _get_int({"key": "42"}, "key")

    def test_error_names_the_field_path_and_excludes_the_value(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'llm_max_tokens' must be int",
        ) as excinfo:
            _get_int({"llm_max_tokens": "1024"}, "llm_max_tokens")
        assert "1024" not in str(excinfo.value)


# --- _get_float ---


class TestGetFloat:
    def test_present_value_returns_float(self) -> None:
        assert _get_float(_REQUIRED_KEYS, "float_val") == 3.14

    def test_present_value_with_required_true_returns_float(self) -> None:
        assert _get_float(_REQUIRED_KEYS, "float_val", required=True) == 3.14

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_float(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_float(_MISSING_KEYS, "missing_key", required=True)

    def test_bool_subclass_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be float"):
            _get_float({"key": True}, "key")

    def test_int_coerces_to_float(self) -> None:
        assert _get_float({"key": 42}, "key") == 42.0

    def test_error_names_the_field_path_and_excludes_the_value(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'llm_temperature' must be float",
        ) as excinfo:
            _get_float({"llm_temperature": "0.2"}, "llm_temperature")
        assert "0.2" not in str(excinfo.value)


# --- _get_bool ---


class TestGetBool:
    def test_present_value_returns_bool(self) -> None:
        assert _get_bool(_REQUIRED_KEYS, "bool_val") is True

    def test_present_value_with_required_true_returns_bool(self) -> None:
        assert _get_bool(_REQUIRED_KEYS, "bool_val", required=True) is True

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_bool(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_bool(_MISSING_KEYS, "missing_key", required=True)

    def test_int_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be bool"):
            _get_bool({"key": 1}, "key")

    def test_error_names_the_field_path_and_excludes_the_value(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'serial_tool_calls' must be bool, got int",
        ) as excinfo:
            _get_bool({"serial_tool_calls": 1}, "serial_tool_calls")
        assert "got bool" not in str(excinfo.value)


# --- _get_str ---


class TestGetStr:
    def test_present_value_returns_str(self) -> None:
        assert _get_str(_REQUIRED_KEYS, "str_val") == "hello"

    def test_present_value_with_required_true_returns_str(self) -> None:
        assert _get_str(_REQUIRED_KEYS, "str_val", required=True) == "hello"

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_str(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_str(_MISSING_KEYS, "missing_key", required=True)

    def test_int_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be str"):
            _get_str({"key": 42}, "key")

    def test_error_names_the_field_path_and_excludes_the_value(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'memory_embed_url' must be str, got int",
        ) as excinfo:
            _get_str({"memory_embed_url": 7}, "memory_embed_url")
        assert "7" not in str(excinfo.value)

    def test_empty_string_is_a_configured_value(self) -> None:
        # config/agent.toml carries tokenize_url = ""; _or_default applies the default.
        assert _get_str({"tokenize_url": ""}, "tokenize_url") == ""

    def test_whitespace_only_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must not be empty"):
            _get_str({"tokenize_url": "   "}, "tokenize_url")


# --- _get_list ---


class TestGetList:
    def test_present_value_returns_list(self) -> None:
        assert _get_list(_REQUIRED_KEYS, "list_val") == ["a"]

    def test_present_value_with_required_true_returns_list(self) -> None:
        assert _get_list(_REQUIRED_KEYS, "list_val", required=True) == ["a"]

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_list(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_list(_MISSING_KEYS, "missing_key", required=True)

    def test_tuple_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be list"):
            _get_list({"key": ("a",)}, "key")

    def test_str_raises_rather_than_being_split(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be list, got str"):
            _get_list({"key": "abc"}, "key")

    def test_empty_list_is_accepted_at_the_getter(self) -> None:
        # config/agent.toml carries approval_github_allowed_repos = []; the registry
        # entry decides whether an empty list is valid for the field.
        assert _get_list({"allowed_tools": []}, "allowed_tools") == []

    def test_non_str_element_raises_naming_the_index(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'masked_fields\[1\]' must be str",
        ) as excinfo:
            _get_list({"masked_fields": ["content", 7]}, "masked_fields")
        assert "7" not in str(excinfo.value)


# --- _get_dict ---


class TestGetDict:
    def test_present_value_returns_dict(self) -> None:
        assert _get_dict(_REQUIRED_KEYS, "dict_val") == {"k": "v"}

    def test_present_value_with_required_true_returns_dict(self) -> None:
        assert _get_dict(_REQUIRED_KEYS, "dict_val", required=True) == {"k": "v"}

    def test_missing_key_without_required_returns_none(self) -> None:
        assert _get_dict(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError, match="is required but missing"
        ):
            _get_dict(_MISSING_KEYS, "missing_key", required=True)

    def test_list_raises(self) -> None:
        with pytest.raises(ConfigReloadValidationError, match="must be dict"):
            _get_dict({"key": []}, "key")

    def test_mixed_value_types_are_accepted(self) -> None:
        # config/agent.toml carries tool_concurrency_limits with integer values.
        limits = {"file_read": 4, "file_write": 1}
        assert (
            _get_dict({"tool_concurrency_limits": limits}, "tool_concurrency_limits")
            == limits
        )

    def test_empty_dict_is_accepted(self) -> None:
        assert _get_dict({"diagnostics": {}}, "diagnostics") == {}

    def test_error_names_the_field_path(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'diagnostics' must be dict, got str",
        ):
            _get_dict({"diagnostics": "x"}, "diagnostics")


# --- the *_nonempty helpers ---


class TestNonemptyGetters:
    """The helpers return None for an empty value instead of raising (REQ-001).

    The emptiness decision for a field belongs to the registry allow_empty flag, not to
    these helpers; the type check they inherit from the plain getter still applies.
    """

    def test_missing_key_returns_none(self) -> None:
        assert _get_list_nonempty(_MISSING_KEYS, "missing_key") is None
        assert _get_str_nonempty(_MISSING_KEYS, "missing_key") is None
        assert _get_dict_nonempty(_MISSING_KEYS, "missing_key") is None

    def test_missing_key_with_required_true_raises(self) -> None:
        for getter in (_get_list_nonempty, _get_str_nonempty, _get_dict_nonempty):
            with pytest.raises(
                ConfigReloadValidationError, match="is required but missing"
            ):
                getter(_MISSING_KEYS, "missing_key", required=True)

    def test_empty_value_returns_none(self) -> None:
        assert _get_list_nonempty({"key": []}, "key") is None
        assert _get_str_nonempty({"key": ""}, "key") is None
        assert _get_dict_nonempty({"key": {}}, "key") is None

    def test_nonempty_value_is_returned(self) -> None:
        assert _get_list_nonempty({"key": ["a"]}, "key") == ["a"]
        assert _get_str_nonempty({"key": "a"}, "key") == "a"
        assert _get_dict_nonempty({"key": {"a": 1}}, "key") == {"a": 1}

    def test_wrong_type_raises_naming_the_field(self) -> None:
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'allowed_tools' must be list, got str",
        ):
            _get_list_nonempty({"allowed_tools": "a"}, "allowed_tools")
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'otel_endpoint' must be str, got int",
        ):
            _get_str_nonempty({"otel_endpoint": 7}, "otel_endpoint")
        with pytest.raises(
            ConfigReloadValidationError,
            match=r"config key 'diagnostics' must be dict, got list",
        ):
            _get_dict_nonempty({"diagnostics": []}, "diagnostics")

    def test_a_whitespace_only_string_is_not_an_empty_value(self) -> None:
        # The shared rule rejects it as a value, so the helper never sees it to return None.
        with pytest.raises(ConfigReloadValidationError, match="must not be empty"):
            _get_str_nonempty({"otel_endpoint": "   "}, "otel_endpoint")


class TestNonemptyAppliers:
    """The appliers call the setter only for a present, non-empty value."""

    def test_setter_runs_for_a_nonempty_value(self) -> None:
        seen: list[object] = []
        _apply_list_nonempty({"key": ["a"]}, "key", seen.append)
        _apply_str_nonempty({"key": "b"}, "key", seen.append)
        _apply_dict_nonempty({"key": {"c": 1}}, "key", seen.append)
        assert seen == [["a"], "b", {"c": 1}]

    def test_setter_does_not_run_for_a_missing_or_empty_value(self) -> None:
        seen: list[object] = []
        _apply_list_nonempty({}, "key", seen.append)
        _apply_str_nonempty({}, "key", seen.append)
        _apply_dict_nonempty({}, "key", seen.append)
        _apply_list_nonempty({"key": []}, "key", seen.append)
        _apply_str_nonempty({"key": ""}, "key", seen.append)
        _apply_dict_nonempty({"key": {}}, "key", seen.append)
        assert seen == []

    def test_wrong_type_raises_before_the_setter_runs(self) -> None:
        seen: list[object] = []
        with pytest.raises(ConfigReloadValidationError, match="must be list"):
            _apply_list_nonempty({"key": "a"}, "key", seen.append)
        assert seen == []


# --- Repository Context section validators ---


_DEFAULT_SOURCES: list[Any] = [
    RepositoryContextSourceConfig(path="docs/adr.md", authority="canonical")
]


def _repository_context(
    *,
    sources: list[Any] = _DEFAULT_SOURCES,
    enabled: bool = True,
    max_files: int = 5,
    max_total_chars: int = 2000,
    reload_behavior: str = "atomic_candidate",
) -> RepositoryContextConfig:
    """Build a valid section and apply the given overrides to it."""
    return RepositoryContextConfig(
        repository_context_enabled=enabled,
        repository_context_sources=sources,
        repository_context_max_files=max_files,
        repository_context_max_total_chars=max_total_chars,
        repository_context_reload_behavior=reload_behavior,
    )


class TestRepositoryContextValidators:
    """The section-level rules for the Repository Context keys (REQ-001)."""

    def test_valid_section_passes_every_rule(self) -> None:
        cfg = _repository_context()
        validate_repository_context_enabled(cfg)
        validate_repository_context_sources(cfg)
        validate_repository_context_max_files(cfg)
        validate_repository_context_max_total_chars(cfg)
        validate_repository_context_reload_behavior(cfg)

    def test_authority_set_is_the_one_definition_of_the_approved_values(self) -> None:
        assert REPOSITORY_CONTEXT_AUTHORITIES == frozenset({"canonical", "observed"})
        assert "instruction" not in REPOSITORY_CONTEXT_AUTHORITIES

    def test_authority_outside_the_approved_set_is_rejected(self) -> None:
        cfg = _repository_context(
            sources=[
                RepositoryContextSourceConfig(
                    path="docs/adr.md", authority="instruction"
                )
            ]
        )
        with pytest.raises(ValueError, match="must be one of"):
            validate_repository_context_sources(cfg)

    def test_duplicate_path_is_rejected(self) -> None:
        cfg = _repository_context(
            sources=[
                RepositoryContextSourceConfig(path="docs/adr.md"),
                RepositoryContextSourceConfig(path="docs/adr.md"),
            ]
        )
        with pytest.raises(ValueError, match="duplicates a configured path"):
            validate_repository_context_sources(cfg)

    def test_absolute_path_is_rejected(self) -> None:
        cfg = _repository_context(
            sources=[RepositoryContextSourceConfig(path="/opt/llm/secret.md")]
        )
        with pytest.raises(ValueError, match="must be a relative path"):
            validate_repository_context_sources(cfg)

    def test_message_names_the_key_and_entry_position_not_the_value(self) -> None:
        """REQ-011: a configured path can carry a token, so it is never echoed."""
        cfg = _repository_context(
            sources=[RepositoryContextSourceConfig(path="/opt/llm/do-not-echo.md")]
        )
        with pytest.raises(ValueError) as exc_info:
            validate_repository_context_sources(cfg)
        assert "do-not-echo" not in str(exc_info.value)
        assert "repository_context_sources.entry[0].path" in str(exc_info.value)

    def test_entry_with_no_path_is_rejected(self) -> None:
        cfg = _repository_context(sources=[{}])
        with pytest.raises(ValueError, match="must be str"):
            validate_repository_context_sources(cfg)

    def test_empty_list_is_accepted_only_while_the_section_is_disabled(self) -> None:
        validate_repository_context_sources(
            _repository_context(sources=[], enabled=False)
        )
        with pytest.raises(ValueError, match="must not be empty"):
            validate_repository_context_sources(_repository_context(sources=[]))

    def test_a_mapping_entry_and_a_built_entry_reach_the_same_rules(self) -> None:
        """The reload candidate replaces the section with the raw config mapping.

        Both shapes must produce the same result, otherwise AC-1 parity between the
        startup build and the reload path breaks for the structured source list.
        """
        for entry in (
            {"path": "docs/adr.md", "authority": "instruction"},
            RepositoryContextSourceConfig(path="docs/adr.md", authority="instruction"),
        ):
            with pytest.raises(ValueError, match="must be one of"):
                validate_repository_context_sources(
                    _repository_context(sources=[entry])
                )

    def test_out_of_range_limits_are_rejected(self) -> None:
        # 0 is the row 1 default (not configured), so only a negative limit is out of range.
        cfg = _repository_context(max_files=-1)
        with pytest.raises(
            ValueError, match="repository_context_max_files must be >= 0"
        ):
            validate_repository_context_max_files(cfg)

    def test_an_unconfigured_limit_is_accepted(self) -> None:
        validate_repository_context_max_files(_repository_context())
        validate_repository_context_max_total_chars(_repository_context())

    def test_reload_behavior_outside_the_approved_value_is_rejected(self) -> None:
        cfg = _repository_context(reload_behavior="merge")
        with pytest.raises(ValueError, match="must be 'atomic_candidate'"):
            validate_repository_context_reload_behavior(cfg)


class TestLLMBudgetValidators:
    """The rules for the three budget keys (REQ-004).

    `None` is the automatic-value marker, so it is accepted and not validated; a
    configured value is checked by the type rule first, then by its numeric rule.
    The cap and the minimum are the plan's recorded numbers, not a confirmed
    contract.
    """

    def _llm(self, **values: object) -> LLMConfig:
        return LLMConfig(**values)

    def test_unset_marker_is_accepted_by_every_rule(self) -> None:
        cfg = LLMConfig()
        validate_llm_context_window_tokens(cfg)
        validate_llm_response_reserve_tokens(cfg)
        validate_llm_safety_margin_tokens(cfg)

    def test_configured_values_inside_the_rules_are_accepted(self) -> None:
        cfg = LLMConfig(
            llm_context_window_tokens=32768,
            llm_response_reserve_tokens=4096,
            llm_safety_margin_tokens=512,
        )
        validate_llm_context_window_tokens(cfg)
        validate_llm_response_reserve_tokens(cfg)
        validate_llm_safety_margin_tokens(cfg)

    def test_window_below_the_positive_rule_is_rejected(self) -> None:
        with pytest.raises(
            ValueError, match="llm_context_window_tokens must be > 0, got 0"
        ):
            validate_llm_context_window_tokens(LLMConfig(llm_context_window_tokens=0))

    def test_zero_is_not_read_as_disabled_for_the_reserve(self) -> None:
        # `context_token_limit`'s zero-as-disabled meaning must not be reused here.
        with pytest.raises(
            ValueError, match="llm_response_reserve_tokens must be > 0, got 0"
        ):
            validate_llm_response_reserve_tokens(
                LLMConfig(llm_response_reserve_tokens=0)
            )

    def test_reserve_above_the_recorded_cap_is_rejected(self) -> None:
        with pytest.raises(
            ValueError,
            match=f"llm_response_reserve_tokens must be <= {LLM_RESPONSE_RESERVE_MAX}",
        ):
            validate_llm_response_reserve_tokens(
                LLMConfig(llm_response_reserve_tokens=LLM_RESPONSE_RESERVE_MAX + 1)
            )

    def test_margin_below_the_recorded_minimum_is_rejected(self) -> None:
        with pytest.raises(
            ValueError,
            match=f"llm_safety_margin_tokens must be >= {LLM_SAFETY_MARGIN_MIN}",
        ):
            validate_llm_safety_margin_tokens(
                LLMConfig(llm_safety_margin_tokens=LLM_SAFETY_MARGIN_MIN - 1)
            )

    def test_wrong_typed_value_is_rejected_by_the_type_rule_first(self) -> None:
        # REQ-001: the same message the startup builders produce, naming the key.
        for key, validator in (
            ("llm_context_window_tokens", validate_llm_context_window_tokens),
            ("llm_response_reserve_tokens", validate_llm_response_reserve_tokens),
            ("llm_safety_margin_tokens", validate_llm_safety_margin_tokens),
        ):
            cfg = LLMConfig.__new__(LLMConfig)
            setattr(cfg, key, "1024")
            with pytest.raises(
                ValueError,
                match=re.escape(f"config key '{key}' must be int, got str"),
            ):
                validator(cfg)
