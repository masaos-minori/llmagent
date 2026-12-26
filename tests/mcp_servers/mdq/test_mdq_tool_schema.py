#!/usr/bin/env python3
"""Tests for MDQ `TOOL_LIST` `inputSchema` bounds/const/items constraints.

Asserts that the publicly advertised JSON Schema in
`scripts/mcp_servers/mdq/mdq_tools.py::TOOL_LIST` matches the runtime caps
enforced in `mdq_service.py`/`mdq_models.py`. The schema is generated from the
request models, so the values pinned here are the model's field constraints as the
generator emits them.

Config-drift guard: `config/mdq_mcp_server.toml` only declares 5 of the 7
numeric caps as TOML keys (`max_results_limit`, `max_chars_per_chunk`,
`max_total_result_chars`, `max_outline_items`, `max_grep_matches`). The other
two bounded fields covered here (`outline.max_depth`,
`grep_docs.max_chars_per_match`) have no TOML key — their runtime value comes
solely from the `MdqConfig` Pydantic field default (`mdq_models.py`) — so they
are asserted against their literal expected value directly, not cross-checked
against the TOML file.
"""

from __future__ import annotations

from typing import Any

import pytest
from mcp_servers.mdq.mdq_tools import TOOL_LIST
from shared.config_loader import ConfigLoader

pytestmark = pytest.mark.contract


def _tool_schema(name: str) -> dict[str, Any]:
    """Return the `inputSchema` dict for the named tool in `TOOL_LIST`."""
    for tool in TOOL_LIST:
        if tool["name"] == name:
            return tool["inputSchema"]
    raise AssertionError(f"tool {name!r} not found in TOOL_LIST")


def _constraint_branch(prop: dict[str, Any]) -> dict[str, Any]:
    """Return the node that carries a property's constraints.

    A constrained optional field renders as `anyOf` with the constrained branch first and a
    `{"type": "null"}` branch, so a bound is read from that branch rather than from the
    property node. A required or unconstrained property is the node itself.
    """
    if "anyOf" not in prop:
        return prop
    branches: list[dict[str, Any]] = prop["anyOf"]
    for branch in branches:
        if branch != {"type": "null"}:
            return branch
    raise AssertionError(f"property has no constraint branch: {prop}")


def test_search_docs_mode_const_bm25_only() -> None:
    props = _tool_schema("search_docs")["properties"]
    assert _constraint_branch(props["mode"])["const"] == "bm25"


def test_search_docs_integer_bounds() -> None:
    props = _tool_schema("search_docs")["properties"]
    assert (
        _constraint_branch(props["limit"])["minimum"],
        _constraint_branch(props["limit"])["maximum"],
    ) == (1, 100)
    assert (
        _constraint_branch(props["max_results_limit"])["minimum"],
        _constraint_branch(props["max_results_limit"])["maximum"],
    ) == (1, 100)
    assert (
        _constraint_branch(props["max_total_result_chars"])["minimum"],
        _constraint_branch(props["max_total_result_chars"])["maximum"],
    ) == (1, 100000)


def test_search_docs_tag_filter_items_type() -> None:
    props = _tool_schema("search_docs")["properties"]
    assert _constraint_branch(props["tag_filter"])["items"] == {"type": "string"}


def test_get_chunk_max_chars_per_chunk_bounds() -> None:
    props = _tool_schema("get_chunk")["properties"]
    assert (
        _constraint_branch(props["max_chars_per_chunk"])["minimum"],
        _constraint_branch(props["max_chars_per_chunk"])["maximum"],
    ) == (1, 10000)


def test_outline_bounds_and_max_depth_present() -> None:
    props = _tool_schema("outline")["properties"]
    assert (
        _constraint_branch(props["max_outline_items"])["minimum"],
        _constraint_branch(props["max_outline_items"])["maximum"],
    ) == (1, 500)
    assert "max_depth" in props
    assert (
        _constraint_branch(props["max_depth"])["minimum"],
        _constraint_branch(props["max_depth"])["maximum"],
    ) == (1, 6)


def test_index_paths_and_refresh_index_paths_items_and_min_items() -> None:
    for tool_name in ("index_paths", "refresh_index"):
        props = _tool_schema(tool_name)["properties"]
        assert _constraint_branch(props["paths"])["items"] == {"type": "string"}, (
            tool_name
        )
        assert _constraint_branch(props["paths"])["minItems"] == 1, tool_name


def test_write_tools_advertise_optional_dry_run_property() -> None:
    for tool_name in ("index_paths", "refresh_index"):
        schema = _tool_schema(tool_name)
        props = schema["properties"]
        assert props["dry_run"]["type"] == "boolean", tool_name
        assert "dry_run" not in schema["required"], tool_name


def test_grep_docs_bounds_and_items() -> None:
    props = _tool_schema("grep_docs")["properties"]
    assert (
        _constraint_branch(props["max_grep_matches"])["minimum"],
        _constraint_branch(props["max_grep_matches"])["maximum"],
    ) == (1, 200)
    assert (
        _constraint_branch(props["max_chars_per_match"])["minimum"],
        _constraint_branch(props["max_chars_per_match"])["maximum"],
    ) == (1, 500)
    assert _constraint_branch(props["context_before"])["minimum"] == 0
    assert "maximum" not in _constraint_branch(props["context_before"])
    assert _constraint_branch(props["context_after"])["minimum"] == 0
    assert "maximum" not in _constraint_branch(props["context_after"])
    assert _constraint_branch(props["paths"])["items"] == {"type": "string"}
    assert "minItems" not in _constraint_branch(props["paths"])


def test_schema_maxima_match_config_defaults() -> None:
    """Guard against drift between advertised schema maxima and TOML config values.

    Only the 5 TOML-backed keys are cross-checked here; the fallback default
    passed to `.get()` mirrors the same default `MdqConfig` field default used
    at runtime, so this test passes whether or not the TOML file declares the
    key explicitly.
    """
    cfg = ConfigLoader().load("mdq_mcp_server.toml")
    assert _constraint_branch(
        _tool_schema("search_docs")["properties"]["max_results_limit"]
    )["maximum"] == cfg.get("max_results_limit", 100)
    assert _constraint_branch(
        _tool_schema("search_docs")["properties"]["max_total_result_chars"]
    )["maximum"] == cfg.get("max_total_result_chars", 100000)
    assert _constraint_branch(
        _tool_schema("get_chunk")["properties"]["max_chars_per_chunk"]
    )["maximum"] == cfg.get("max_chars_per_chunk", 10000)
    assert _constraint_branch(
        _tool_schema("outline")["properties"]["max_outline_items"]
    )["maximum"] == cfg.get("max_outline_items", 500)
    assert _constraint_branch(
        _tool_schema("grep_docs")["properties"]["max_grep_matches"]
    )["maximum"] == cfg.get("max_grep_matches", 200)
