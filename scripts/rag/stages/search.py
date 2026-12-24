"""scripts/rag/stages/search.py

Search stage for RAG pipeline."""

from __future__ import annotations

import asyncio
import sqlite3
import struct
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from rag.repository import RagRepository
from rag.stage import PipelineContext, PipelineStage

if TYPE_CHECKING:
    import httpx
    from db.helper import SQLiteHelper

from shared.logger import Logger
from shared.types import RagConfig, RawHit

from rag.enums import StageStatus
from rag.models_result import SearchDiagnostics

logger = Logger(__name__, "/opt/llm/logs/search.log")

# Bounds in-flight embedding requests per search run.
_EMBED_CONCURRENCY = 8

_LEG_ERRORS: tuple[type[BaseException], ...] = (
    sqlite3.OperationalError,
    RuntimeError,
    ValueError,
    OverflowError,
    struct.error,
)


@dataclass
class _LegTally:
    """Attempt, error, and hit counts of one search leg across all queries."""

    attempted: int = 0
    errors: int = 0
    hits: int = 0

    def record(
        self, outcome: tuple[list[RawHit], bool], all_results: list[list[RawHit]]
    ) -> None:
        """Count one leg outcome and collect its hits when there are any."""
        hits, failed = outcome
        self.attempted += 1
        self.errors += int(failed)
        self.hits += len(hits)
        if hits:
            all_results.append(hits)


async def _vector_leg(
    repo: RagRepository, embedding: list[float], top_k: int, query: str
) -> tuple[list[RawHit], bool]:
    """Return (hits, failed) for the vector leg; degrades for `_LEG_ERRORS`, any other exception propagates out of `SearchStage.run`."""
    try:
        hits = cast("list[RawHit]", repo.vector_search(embedding, top_k))
        return hits, False
    except _LEG_ERRORS as e:
        logger.warning("Vector search failed for '%s': %s", query, e)
        return [], True


async def _fts_leg(
    repo: RagRepository, query: str, top_k: int
) -> tuple[list[RawHit], bool]:
    """Return (hits, failed) for the BM25 (FTS) leg; degrades for `_LEG_ERRORS`, any other exception propagates out of `SearchStage.run`."""
    try:
        hits = cast("list[RawHit]", repo.fts_search(query, top_k))
        return hits, False
    except _LEG_ERRORS as e:
        logger.warning("FTS search failed for '%s': %s", query, e)
        return [], True


async def _search_all_queries(
    queries: list[str],
    db: SQLiteHelper,
    cfg: RagConfig,
    http: httpx.AsyncClient | None,
    embed_url: str,
) -> tuple[list[list[RawHit]], SearchDiagnostics]:
    """Run concurrent embedding fetches then independent per-leg DB searches.

    For each query the vector leg runs only when an embedding is available; the
    BM25 (FTS) leg always runs. Each leg records its own attempted, succeeded,
    failed and hit counters, so `vector_errors` counts vector-leg failures and
    `fts_errors` counts FTS-leg failures only. Embeddings are fetched
    concurrently up to `_EMBED_CONCURRENCY`. Sequential DB access avoids
    shared-connection conflicts.
    """
    from rag.llm_client import (
        # Imported at call time so tests/rag/test_rag_stages.py can patch
        # rag.llm_client.get_embedding and have it apply to this module.
        get_embedding,
    )

    sem = asyncio.Semaphore(_EMBED_CONCURRENCY)

    async def _embed_limited(q: str) -> list[float]:
        async with sem:
            return await get_embedding(q, cast("httpx.AsyncClient", http), embed_url)

    raw = await asyncio.gather(
        *(_embed_limited(q) for q in queries),
        return_exceptions=True,
    )
    all_results: list[list[RawHit]] = []
    repo = RagRepository(db)
    embed_ok = 0
    embed_failed = 0
    vector = _LegTally()
    fts = _LegTally()
    for q, result in zip(queries, raw):
        if isinstance(result, Exception):
            logger.warning("Embedding failed for '%s': %s", q, result)
            embed_failed += 1
        elif not isinstance(result, list):
            logger.warning("Unexpected embedding type for '%s': %s", q, type(result))
            embed_failed += 1
        else:
            embed_ok += 1
            vector.record(
                await _vector_leg(repo, result, cfg.top_k_search, q), all_results
            )
        # The FTS leg always runs, even when the embedding failed, so an embedding
        # outage still yields lexical hits for the query.
        fts.record(await _fts_leg(repo, q, cfg.top_k_search), all_results)
    return all_results, SearchDiagnostics(
        embed_ok=embed_ok,
        embed_failed=embed_failed,
        fts_errors=fts.errors,
        vector_errors=vector.errors,
        vector_attempted=vector.attempted,
        vector_succeeded=vector.attempted - vector.errors,
        vector_hits=vector.hits,
        fts_attempted=fts.attempted,
        fts_succeeded=fts.attempted - fts.errors,
        fts_hits=fts.hits,
    )


class SearchStage(PipelineStage):
    """Semantic + BM25 hybrid search stage across all expanded queries."""

    def __init__(
        self,
        cfg: RagConfig,
        http: httpx.AsyncClient | None = None,
        embed_url: str = "",
    ) -> None:
        """Initialize with RAG config, optional HTTP client, and embedding URL."""
        self._cfg = cfg
        self._http = http
        self._embed_url = embed_url

    def get_status(self, ctx: PipelineContext) -> tuple[StageStatus, str | None]:
        """Return the canonical execution status of this stage with an optional reason."""
        d = ctx.search_diagnostics
        attempted = d.vector_attempted + d.fts_attempted
        failed = d.vector_errors + d.fts_errors
        if attempted > 0 and failed == attempted:
            return StageStatus.FAILURE, "all search legs failed"
        if failed > 0:
            return StageStatus.DEGRADED, "search leg failure"
        return StageStatus.SUCCESS, None

    async def run(
        self, ctx: PipelineContext, db: SQLiteHelper | None = None, **kwargs: Any
    ) -> None:
        """Execute hybrid search for all queries and store results in context."""
        if db is None:
            logger.warning("SearchStage.run: db is None, returning empty results")
            ctx.search_results = []
            return
        results, diagnostics = await _search_all_queries(
            ctx.queries, db, self._cfg, self._http, self._embed_url
        )
        ctx.search_results = results
        ctx.search_diagnostics = diagnostics
        if diagnostics.embed_failed > 0:
            logger.warning(
                "search degraded: %d/%d queries lacked embedding",
                diagnostics.embed_failed,
                diagnostics.embed_ok + diagnostics.embed_failed,
            )
        if diagnostics.vector_errors > 0 or diagnostics.fts_errors > 0:
            logger.warning(
                "search degraded: %d vector errors, %d FTS errors",
                diagnostics.vector_errors,
                diagnostics.fts_errors,
            )
