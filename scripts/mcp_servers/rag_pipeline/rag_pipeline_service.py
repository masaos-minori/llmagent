#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py

RagPipelineMCPService: wraps RagPipeline for use in rag-pipeline-mcp server.

Dependency direction: mcp_servers.rag_pipeline.models → mcp_servers.rag_pipeline.service → mcp_servers.rag_pipeline.server
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Protocol, cast

import httpx
import orjson
from rag.enums import PipelineOutcome
from rag.exceptions import RagLayerError
from shared.types import RagConfig, RagHit

from mcp_servers.rag_pipeline.document_manager import DocumentManager
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    PipelineCapture,
    RagDebugResponse,
    RagPipelineConfig,
    RagPipelineServiceError,
    RagRunRequest,
    RagRunResponse,
)
from mcp_servers.server import ToolArgs

logger = logging.getLogger(__name__)


class RagPipelineLike(Protocol):
    """Structural protocol for the pipeline object; avoids circular imports."""

    async def augment(
        self,
        query: str,
        debug_fn: Callable[..., None] | None = ...,
        history_context: str = ...,
    ) -> str:
        """Augment the query with relevant context from the document store."""
        ...

    last_fetch_result: Any  # TwoStageFetchResult
    last_timings: dict[str, float]
    last_outcome: PipelineOutcome


def _hit_to_dict(hit: RagHit | dict[str, Any]) -> dict[str, Any]:
    """Safely convert a hit to a dict; supports dataclass and dict inputs."""
    if isinstance(hit, dict):
        return hit
    if dataclasses.is_dataclass(hit) and not isinstance(hit, type):
        return dataclasses.asdict(hit)
    raise TypeError(f"Unsupported hit type: {type(hit)}")


def _hits_to_dicts(
    hits: Sequence[RagHit | dict[str, Any]],
) -> list[dict[str, Any]]:
    """Convert a list of hits (dataclass or dict) to a list of dicts."""
    return [_hit_to_dict(h) for h in hits]


_LANGS = ("ja", "en")
_LIMIT_MIN, _LIMIT_MAX = 1, 200

# Documented tool-level text for the empty outcome.
_EMPTY_RESULT_TEXT = "(No relevant documents found in the knowledge base.)"


def _blank_text_error(args: ToolArgs, key: str) -> str | None:
    """Return an error string when `args[key]` is not a non-blank string, else None."""
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        return f"Error: {key} is required."
    return None


