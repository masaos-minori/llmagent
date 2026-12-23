"""tests/mcp_servers/rag_pipeline/test_rag_pipeline_schema_characterization.py
Characterization of the four rag_pipeline tool schemas and their argument error texts.

Written and run green BEFORE the schemas moved from literal dictionaries to request models
built through `build_input_schema()`, so the migration can be shown to preserve behavior:

- `SNAPSHOT` holds the four schemas exactly as the literals published them.
- The published schema must equal its snapshot after `apply_approved_differences`, the one
  place that names the schema differences the owner approved (Plan UNK-03) and that remain:
  `debug.default: false` and `lang.default: null`. The third approved difference, an omitted
  empty `required` list, does not occur: the models keep `required: []` because consumers
  read it. Any other difference fails until it is approved by editing that function.
- `ERROR_CASES` pins every existing argument error text as a literal wire string.

Requirements (Plan mcpconv005): REQ-002 (every existing error text is unchanged) and REQ-003 (the
published schemas equal the snapshots except the approved differences).

Source plan: plans/done/20261222-221956_mcpconv005_rag-pipeline-schema-models.md.
"""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from mcp_servers.rag_pipeline.rag_pipeline_service import RagPipelineMCPService
from mcp_servers.rag_pipeline.rag_pipeline_tools import TOOL_LIST
from rag.enums import PipelineOutcome
from rag.stage import AugmentRunResult

pytestmark = pytest.mark.contract

_HISTORY: dict[str, Any] = {
    "type": "array",
    "description": "Recent user utterances used only for MQE.",
    "items": {"type": "string", "maxLength": 1000},
    "maxItems": 10,
}
_QUERY: dict[str, Any] = {
    "type": "string",
    "minLength": 1,
    "description": "Original user query.",
}

SNAPSHOT: dict[str, dict[str, Any]] = {
    "rag_run_pipeline": {
        "type": "object",
        "properties": {
            "query": _QUERY,
            "history_context": _HISTORY,
            "debug": {
                "type": "boolean",
                "description": "Return intermediate outputs when true.",
            },
        },
        "required": ["query"],
    },
    "rag_debug_pipeline": {
        "type": "object",
        "properties": {"query": _QUERY, "history_context": _HISTORY},
        "required": ["query"],
    },
    "rag_list_documents": {
        "type": "object",
        "properties": {
            "lang": {
                "type": "string",
                "enum": ["ja", "en"],
                "description": "Filter by language ('ja' or 'en').",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 200,
                "default": 20,
                "description": "Max results (1 to 200, default 20).",
            },
        },
        "required": [],
    },
    "rag_delete_document": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "minLength": 1,
                "description": "Exact document URL to delete.",
            }
        },
        "required": ["url"],
    },
}


def apply_approved_differences(schema: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of `schema` with the owner-approved differences undone.

    Approved (Plan UNK-03) and remaining: `debug.default` of `false` and `lang.default` of
    `null`.
    """
    result = copy.deepcopy(schema)
    properties = result.get("properties", {})
    if properties.get("debug", {}).get("default") is False:
        del properties["debug"]["default"]
    if (
        "default" in properties.get("lang", {})
        and properties["lang"]["default"] is None
    ):
        del properties["lang"]["default"]
    return result


def published_schema(tool_name: str) -> dict[str, Any]:
    """Return the `inputSchema` that `TOOL_LIST` publishes for one tool."""
    entry = next(tool for tool in TOOL_LIST if tool["name"] == tool_name)
    schema: dict[str, Any] = entry["inputSchema"]
    return schema


@pytest.mark.parametrize("tool_name", sorted(SNAPSHOT))
def test_published_schema_equals_the_snapshot(tool_name: str) -> None:
    published = apply_approved_differences(published_schema(tool_name))
    assert published == SNAPSHOT[tool_name]


def test_the_four_tools_are_published() -> None:
    names = {tool["name"] for tool in TOOL_LIST}
    assert set(SNAPSHOT) <= names


_QUERY_REQUIRED = "Error: query is required."
_LIMIT_TEXT = "Error: limit must be an integer between 1 and 200."

ERROR_CASES = [
    pytest.param(tool, args, _QUERY_REQUIRED, id=f"{tool}-query-{value!r}")
    for tool in ("fmt_run_pipeline", "fmt_debug_pipeline")
    for value in ("", "   ", "\n\t", None, 3)
    for args in ({"query": value},)
] + [
    pytest.param(
        "fmt_list_documents",
        {"lang": "fr"},
        "Error: lang must be 'ja' or 'en'.",
        id="lang-fr",
    ),
    *[
        pytest.param("fmt_list_documents", {"limit": v}, _LIMIT_TEXT, id=f"limit-{v!r}")
        for v in (0, 201, -1, "5", 2.5, True, None)
    ],
    *[
        pytest.param(
            "fmt_delete_document",
            {"url": v},
            "Error: url is required.",
            id=f"url-{v!r}",
        )
        for v in ("", "   ")
    ],
    pytest.param(
        "fmt_delete_document", {"url": 3}, "Error: url must be a string.", id="url-int"
    ),
    pytest.param(
        "fmt_delete_document",
        {"url": None},
        "Error: url must be a string.",
        id="url-none",
    ),
    pytest.param(
        "fmt_delete_document", {}, "Error: url must be a string.", id="url-absent"
    ),
]


def _service(pipeline: Any = None) -> RagPipelineMCPService:
    svc = RagPipelineMCPService.__new__(RagPipelineMCPService)
    svc._http = MagicMock()
    svc._pipeline = pipeline if pipeline is not None else MagicMock()
    svc._doc_mgr = MagicMock()
    return svc


@pytest.mark.parametrize(("formatter", "args", "expected"), ERROR_CASES)
async def test_error_texts_are_unchanged(
    formatter: str, args: dict[str, Any], expected: str
) -> None:
    svc = _service()
    assert await getattr(svc, formatter)(args) == expected


async def test_delete_uses_the_stripped_url() -> None:
    svc = _service()
    delete = MagicMock(return_value=True)
    svc._doc_mgr = MagicMock(delete_document=delete)
    assert (
        await svc.fmt_delete_document({"url": "  file:///a.md  "})
        == "Deleted: file:///a.md"
    )
    delete.assert_called_once_with("file:///a.md")


async def test_query_is_passed_to_the_pipeline_unchanged() -> None:
    pipeline = MagicMock()
    pipeline.augment_run = AsyncMock(
        return_value=AugmentRunResult(text="ctx", outcome=PipelineOutcome.SUCCESS)
    )
    svc = _service(pipeline)
    assert await svc.fmt_run_pipeline({"query": "  hello  "}) == "ctx"
    assert pipeline.augment_run.await_args.args[0] == "  hello  "
