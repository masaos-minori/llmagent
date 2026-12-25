#!/usr/bin/env python3
"""scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py

RagPipelineMCPService: wraps RagPipeline for use in rag-pipeline-mcp server.

Dependency direction: mcp_servers.rag_pipeline.rag_pipeline_models → mcp_servers.rag_pipeline.rag_pipeline_service → mcp_servers.rag_pipeline.rag_pipeline_server
"""

from __future__ import annotations

import dataclasses
import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Protocol, cast

import httpx
import orjson
from pydantic import BaseModel, ValidationError
from rag.enums import PipelineOutcome
from rag.exceptions import RagLayerError
from rag.models_data import TwoStageFetchResult
from rag.stage import AugmentRunResult
from shared.types import RagConfig, RagHit

from mcp_servers.models import ToolArgs
from mcp_servers.rag_pipeline.document_manager import DocumentManager
from mcp_servers.rag_pipeline.rag_pipeline_models import (
    LIMIT_MAX,
    LIMIT_MIN,
    PipelineCapture,
    RagDebugRequest,
    RagDebugResponse,
    RagDeleteDocumentRequest,
    RagListDocumentsRequest,
    RagPipelineConfig,
    RagPipelineServiceError,
    RagRunRequest,
    RagRunResponse,
)

logger = logging.getLogger(__name__)


class RagPipelineLike(Protocol):
    """Structural protocol for the pipeline object; avoids circular imports."""

    async def augment_run(
        self,
        query: str,
        debug_fn: Callable[..., None] | None = ...,
        history_context: str = ...,
    ) -> AugmentRunResult:
        """Run the pipeline and return this request's own result (text, hits, timings, outcome)."""
        ...


def _hit_to_dict(hit: RagHit) -> dict[str, Any]:
    """Convert a pipeline hit dataclass to the dict shape the response models carry."""
    if dataclasses.is_dataclass(hit) and not isinstance(hit, type):
        return dataclasses.asdict(hit)
    raise TypeError(f"Unsupported hit type: {type(hit)}")


def _hits_to_dicts(
    hits: Sequence[RagHit],
) -> list[dict[str, Any]]:
    """Convert a list of hit dataclasses to a list of dicts."""
    return [_hit_to_dict(h) for h in hits]


_LIMIT_MIN, _LIMIT_MAX = LIMIT_MIN, LIMIT_MAX

# Documented tool-level text for the empty outcome.
_EMPTY_RESULT_TEXT = "(No relevant documents found in the knowledge base.)"


def _url_error(error_type: str) -> str:
    if error_type in ("string_type", "missing"):
        return "Error: url must be a string."
    return "Error: url is required."


# The text each failed argument returns; a field outside this table is re-raised and
# dispatch turns it into a `Validation error:` result.
_ARG_ERRORS: dict[str, Callable[[str], str]] = {
    "query": lambda _type: "Error: query is required.",
    "lang": lambda _type: "Error: lang must be 'ja' or 'en'.",
    "limit": lambda _type: (
        f"Error: limit must be an integer between {_LIMIT_MIN} and {_LIMIT_MAX}."
    ),
    "url": _url_error,
}


