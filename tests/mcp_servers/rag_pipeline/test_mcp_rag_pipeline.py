"""tests/test_mcp_rag_pipeline.py
Regression guards for rag-pipeline-mcp server after /v1/search removal.
"""

from __future__ import annotations

# ── Model removal guard ───────────────────────────────────────────────────────


def test_rag_search_models_removed() -> None:
    """RagSearchRequest and RagSearchResponse must not exist in models module."""
    import importlib.util

    spec = importlib.util.find_spec("mcp_servers.rag_pipeline.rag_pipeline_models")
    assert spec is not None, "rag_pipeline_models should exist"

    # RagSearchRequest and RagSearchResponse must not exist
    mod = importlib.import_module("mcp_servers.rag_pipeline.rag_pipeline_models")
    assert not hasattr(mod, "RagSearchRequest"), (
        "RagSearchRequest was re-introduced in mcp_servers.rag_pipeline.rag_pipeline_models"
    )
    assert not hasattr(mod, "RagSearchResponse"), (
        "RagSearchResponse was re-introduced in mcp_servers.rag_pipeline.rag_pipeline_models"
    )


def test_hit_dict_removed() -> None:
    """HitDict must not exist in the models module (Plan ragrem010, AC-002)."""
    import importlib

    mod = importlib.import_module("mcp_servers.rag_pipeline.rag_pipeline_models")
    assert not hasattr(mod, "HitDict"), (
        "HitDict was re-introduced in mcp_servers.rag_pipeline.rag_pipeline_models"
    )


def test_document_item_title_is_nullable() -> None:
    """DocumentItem.title must accept None, matching the nullable documents.title column."""
    from types import NoneType
    from typing import get_args, get_type_hints

    from mcp_servers.rag_pipeline.rag_pipeline_models import DocumentItem

    title_type = get_type_hints(DocumentItem)["title"]
    assert NoneType in get_args(title_type), (
        "DocumentItem.title must stay str | None so a DB null title can be carried"
    )


# ── Route removal guard ───────────────────────────────────────────────────────


def test_v1_search_route_permanently_removed() -> None:
    """POST /v1/search must not be registered as a FastAPI route."""
    from mcp_servers.rag_pipeline.rag_pipeline_server import app

    paths = [getattr(r, "path", None) for r in app.routes]
    assert "/v1/search" not in paths, "POST /v1/search must remain removed"


# ── Canonical route present ───────────────────────────────────────────────────


def test_v1_call_tool_route_present() -> None:
    """POST /v1/call_tool must be registered."""
    from mcp_servers.rag_pipeline.rag_pipeline_server import app

    paths = [getattr(r, "path", None) for r in app.routes]
    assert "/v1/call_tool" in paths, "POST /v1/call_tool must be present"
