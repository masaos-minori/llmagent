"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_tools.py

Schema pins for the rag_list_documents tool definition in
scripts/mcp_servers/rag_pipeline/rag_pipeline_tools.py (Plan ragrem010, REQ-005):
the published ``limit`` bounds must keep matching the runtime bounds the service
enforces, so removing either bound fails here.
"""

from __future__ import annotations

from typing import Any

import pytest
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    RagDebugRequest,
    RagDeleteDocumentRequest,
    RagListDocumentsRequest,
    RagRunRequest,
)
from mcp_servers.rag_pipeline.rag_pipeline_service import _LIMIT_MAX, _LIMIT_MIN
from mcp_servers.rag_pipeline.rag_pipeline_tools import TOOL_LIST
from mcp_servers.request_contract import build_input_schema
from pydantic import BaseModel


def _limit_schema() -> dict:
    """Return the inputSchema.properties.limit mapping of rag_list_documents."""
    entry = next((t for t in TOOL_LIST if t["name"] == "rag_list_documents"), None)
    assert entry is not None, "rag_list_documents must stay published in TOOL_LIST"
    limit: dict[Any, Any] = entry["inputSchema"]["properties"].get("limit")
    assert limit is not None, "rag_list_documents must keep a limit property"
    return limit


def test_limit_minimum_matches_the_service_bound() -> None:
    assert _limit_schema()["minimum"] == _LIMIT_MIN


def test_limit_maximum_matches_the_service_bound() -> None:
    assert _limit_schema()["maximum"] == _LIMIT_MAX


def test_limit_default_is_20() -> None:
    assert _limit_schema()["default"] == 20


def test_limit_type_is_integer() -> None:
    assert _limit_schema()["type"] == "integer"


def test_limit_description_states_both_bounds() -> None:
    description = _limit_schema()["description"]
    assert f"{_LIMIT_MIN} to {_LIMIT_MAX}" in description


def test_tool_list_is_a_list() -> None:
    """Sanity guard so a broken TOOL_LIST shape fails with a clear message."""
    assert isinstance(TOOL_LIST, list)
    assert len(TOOL_LIST) > 0


@pytest.mark.parametrize("bound_key", ["minimum", "maximum"])
def test_limit_bounds_are_declared(bound_key: str) -> None:
    assert bound_key in _limit_schema(), (
        f"rag_list_documents limit must keep its {bound_key} bound"
    )


@pytest.mark.parametrize(
    ("tool_name", "model"),
    [
        ("rag_run_pipeline", RagRunRequest),
        ("rag_debug_pipeline", RagDebugRequest),
        ("rag_list_documents", RagListDocumentsRequest),
        ("rag_delete_document", RagDeleteDocumentRequest),
    ],
)
def test_published_schema_is_generated_from_its_request_model(
    tool_name: str, model: type[BaseModel]
) -> None:
    """A schema that drifts from its model (for example a restored literal) fails here."""
    entry = next(t for t in TOOL_LIST if t["name"] == tool_name)
    assert entry["inputSchema"] == build_input_schema(model)
