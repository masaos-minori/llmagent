"""tests/mcp_servers/mdq/test_mdq_validation_parity.py

Parity tests for the two validation paths an MDQ tool call passes through: the Agent-side
schema check `validate_tool_arguments()` and the pydantic request model the handler validates.

Decision equality is asserted for every case, so a divergence on either side fails even when
one side happens to be right (`REQ-001`, `AC-1`). The two `AC-1` named outcomes are asserted as
explicit rejections, so a drift where both paths accept the same bad argument cannot pass.

No service, database, or server fixture is used: the module compares two pure validation calls,
so it stays deterministic and outside the integration markers.
"""

from __future__ import annotations

from typing import Any

import pytest
from agent.tool_arg_validator import validate_tool_arguments
from mcp_servers.mdq.mdq_models import (
    GetChunkRequest,
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.request_contract import build_input_schema
from pydantic import BaseModel, ValidationError

pytestmark = pytest.mark.contract

# (case class, tool name, request model, arguments)
Case = tuple[str, str, type[BaseModel], dict[str, Any]]

_CASES: tuple[Case, ...] = (
    # Unknown fields: the published schema forbids them and the model forbids them.
    (
        "unknown field",
        "get_chunk",
        GetChunkRequest,
        {"chunk_id": "chunk_abc123", "use_summary": True},
    ),
    (
        "unknown field",
        "search_docs",
        SearchDocsRequest,
        {"query": "hello", "case_sensitive": True},
    ),
    ("unknown field", "stats", StatsRequest, {"verbose": True}),
    # Empty values: no `minLength` is published, so an empty string is accepted by both paths;
    # the two write tools' `paths` publish `minItems: 1`, which matches `min_length=1`.
    ("empty value", "search_docs", SearchDocsRequest, {"query": ""}),
    ("empty value", "grep_docs", GrepDocsRequest, {"pattern": ""}),
    ("empty value", "outline", OutlineRequest, {"path": ""}),
    ("empty value", "index_paths", IndexPathsRequest, {"paths": []}),
    ("empty value", "refresh_index", RefreshIndexRequest, {"paths": []}),
    # Wrong types: the model's `strict=True` (row 01) is what closes the coercion gap.
    ("wrong type", "search_docs", SearchDocsRequest, {"query": "hello", "limit": "5"}),
    ("wrong type", "get_chunk", GetChunkRequest, {"chunk_id": 1}),
    ("wrong type", "index_paths", IndexPathsRequest, {"paths": "a.md"}),
    ("wrong type", "grep_docs", GrepDocsRequest, {"pattern": 5}),
    (
        "wrong type",
        "refresh_index",
        RefreshIndexRequest,
        {"paths": ["a.md"], "dry_run": "true"},
    ),
    ("wrong type", "outline", OutlineRequest, {"path": 1}),
    (
        "wrong type",
        "search_docs",
        SearchDocsRequest,
        {"query": "hello", "tag_filter": "tag"},
    ),
    # Boundary values: the maxima the published blocks carry.
    ("boundary", "search_docs", SearchDocsRequest, {"query": "hello", "limit": 1}),
    ("boundary", "search_docs", SearchDocsRequest, {"query": "hello", "limit": 100}),
    ("boundary", "search_docs", SearchDocsRequest, {"query": "hello", "limit": 0}),
    ("boundary", "search_docs", SearchDocsRequest, {"query": "hello", "limit": 101}),
    (
        "boundary",
        "search_docs",
        SearchDocsRequest,
        {"query": "hello", "max_total_result_chars": 100000},
    ),
    (
        "boundary",
        "search_docs",
        SearchDocsRequest,
        {"query": "hello", "max_total_result_chars": 100001},
    ),
    (
        "boundary",
        "get_chunk",
        GetChunkRequest,
        {"chunk_id": "chunk_abc123", "max_chars_per_chunk": 10000},
    ),
    (
        "boundary",
        "get_chunk",
        GetChunkRequest,
        {"chunk_id": "chunk_abc123", "max_chars_per_chunk": 10001},
    ),
    (
        "boundary",
        "outline",
        OutlineRequest,
        {"path": "/tmp/doc.md", "max_outline_items": 500},
    ),
    (
        "boundary",
        "outline",
        OutlineRequest,
        {"path": "/tmp/doc.md", "max_outline_items": 501},
    ),
    ("boundary", "outline", OutlineRequest, {"path": "/tmp/doc.md", "max_depth": 6}),
    ("boundary", "outline", OutlineRequest, {"path": "/tmp/doc.md", "max_depth": 7}),
    (
        "boundary",
        "grep_docs",
        GrepDocsRequest,
        {"pattern": "foo", "max_grep_matches": 200},
    ),
    (
        "boundary",
        "grep_docs",
        GrepDocsRequest,
        {"pattern": "foo", "max_grep_matches": 201},
    ),
    # `context_before` has no published maximum, so 0 is the only bound it has.
    ("boundary", "grep_docs", GrepDocsRequest, {"pattern": "foo", "context_before": 0}),
    (
        "boundary",
        "grep_docs",
        GrepDocsRequest,
        {"pattern": "foo", "context_before": -1},
    ),
)


def _model_decision(model: type[BaseModel], args: dict[str, Any]) -> bool:
    """Normalize the pydantic path to the schema path's decision value.

    Both paths are compared as accept/reject, not as exception types, so the equality
    assertion measures the contract rather than how each path reports a failure.
    """
    try:
        model.model_validate(args)
    except ValidationError:
        return False
    return True


@pytest.mark.parametrize("case_class, tool_name, model, args", _CASES)
def test_both_paths_return_the_same_decision(
    case_class: str, tool_name: str, model: type[BaseModel], args: dict[str, Any]
) -> None:
    """The advertised schema and the enforced model decide the same arguments identically (AC-1)."""
    schema_decision = validate_tool_arguments(
        tool_name, args, build_input_schema(model)
    ).success
    assert schema_decision == _model_decision(model, args), (
        case_class,
        tool_name,
        args,
    )


def test_use_summary_field_is_rejected_by_both_paths() -> None:
    """`AC-1` named outcome: the removed `use_summary` argument is rejected on both paths."""
    args = {"chunk_id": "chunk_abc123", "use_summary": True}
    schema_decision = validate_tool_arguments(
        "get_chunk", args, build_input_schema(GetChunkRequest)
    ).success
    assert schema_decision is False
    assert _model_decision(GetChunkRequest, args) is False


def test_undeclared_key_is_rejected_by_both_paths() -> None:
    """`AC-1` named outcome: an argument the schema never declares is rejected on both paths."""
    args = {"query": "hello", "case_sensitive": True}
    schema_decision = validate_tool_arguments(
        "search_docs", args, build_input_schema(SearchDocsRequest)
    ).success
    assert schema_decision is False
    assert _model_decision(SearchDocsRequest, args) is False
