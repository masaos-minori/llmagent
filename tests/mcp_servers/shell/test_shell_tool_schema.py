"""
tests/mcp_servers/shell/test_shell_tool_schema.py
Contract tests for the published `shell_run` schema: it is the schema generated from its request
model, not a hand-written one (REQ-006, REQ-008, REQ-014, AC-4).

Each case reads the expected value from the model itself, so a description or a bound added outside
the model fails the case, which is the plan's contract-drift guard. The wire-boundary half of the
same contract is plan row 10.

Source issue: issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md.
"""

from __future__ import annotations

import inspect
from typing import Any

import pytest
from mcp_servers.request_contract import build_input_schema
from mcp_servers.shell import shell_server
from mcp_servers.shell.shell_models import ShellRunRequest
from shared.resource_scope import validate_tool_schema_v2

pytestmark = pytest.mark.contract

# The entry fields the plan keeps outside the input schema (REQ-007); a key here must not appear
# inside the schema.
_METADATA_KEYS: set[str] = {
    "preview_capability",
    "is_write",
    "agent_safety_tier",
    "side_effect_class",
    "retry_policy",
    "idempotency_required",
    "policy_version",
}

# The entry and its schema, read as a client reads them at the discovery boundary. `TOOL_LIST` is a
# list of `McpTool` TypedDicts while the shared entry validator takes a plain mapping, so the entry is
# read through the module attribute to keep it typed as `dict[str, Any]`, as
# `tests/mcp_servers/test_tool_schema.py:20-26` does for the other modules.
_ENTRY: dict[str, Any] = getattr(shell_server, "TOOL_LIST")[0]
_SCHEMA: dict[str, Any] = _ENTRY["inputSchema"]
_PROPERTIES: dict[str, Any] = _SCHEMA["properties"]


def _model_field(name: str) -> str:
    """The description the model declares on one field."""
    return ShellRunRequest.model_fields[name].description or ""


def _all_schema_keys(node: Any) -> set[str]:
    """Every key inside the schema, so a metadata key merged into it is found."""
    if isinstance(node, dict):
        keys = set(node.keys())
        for value in node.values():
            keys |= _all_schema_keys(value)
        return keys
    if isinstance(node, list):
        return {key for item in node for key in _all_schema_keys(item)}
    return set()


class TestPublishedSchemaSource:
    """The published schema is the generated model schema (REQ-006, AC-4)."""

    def test_published_schema_equals_generated_schema(self) -> None:
        """REQ-006, AC-4: the entry's schema is `build_input_schema(ShellRunRequest)`."""
        assert _SCHEMA == build_input_schema(ShellRunRequest)

    def test_numeric_bounds_are_present_in_the_published_schema(self) -> None:
        """REQ-008, AC-4: the bounds the model declares are visible in the published schema.

        The hand-written dictionary this Plan removes carried no bound, so the assertion is on the
        values the model declares, not on a recomputed schema.
        """
        assert _PROPERTIES["timeout_sec"]["minimum"] == 1
        assert _PROPERTIES["timeout_sec"]["maximum"] == 3600
        assert _PROPERTIES["max_output_kb"]["minimum"] == 1
        assert _PROPERTIES["max_output_kb"]["maximum"] == 65536

    def test_required_list_is_the_models(self) -> None:
        """REQ-008, AC-4: `argv` is the only required field, because `command` no longer exists."""
        assert _SCHEMA["required"] == ["argv"]

    def test_field_descriptions_are_the_models(self) -> None:
        """REQ-007, AC-4: each field description is the model's `Field(description=...)` text."""
        for name in ("timeout_sec", "cwd", "env", "max_output_kb"):
            assert _PROPERTIES[name]["description"] == _model_field(name)
        # The entry's own description stays the tool-level field, so the schema root description is the
        # model docstring, which is the plan's recorded decision (UNK-04).
        assert _SCHEMA["description"] == inspect.cleandoc(ShellRunRequest.__doc__ or "")
        assert _ENTRY["description"] != _SCHEMA["description"]

    def test_optional_fields_keep_the_generated_shape(self) -> None:
        """REQ-006: an optional field is the generated `anyOf` form, not a plain type."""
        assert _PROPERTIES["cwd"]["anyOf"] == [{"type": "string"}, {"type": "null"}]
        # The model is not the strict base, so the root carries no additionalProperties claim (UNK-04);
        # the `env` field keeps its own generated one.
        assert "additionalProperties" not in _SCHEMA
        assert _PROPERTIES["env"]["additionalProperties"] == {"type": "string"}

    def test_no_tool_metadata_key_inside_the_schema(self) -> None:
        """REQ-007, AC-4: tool metadata stays outside the input schema."""
        assert not (_METADATA_KEYS & _all_schema_keys(_SCHEMA))
        for key in _METADATA_KEYS:
            assert key in _ENTRY

    def test_entry_passes_the_shared_entry_validator(self) -> None:
        """AC-4: the entry is a valid schema-2.1 entry with the generated schema present."""
        assert validate_tool_schema_v2(_ENTRY) == []
