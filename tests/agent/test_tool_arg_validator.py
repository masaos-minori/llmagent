"""tests/test_tool_arg_validator.py

Unit tests for tool_arg_validator.py: schema-based argument validation.
"""

from __future__ import annotations

from typing import Any, cast

import pytest
from agent.tool_arg_validator import (
    _CUSTOM_VALIDATORS,
    ValidationResult,
    _check_type_validation,
    register_custom_validator,
    validate_tool_arguments,
)

from tests.agent._producer_registry import make_producer_registry


class TestValidationResult:
    def test_success_defaults_reason_to_empty(self) -> None:
        v = ValidationResult(success=True)
        assert v.success is True
        assert v.reason == ""

    def test_failure_contains_reason(self) -> None:
        v = ValidationResult(success=False, reason="missing fields")
        assert v.success is False
        assert v.reason == "missing fields"

    def test_frozen_dataclass_cannot_be_modified(self) -> None:
        v = ValidationResult(success=True)
        with pytest.raises(Exception):
            setattr(v, "success", False)


class TestValidateToolArgumentsEmptySchema:
    def test_none_schema_rejected(self) -> None:
        result = validate_tool_arguments(
            "read_file", {"path": "/tmp/f"}, cast("Any", None)
        )
        assert result.success is False
        assert "read_file" in result.reason
        assert "input schema" in result.reason

    def test_empty_dict_schema_rejected(self) -> None:
        result = validate_tool_arguments("read_file", {"path": "/tmp/f"}, {})
        assert result.success is False
        assert "read_file" in result.reason
        assert "input schema" in result.reason

    def test_missing_required_with_empty_schema_rejected(self) -> None:
        schema: dict = {}
        result = validate_tool_arguments("read_file", {}, schema)
        assert result.success is False
        assert "read_file" in result.reason

    def test_empty_schema_rejected_with_allow_extra_fields(self) -> None:
        result = validate_tool_arguments(
            "read_file", {"path": "/tmp/f"}, {}, allow_extra_fields=True
        )
        assert result.success is False
        assert "read_file" in result.reason
        assert "input schema" in result.reason

    def test_zero_argument_schema_accepted(self) -> None:
        schema = {"type": "object", "properties": {}}
        result = validate_tool_arguments("read_file", {}, schema)
        assert result.success is True


class TestValidateToolArgumentsRequiredFields:
    def test_all_required_fields_present(self) -> None:
        schema = {
            "type": "object",
            "required": ["path", "mode"],
            "properties": {
                "path": {"type": "string"},
                "mode": {"type": "string"},
            },
        }
        result = validate_tool_arguments(
            "read_file", {"path": "/tmp/f", "mode": "r"}, schema
        )
        assert result.success is True

    def test_missing_one_required_field(self) -> None:
        schema = {
            "type": "object",
            "required": ["path", "mode"],
            "properties": {
                "path": {"type": "string"},
                "mode": {"type": "string"},
            },
        }
        result = validate_tool_arguments("read_file", {"path": "/tmp/f"}, schema)
        assert result.success is False
        assert "Missing required fields" in result.reason

    def test_missing_all_required_fields(self) -> None:
        schema = {
            "type": "object",
            "required": ["path", "mode"],
            "properties": {
                "path": {"type": "string"},
                "mode": {"type": "string"},
            },
        }
        result = validate_tool_arguments("read_file", {}, schema)
        assert result.success is False
        assert "path" in result.reason
        assert "mode" in result.reason

    def test_no_required_array_rejects_extra_fields(self) -> None:
        schema = {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
            },
        }
        result = validate_tool_arguments("read_file", {"extra": "field"}, schema)
        assert result.success is False
        assert "extra" in result.reason


class TestValidateToolArgumentsExtraFields:
    def test_no_extra_fields_allowed_by_default(self) -> None:
        schema = {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string"},
            },
        }
        result = validate_tool_arguments(
            "read_file",
            {"path": "/tmp/f", "extra": "malicious"},
            schema,
        )
        assert result.success is False
        assert "extra" in result.reason

    def test_extra_fields_allowed_when_flag_set(self) -> None:
        schema = {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string"},
            },
        }
        result = validate_tool_arguments(
            "read_file",
            {"path": "/tmp/f", "extra": "allowed"},
            schema,
            allow_extra_fields=True,
        )
        assert result.success is True

    def test_multiple_extra_fields_detected(self) -> None:
        schema = {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string"},
            },
        }
        result = validate_tool_arguments(
            "read_file",
            {"path": "/tmp/f", "a": 1, "b": 2},
            schema,
        )
        assert result.success is False
        assert "a" in result.reason
        assert "b" in result.reason

    def test_properties_absent_rejects_extra(self) -> None:
        schema = {
            "type": "object",
            "required": ["path"],
        }
        result = validate_tool_arguments(
            "read_file",
            {"path": "/tmp/f", "extra": "field"},
            schema,
        )
        assert result.success is False
        assert "read_file" in result.reason
        assert "properties" in result.reason

    def test_properties_absent_escape_hatch_allows_extra(self) -> None:
        schema = {
            "type": "object",
            "required": ["path"],
        }
        result = validate_tool_arguments(
            "read_file",
            {"path": "/tmp/f", "extra": "allowed"},
            schema,
            allow_extra_fields=True,
        )
        assert result.success is True