class RagPipelineMCPService:
    """HTTP-accessible wrapper around RagPipeline.

    Lifecycle: call start() in FastAPI lifespan before serving requests.
    """

    def __init__(self) -> None:
        """Initialize with no active HTTP client or pipeline."""
        self._http: httpx.AsyncClient | None = None
        self._pipeline: RagPipelineLike | None = None
        self._doc_mgr: DocumentManager = DocumentManager()

    async def start(self, cfg: RagPipelineConfig | None = None) -> None:
        """Initialize shared resources; must be called once before first request.

        `cfg` is the configuration the security posture was built from; when omitted the
        configuration is loaded here. A failure after the HTTP client exists closes it.
        """
        from rag.pipeline import (
            RagPipeline,  # lazy: avoids circular import (_pipeline typed as Any)
        )

        if cfg is None:
            cfg = RagPipelineConfig.load()

        http_timeout = 120.0  # process-level HTTP client timeout
        self._http = httpx.AsyncClient(timeout=http_timeout)
        try:
            # The frozen DTO is the single configuration object: it carries every field the
            # pipeline resolves, so no module dict is layered under it.
            # `RagConfig` declares settable attributes although the pipeline only reads
            # them; the frozen DTO has the same fields read-only, so the cast is exact.
            self._pipeline = RagPipeline(self._http, cast(RagConfig, cfg))
            self._doc_mgr = DocumentManager(rag_db_path=cfg.rag_db_path)
        except BaseException:
            await self._http.aclose()
            self._http = None
            self._pipeline = None
            raise
        logger.info("RagPipelineMCPService started")

    async def stop(self) -> None:
        """Shutdown shared resources; safe to call repeatedly or after a failed start."""
        http = getattr(self, "_http", None)
        self._http = None
        self._pipeline = None
        if http is not None:
            await http.aclose()
        logger.info("RagPipelineMCPService stopped")

    def _pipeline_or_raise(self) -> RagPipelineLike:
        """Return the pipeline instance or raise if not yet started."""
        if self._pipeline is None:
            raise RuntimeError("RagPipelineMCPService not started — call start() first")
        return self._pipeline

    @staticmethod
    def _make_capture_fn() -> tuple[
        Callable[[list[str], list[list[RagHit]], list[RagHit], list[RagHit]], None],
        PipelineCapture,
    ]:
        """Return a (debug_fn, captured) pair; debug_fn populates captured when called."""
        captured: dict[str, list] = {
            "queries": [],
            "merged": [],
            "reranked": [],
        }

        def _fn(
            queries: list[str],
            _all_results: list[list[RagHit]],
            merged: list[RagHit],
            reranked: list[RagHit],
        ) -> None:
            """Capture intermediate pipeline stage outputs into the captured dict."""
            captured["queries"] = [q for q in queries]
            captured["merged"] = [_hit_to_dict(h) for h in merged]
            captured["reranked"] = [_hit_to_dict(h) for h in reranked]

        return _fn, cast(PipelineCapture, captured)

    def _build_selected_hits(
        self, last_fetch_result: Any | None
    ) -> list[dict[str, Any]]:
        """Build selected_hits list from pipeline fetch result."""
        if last_fetch_result is None:
            return []
        return _hits_to_dicts(last_fetch_result.hits)

    async def run_pipeline(self, req: RagRunRequest) -> RagRunResponse:
        """Execute MQE→Search→RRF→Rerank→Dedup→Augment and return formatted result."""
        pipeline = self._pipeline_or_raise()
        history_str = "\n".join(req.history_context)
        capture_fn, _ = self._make_capture_fn()
        augmented_text = await self._augment_or_convert(
            pipeline,
            req.query,
            capture_fn if req.debug else None,
            history_str,
        )
        selected_hits = self._build_selected_hits(pipeline.last_fetch_result)
        return RagRunResponse(
            query=req.query,
            augmented_text=augmented_text,
            selected_hits=selected_hits,
        )

    @staticmethod
    async def _augment_or_convert(
        pipeline: RagPipelineLike,
        query: str,
        debug_fn: Callable[..., None] | None,
        history_context: str,
    ) -> str:
        """Run the pipeline and convert a rag-layer failure into the service error."""
        try:
            return await pipeline.augment(
                query, debug_fn=debug_fn, history_context=history_context
            )
        except RagLayerError as e:
            raise RagPipelineServiceError(f"RAG pipeline failed: {e}") from e

    async def run_debug_pipeline(self, req: RagRunRequest) -> RagDebugResponse:
        """Execute pipeline capturing all intermediate stage outputs."""
        pipeline = self._pipeline_or_raise()
        history_str = "\n".join(req.history_context)
        capture_fn, captured = self._make_capture_fn()
        augmented_text = await self._augment_or_convert(
            pipeline, req.query, capture_fn, history_str
        )
        selected_hits = self._build_selected_hits(pipeline.last_fetch_result)

        return RagDebugResponse(
            query=req.query,
            augmented_text=augmented_text,
            selected_hits=selected_hits,
            queries=captured.get("queries", []),
            merged_hits=_hits_to_dicts(captured.get("merged", [])),
            reranked_hits=_hits_to_dicts(captured.get("reranked", [])),
            elapsed=dict(pipeline.last_timings),
        )

    # ── MCP tool dispatch formatters ──────────────────────────────────────────

    async def fmt_run_pipeline(self, args: ToolArgs) -> str:
        """Format rag_run_pipeline result as plain text for LLM tool result."""
        if (error := _blank_text_error(args, "query")) is not None:
            return error
        req = RagRunRequest(
            query=args["query"],
            history_context=args.get("history_context", []),
            debug=args.get("debug", False),
        )
        pipeline = self._pipeline_or_raise()
        result = await self.run_pipeline(req)
        outcome = pipeline.last_outcome
        if outcome is PipelineOutcome.EMPTY:
            return _EMPTY_RESULT_TEXT
        if outcome is PipelineOutcome.FAILURE:
            raise RagPipelineServiceError(
                f"RAG pipeline failed: outcome={outcome.value}"
            )
        text: str = result.augmented_text
        return text

    async def fmt_list_documents(self, args: ToolArgs) -> str:
        """Format list_documents MCP tool result as plain text for LLM tool result."""
        lang = args.get("lang")
        if lang is not None and lang not in _LANGS:
            return "Error: lang must be 'ja' or 'en'."
        raw_limit = args.get("limit", 20)
        if (
            isinstance(raw_limit, bool)
            or not isinstance(raw_limit, int)
            or not _LIMIT_MIN <= raw_limit <= _LIMIT_MAX
        ):
            return f"Error: limit must be an integer between {_LIMIT_MIN} and {_LIMIT_MAX}."
        limit = raw_limit
        rows = self._doc_mgr.list_documents(
            lang if isinstance(lang, str) else None, limit
        )
        if not rows:
            return "No documents found."
        return "\n".join(
            f"{r['url']} [{r['lang']}] {r['chunk_count']} chunks" for r in rows
        )

    async def fmt_delete_document(self, args: ToolArgs) -> str:
        """Format delete_document MCP tool result as plain text for LLM tool result."""
        raw_url = args.get("url")
        if not isinstance(raw_url, str):
            return "Error: url must be a string."
        url = raw_url.strip()
        if not url:
            return "Error: url is required."
        ok = self._doc_mgr.delete_document(url)
        return f"Deleted: {url}" if ok else f"Not found: {url}"

    async def fmt_debug_pipeline(self, args: ToolArgs) -> str:
        """Format rag_debug_pipeline result as JSON summary for LLM tool result."""
        if (error := _blank_text_error(args, "query")) is not None:
            return error
        req = RagRunRequest(
            query=args["query"],
            history_context=args.get("history_context", []),
        )
        result = await self.run_debug_pipeline(req)
        raw: bytes = orjson.dumps(
            {
                "query": result.query,
                "queries": result.queries,
                "merged_count": len(result.merged_hits),
                "reranked_count": len(result.reranked_hits),
                "selected_count": len(result.selected_hits),
                "elapsed": result.elapsed,
                "augmented_text": result.augmented_text,
            },
            option=orjson.OPT_INDENT_2,
        )
        return raw.decode()

    def get_dispatch_table(
        self,
    ) -> dict[str, Callable[[ToolArgs], Awaitable[str]]]:
        """Return the dispatch table mapping rag-mcp tool names to handler methods."""
        return {
            "rag_run_pipeline": self.fmt_run_pipeline,
            "rag_debug_pipeline": self.fmt_debug_pipeline,
            "rag_list_documents": self.fmt_list_documents,
            "rag_delete_document": self.fmt_delete_document,
        }


_service: RagPipelineMCPService = RagPipelineMCPService()