def _validated[RequestT: BaseModel](
    model: type[RequestT], args: ToolArgs
) -> RequestT | str:
    """Validate `args` with `model`; return the model or the existing error text.

    Only the model's own fields are read, so an undeclared argument stays ignored. A failure
    outside `_ARG_ERRORS` (the `history_context` bounds) is re-raised.
    """
    fields = {key: args[key] for key in model.model_fields if key in args}
    try:
        return model(**fields)
    except ValidationError as exc:
        for error in exc.errors():
            handler = _ARG_ERRORS.get(str(error["loc"][0]) if error["loc"] else "")
            if handler is not None:
                return handler(error["type"])
        raise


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
            self._doc_mgr = DocumentManager(
                rag_db_path=cfg.rag_db_path, sqlite_vec_so=cfg.sqlite_vec_so
            )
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
        self, last_fetch_result: TwoStageFetchResult | None
    ) -> list[dict[str, Any]]:
        """Build selected_hits list from pipeline fetch result."""
        if last_fetch_result is None:
            return []
        return _hits_to_dicts(last_fetch_result.hits)

    async def _run_result(
        self, req: RagRunRequest, debug_fn: Callable[..., None] | None
    ) -> AugmentRunResult:
        """Run the pipeline once and return that request's own result."""
        pipeline = self._pipeline_or_raise()
        history_str = "\n".join(req.history_context)
        return await self._augment_or_convert(
            pipeline, req.query, debug_fn, history_str
        )

    async def run_pipeline(self, req: RagRunRequest) -> RagRunResponse:
        """Execute MQE→Search→RRF→Rerank→Dedup→Augment and return formatted result."""
        capture_fn, _ = self._make_capture_fn()
        result = await self._run_result(req, capture_fn if req.debug else None)
        return RagRunResponse(
            query=req.query,
            augmented_text=result.text,
            selected_hits=self._build_selected_hits(result.fetch_result),
        )

    @staticmethod
    async def _augment_or_convert(
        pipeline: RagPipelineLike,
        query: str,
        debug_fn: Callable[..., None] | None,
        history_context: str,
    ) -> AugmentRunResult:
        """Run the pipeline and convert a rag-layer failure into the service error."""
        try:
            return await pipeline.augment_run(
                query, debug_fn=debug_fn, history_context=history_context
            )
        except RagLayerError as e:
            raise RagPipelineServiceError(f"RAG pipeline failed: {e}") from e

    async def run_debug_pipeline(self, req: RagRunRequest) -> RagDebugResponse:
        """Execute pipeline capturing all intermediate stage outputs."""
        capture_fn, captured = self._make_capture_fn()
        result = await self._run_result(req, capture_fn)

        return RagDebugResponse(
            query=req.query,
            augmented_text=result.text,
            selected_hits=self._build_selected_hits(result.fetch_result),
            queries=captured.get("queries", []),
            merged_hits=captured.get("merged", []),
            reranked_hits=captured.get("reranked", []),
            elapsed=dict(result.timings),
        )

    # ── MCP tool dispatch formatters ──────────────────────────────────────────

    async def fmt_run_pipeline(self, args: ToolArgs) -> str:
        """Format rag_run_pipeline result as plain text for LLM tool result."""
        req = _validated(RagRunRequest, args)
        if isinstance(req, str):
            return req
        capture_fn, _ = self._make_capture_fn()
        result = await self._run_result(req, capture_fn if req.debug else None)
        outcome = result.outcome
        if outcome is PipelineOutcome.EMPTY:
            return _EMPTY_RESULT_TEXT
        if outcome is PipelineOutcome.FAILURE:
            raise RagPipelineServiceError(
                f"RAG pipeline failed: outcome={outcome.value}"
            )
        text: str = result.text
        return text

    async def fmt_list_documents(self, args: ToolArgs) -> str:
        """Format list_documents MCP tool result as plain text for LLM tool result."""
        req = _validated(RagListDocumentsRequest, args)
        if isinstance(req, str):
            return req
        rows = self._doc_mgr.list_documents(req.lang, req.limit)
        if not rows:
            return "No documents found."
        return "\n".join(
            f"{r['url']} [{r['lang']}] {r['chunk_count']} chunks" for r in rows
        )

    async def fmt_delete_document(self, args: ToolArgs) -> str:
        """Format delete_document MCP tool result as plain text for LLM tool result."""
        req = _validated(RagDeleteDocumentRequest, args)
        if isinstance(req, str):
            return req
        url = req.url
        ok = self._doc_mgr.delete_document(url)
        return f"Deleted: {url}" if ok else f"Not found: {url}"

    async def fmt_debug_pipeline(self, args: ToolArgs) -> str:
        """Format rag_debug_pipeline result as JSON summary for LLM tool result."""
        debug_req = _validated(RagDebugRequest, args)
        if isinstance(debug_req, str):
            return debug_req
        req = RagRunRequest(
            query=debug_req.query, history_context=debug_req.history_context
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
