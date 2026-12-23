#!/usr/bin/env python3
"""scripts/shared/types.py

Cross-layer type definitions shared by shared, rag, and agent packages.
"""

from __future__ import annotations

import dataclasses
from typing import Literal, Protocol, TypedDict, runtime_checkable


class _LLMMessageRequired(TypedDict):
    """Required fields for every LLM chat message."""

    role: Literal["user", "assistant", "tool", "system"]


class LLMMessage(_LLMMessageRequired, total=False):
    """OpenAI-compatible chat message; role always required; other fields depend on message type."""

    content: str | None  # text content; None for tool_calls-only assistant messages
    tool_calls: list[ToolCallDict]  # tool call requests on assistant messages
    tool_call_id: str  # tool result messages: ID from the triggering tool_call
    name: str  # tool result messages: name of the called tool
    importance: float  # message importance score for compression
    pinned: bool  # whether message should be preserved during compression
    _ephemeral: (
        bool  # excluded from persistence/compression; dropped before the next turn
    )
    _memory_injected: bool  # marks a message as memory-layer injected context
    source: str  # trusted source identifier for ephemeral key injection validation


class ToolCallFunction(TypedDict):
    """Function descriptor inside a tool call."""

    name: str
    arguments: str  # JSON-encoded string


class ToolCallDict(TypedDict):
    """One tool call entry in an assistant message's tool_calls list."""

    id: str
    type: Literal["function"]
    function: ToolCallFunction


class ToolCallFunctionDelta(TypedDict, total=False):
    """Streaming delta for the function part of a tool call."""

    name: str
    arguments: str


class ToolCallDelta(TypedDict, total=False):
    """Streaming delta for a single tool call (may omit any field)."""

    index: int
    id: str
    function: ToolCallFunctionDelta


class AccumulatedToolCall(TypedDict):
    """Complete accumulated tool call from streaming deltas."""

    id: str
    type: Literal["function"]
    function: ToolCallFunction


@dataclasses.dataclass(frozen=True)
class LLMUsage:
    """Token usage reported by one LLM API call."""

    prompt_tokens: int
    completion_tokens: int


@dataclasses.dataclass(frozen=True)
class LLMResponse:
    """Structured result from LLMClient.call() or .stream()."""

    message: LLMMessage
    finish_reason: str | None
    usage: LLMUsage | None = None


@runtime_checkable
class RagConfig(Protocol):
    """Canonical runtime config contract for RagPipeline.

    Any object satisfying these fields (AgentConfig, SimpleNamespace adapter, etc.)
    can be passed to RagPipeline without importing agent-layer classes into the RAG layer.

    This is NOT a file-format DTO.  Related config types live in:
      - mcp_servers.rag_pipeline.rag_pipeline_models.RagPipelineConfig (MCP TOML)
      - rag.models_data.RagConfigImpl (concrete implementation of this contract)

    The RAG MCP server passes its frozen RagPipelineConfig directly (no adapter).
    """

    use_mqe: bool
    top_k_search: int
    use_rerank: bool
    rag_top_k: int
    max_chunks_per_doc: int
    top_k_rerank: int
    rag_min_score: float
    use_rrf: bool
    rrf_k: int
    use_search: bool
    use_refiner: bool
    refiner_max_tokens: int
    refiner_max_chars_per_chunk: int
    refiner_timeout: float
    llm_url: str
    embed_url: str
    rag_db_path: str
    sqlite_vec_so: str
    sqlite_timeout: int
    sqlite_busy_timeout_ms: int
    mqe_prompt_template: str
    mqe_n_queries: int
    rerank_prompt_template: str


# ── RAG hit types ─────────────────────────────────────────────────────────────
# Defined here so shared/ can reference them without importing from rag/.


@dataclasses.dataclass
class RawHit:
    """Search result from vector_search or fts_search; a `None` signal means that search did not produce it."""

    chunk_id: int
    content: str
    url: str = ""
    title: str = ""
    distance: float | None = None
    bm25_score: float | None = None


@dataclasses.dataclass
class MergedHit:
    """RawHit after RRF merge; carries aggregated rrf_score. `None` for distance/bm25_score means no list produced that signal."""

    chunk_id: int
    content: str
    url: str = ""
    title: str = ""
    distance: float | None = None
    bm25_score: float | None = None
    rrf_score: float = 0.0


@dataclasses.dataclass
class RankedHit:
    """MergedHit after cross-encoder rerank; carries rerank_score. `None` for distance/bm25_score means no list produced that signal."""

    chunk_id: int
    content: str
    url: str = ""
    title: str = ""
    distance: float | None = None
    bm25_score: float | None = None
    rrf_score: float = 0.0
    rerank_score: float | None = None


RagHit = RawHit | MergedHit | RankedHit