class TestValidateToolArgumentsTypeValidation:
    def test_correct_types_pass(self) -> None:
        schema = {
            "type": "object",
            "required": ["count", "name"],
            "properties": {
                "count": {"type": "integer"},
                "name": {"type": "string"},
            },
        }
        result = validate_tool_arguments(
            "create_item", {"count": 5, "name": "foo"}, schema
        )
        assert result.success is True

    def test_wrong_type_rejected(self) -> None:
        schema = {
            "type": "object",
            "required": ["count"],
            "properties": {
                "count": {"type": "integer"},
            },
        }
        result = validate_tool_arguments("create_item", {"count": "not_an_int"}, schema)
        assert result.success is False
        assert "Type mismatch" in result.reason

    def test_string_given_where_integer_expected(self) -> None:
        schema = {
            "type": "object",
            "required": ["limit"],
            "properties": {
                "limit": {"type": "integer"},
            },
        }
        result = validate_tool_arguments("search_items", {"limit": "10"}, schema)
        assert result.success is False

    def test_boolean_given_where_integer_expected(self) -> None:
        schema = {
            "type": "object",
            "required": ["flag"],
            "properties": {
                "flag": {"type": "integer"},
            },
        }
        result = validate_tool_arguments("toggle", {"flag": True}, schema)
        assert result.success is False

    def test_nested_object_validated(self) -> None:
        schema = {
            "type": "object",
            "required": ["config"],
            "properties": {
                "config": {
                    "type": "object",
                    "required": ["timeout"],
                    "properties": {
                        "timeout": {"type": "integer"},
                    },
                },
            },
        }
        result = validate_tool_arguments(
            "run_task", {"config": {"timeout": "fast"}}, schema
        )
        assert result.success is False
        assert "Type mismatch" in result.reason

    def test_array_type_validated(self) -> None:
        schema = {
            "type": "object",
            "required": ["items"],
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
            },
        }
        result = validate_tool_arguments("batch_process", {"items": [1, 2, 3]}, schema)
        assert result.success is False
        assert "Type mismatch" in result.reason

    def test_null_value_for_non_nullable_field(self) -> None:
        schema = {
            "type": "object",
            "required": ["value"],
            "properties": {
                "value": {"type": "string"},
            },
        }
        result = validate_tool_arguments("set_value", {"value": None}, schema)
        assert result.success is False
        assert "Type mismatch" in result.reason


class TestCustomValidatorHooks:
    """Tests for register_custom_validator / _run_custom_validator wiring."""

    _SCHEMA = {
        "type": "object",
        "required": ["count"],
        "properties": {"count": {"type": "integer"}},
    }

    @pytest.fixture(autouse=True)
    def _isolate_registry(self):
        """Snapshot and restore the module-level registry so tests don't leak hooks."""
        saved = dict(_CUSTOM_VALIDATORS)
        _CUSTOM_VALIDATORS.clear()
        yield
        _CUSTOM_VALIDATORS.clear()
        _CUSTOM_VALIDATORS.update(saved)

    def test_no_hook_registered_is_noop(self) -> None:
        result = validate_tool_arguments("unhooked_tool", {"count": 1}, self._SCHEMA)
        assert result.success is True

    def test_registered_hook_passes(self) -> None:
        @register_custom_validator("hooked_tool")
        def _validator(args: dict) -> ValidationResult:
            return ValidationResult(success=True)

        result = validate_tool_arguments("hooked_tool", {"count": 1}, self._SCHEMA)
        assert result.success is True

    def test_registered_hook_fails(self) -> None:
        @register_custom_validator("hooked_tool")
        def _validator(args: dict) -> ValidationResult:
            return ValidationResult(success=False, reason="business rule violated")

        result = validate_tool_arguments("hooked_tool", {"count": 1}, self._SCHEMA)
        assert result.success is False
        assert result.reason == "business rule violated"

    def test_hook_raising_exception_is_converted_not_propagated(self) -> None:
        @register_custom_validator("hooked_tool")
        def _validator(args: dict) -> ValidationResult:
            raise RuntimeError("boom")

        result = validate_tool_arguments("hooked_tool", {"count": 1}, self._SCHEMA)
        assert result.success is False
        assert "Custom validation error for hooked_tool" in result.reason
        assert "boom" in result.reason

    def test_hook_not_called_when_earlier_checks_fail(self) -> None:
        """Custom hooks must not run when required/extra/type checks already failed."""
        calls: list[dict] = []

        @register_custom_validator("hooked_tool")
        def _validator(args: dict) -> ValidationResult:
            calls.append(args)
            return ValidationResult(success=True)

        result = validate_tool_arguments("hooked_tool", {}, self._SCHEMA)
        assert result.success is False
        assert calls == []

    def test_hook_not_reached_when_schema_empty(self) -> None:
        """An empty schema is rejected before custom hooks run, so hooks cannot rescue it."""
        calls: list[dict] = []

        @register_custom_validator("hooked_tool")
        def _validator(args: dict) -> ValidationResult:
            calls.append(args)
            return ValidationResult(success=True)

        result = validate_tool_arguments("hooked_tool", {"count": 1}, {})
        assert result.success is False
        assert calls == []


class TestTypeValidationMalformedSchema:
    """Tests for the SchemaError path added to _check_type_validation()."""

    _MALFORMED_SCHEMA = {"type": "invalid-type-token"}

    def test_malformed_schema_returns_failure_without_raising(self) -> None:
        result = _check_type_validation("read_file", {}, self._MALFORMED_SCHEMA)
        assert result.success is False
        assert "Invalid input schema" in result.reason

    def test_valid_schema_passes(self) -> None:
        schema = {
            "type": "object",
            "properties": {"path": {"type": "string"}},
        }
        result = _check_type_validation("read_file", {"path": "/tmp/f"}, schema)
        assert result.success is True

    def test_type_mismatch_keeps_reason_format(self) -> None:
        schema = {
            "type": "object",
            "properties": {"count": {"type": "integer"}},
        }
        result = _check_type_validation("create_item", {"count": "x"}, schema)
        assert result.success is False
        assert "Type mismatch" in result.reason


class TestShellRunBoundsEnforcedAtAgentBoundary:
    """REQ-008, AC-5: the bounds the generated schema declares are enforced at this boundary.

    The schema is read from the runtime registry, which is seeded from the shipped `shell_run`
    declaration, so a bound that disappears from the schema fails the case instead of being replaced
    by a value written here. The in-range control keeps the rejection attributable to the bound rather
    than to the type check. No taxonomy marker is added, because this module is baseline-tracked as
    unclassified (`tools/test_taxonomy_baseline.txt:151`).
    """

    def _shell_schema(self) -> dict[str, Any]:
        """The published schema for `shell_run` as the Agent-side registry holds it."""
        return cast(
            "dict[str, Any]", make_producer_registry().get("shell_run").input_schema
        )

    def test_timeout_above_the_declared_maximum_is_rejected(self) -> None:
        """REQ-008, AC-5: the rejected value is one step past the bound the schema states."""
        schema = self._shell_schema()
        maximum = schema["properties"]["timeout_sec"]["maximum"]
        rejected = maximum + 1
        result = validate_tool_arguments(
            "shell_run", {"argv": ["git", "log"], "timeout_sec": rejected}, schema
        )
        assert result.success is False
        assert result.reason.startswith("Type mismatch for shell_run")
        assert str(rejected) in result.reason

    def test_timeout_below_the_declared_minimum_is_rejected(self) -> None:
        """REQ-008, AC-5: the lower end of the same range is enforced too."""
        schema = self._shell_schema()
        minimum = schema["properties"]["timeout_sec"]["minimum"]
        rejected = minimum - 1
        result = validate_tool_arguments(
            "shell_run", {"argv": ["git", "log"], "timeout_sec": rejected}, schema
        )
        assert result.success is False
        assert result.reason.startswith("Type mismatch for shell_run")
        assert str(rejected) in result.reason

    def test_max_output_kb_above_the_declared_maximum_is_rejected(self) -> None:
        """REQ-008, AC-5: the output bound is enforced from the schema, not from a copy here."""
        schema = self._shell_schema()
        maximum = schema["properties"]["max_output_kb"]["maximum"]
        rejected = maximum + 1
        result = validate_tool_arguments(
            "shell_run", {"argv": ["git", "log"], "max_output_kb": rejected}, schema
        )
        assert result.success is False
        assert result.reason.startswith("Type mismatch for shell_run")
        assert str(rejected) in result.reason

    def test_max_output_kb_below_the_declared_minimum_is_rejected(self) -> None:
        """REQ-008, AC-5: the lower end of the output range is enforced too."""
        schema = self._shell_schema()
        minimum = schema["properties"]["max_output_kb"]["minimum"]
        rejected = minimum - 1
        result = validate_tool_arguments(
            "shell_run", {"argv": ["git", "log"], "max_output_kb": rejected}, schema
        )
        assert result.success is False
        assert result.reason.startswith("Type mismatch for shell_run")
        assert str(rejected) in result.reason

    def test_values_at_the_declared_bounds_pass_as_the_control(self) -> None:
        """REQ-008, AC-5: the bounds themselves are inclusive, so the rejection is the bound's doing."""
        schema = self._shell_schema()
        for field in ("timeout_sec", "max_output_kb"):
            bounds = schema["properties"][field]
            for value in (bounds["minimum"], bounds["maximum"]):
                result = validate_tool_arguments(
                    "shell_run", {"argv": ["git", "log"], field: value}, schema
                )
                assert result.success is True, (field, value, result.reason)

    def test_missing_argv_is_rejected_by_the_declared_required_list(self) -> None:
        """REQ-008, AC-5: the required list the schema declares is what rejects the call."""
        schema = self._shell_schema()
        result = validate_tool_arguments("shell_run", {"timeout_sec": 10}, schema)
        assert result.success is False
        assert result.reason.startswith("Missing required fields for shell_run")
        assert "argv" in result.reason
