"""scripts/agent/memory/ingestion.py

MemoryIngestionService — on_session_stop and the dedup policy.

Canonical path (REQ-008): exact-hash dedup runs before the similarity check, a repeated event
increments recurrence on the existing row instead of creating a second one, and the near-duplicate
link is recorded through the relation write.
"""

from __future__ import annotations

import hashlib
import logging

from db.config import DbConfig
from shared.capacity_metrics import RevalidationTracker
from shared.memory_defaults import MEMORY_MAX_CONTENT_CHARS

from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingErrorKind,
    EmbeddingResult,
)
from agent.memory.enums import (
    DedupPolicy,
    RelationType,
)
from agent.memory.exceptions import MemoryStorageError
from agent.memory.extract import ExtractionPolicy, extract_memories
from agent.memory.models import EpisodicEvent, HistoryMessage
from agent.memory.retriever import HybridRetriever
from agent.memory.store import MemoryStore
from agent.memory.write_ops import (
    increment_recurrence,
    save_event,
    write_relation,
)

logger = logging.getLogger(__name__)


def _normalized_hash(content: str) -> str:
    """Return the hash of the normalized content used for exact-hash dedup.

    Punctuation and whitespace differences reach the same key, so the same statement written with a
    different formatting cannot create a second event. Computed here with no external dependency.
    """
    kept = "".join(ch for ch in content.lower() if ch.isalnum() or ch.isspace())
    normalized = " ".join(kept.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class MemoryIngestionService:
    """Extracts, deduplicates, and persists canonical events from session history."""

    def __init__(
        self,
        store: MemoryStore,
        retriever: HybridRetriever,
        embed_client: EmbeddingClient,
        dedup_policy: DedupPolicy | None = None,
        repo: str = "",
        branch: str = "",
        max_content_chars: int = MEMORY_MAX_CONTENT_CHARS,
        *,
        db_config: DbConfig,
        extraction_policy: ExtractionPolicy | None = None,
        capacity: RevalidationTracker | None = None,
    ) -> None:
        """Initialize the memory extraction and persistence pipeline.

        ``capacity`` is the revalidation tracker forwarded to every `save_event`
        call; `None` keeps the writes ungated, as before.
        """
        self._db_config = db_config
        self._capacity = capacity
        self._store = store
        self._retriever = retriever
        self._embed_client = embed_client
        self._dedup_policy = dedup_policy or DedupPolicy()
        self._extraction_policy = extraction_policy or ExtractionPolicy()
        self._repo = repo
        self._branch = branch
        self._max_content_chars = max_content_chars
        self.stat_embed_skip: int = 0

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def on_session_stop(
        self,
        session_id: int | None,
        history: list[HistoryMessage],
        turn_id: str | None = None,
    ) -> None:
        """Extract canonical events from history and persist them with dedup.

        Exact-hash dedup runs before the embedding similarity check.
        """
        events = extract_memories(
            history=history,
            session_id=session_id,
            turn_id=turn_id,
            repo=self._repo,
            branch=self._branch,
            max_content_chars=self._max_content_chars,
            policy=self._extraction_policy,
        )
        if not events:
            logger.debug("MemoryIngestionService.on_session_stop: no events extracted")
            return
        for event in events:
            await self._persist_event_with_dedup(event)
        logger.info(
            "MemoryIngestionService.on_session_stop: processed %d events; %d embed_skipped",
            len(events),
            self.stat_embed_skip,
        )

    # ── Canonical pipeline (REQ-008) ──────────────────────────────────────────

    async def _persist_event_with_dedup(self, event: EpisodicEvent) -> None:
        """Exact-hash dedup, then embed and persist one canonical event.

        An identical normalized content increments recurrence on the existing event instead of
        creating a second one, so the pipeline does not duplicate the same failure.
        """
        existing = self._find_exact_hash_duplicate(event)
        if existing is not None:
            increment_recurrence(existing.event_id, db_config=self._db_config)
            logger.debug(
                "memory.exact_hash_dup: event_id=%r is the same content as %r; recurrence incremented",
                event.event_id,
                existing.event_id,
            )
            return
        embed_result = await self._fetch_embed_result_tracked(
            event.content, event.event_id
        )
        await self._persist_event_with_embedding(event, embed_result)

    async def _persist_event_with_embedding(
        self, event: EpisodicEvent, embed_result: EmbeddingResult
    ) -> None:
        """Persist one canonical event to SQLite and record its duplicate links."""
        embedding = embed_result.embedding if embed_result.success else None
        save_event(
            event,
            embedding=embedding,
            embed_dim=self._store.embed_dim,
            db_config=self._db_config,
            capacity=self._capacity,
        )
        if embedding is not None:
            self._link_canonical_duplicates(event, embedding)
        logger.info(
            "memory.persist event_id=%r type=%s importance=%.2f",
            event.event_id,
            event.event_type.value,
            event.importance,
        )

    def _find_exact_hash_duplicate(self, event: EpisodicEvent) -> EpisodicEvent | None:
        """Return the in-scope canonical event whose normalized content hashes identically.

        The candidate rows come from the store's batched full-scope accessor, so this method owns
        only the hash comparison; the candidate window is the whole repository and branch scope,
        not an accessor's default limit.
        """
        key = _normalized_hash(event.content)
        for candidate in self._store.iter_events(event.repository, event.branch):
            if (
                candidate.event_id != event.event_id
                and _normalized_hash(candidate.content) == key
            ):
                return candidate
        return None

    def _canonical_dedup_threshold(self) -> float:
        """Return the near-duplicate threshold the canonical path uses.

        The configured policy threshold is the only source: an L2 distance below which a
        nearest neighbor is recorded as `duplicate_of`.
        """
        return self._dedup_policy.threshold

    def _canonical_neighbor_ids(
        self, embedding: list[float], event_id: str
    ) -> list[str]:
        """Return the near-duplicate neighbor ids below the canonical threshold.

        This is the place the canonical path reads the hit shape. The hard repository and branch filters apply
        here as they do at retrieval, so the comparison stays inside the current repository and
        branch; no session value is passed, so events from the current session remain candidates.
        """
        threshold = self._canonical_dedup_threshold()
        hits = self._retriever.knn_search(
            embedding,
            limit=5,
            branch=self._branch,
            repo=self._repo,
        )
        return [
            hit.event.event_id
            for hit in hits
            # vec0 scores are negative L2 distances, so `-hit.score` is the distance.
            if hit.event.event_id != event_id and -hit.score < threshold
        ]

    def _link_canonical_duplicates(
        self, event: EpisodicEvent, embedding: list[float]
    ) -> None:
        """Record one DUPLICATE_OF relation per canonical near-duplicate neighbor.

        The event row is persisted before the relation, so both sides of the pair resolve; a relation
        failure is reported through `MemoryStorageError`, which carries the relation kind and pair.
        """
        for neighbor_id in self._canonical_neighbor_ids(embedding, event.event_id):
            try:
                write_relation(
                    event.event_id,
                    neighbor_id,
                    RelationType.DUPLICATE_OF,
                    db_config=self._db_config,
                )
            except MemoryStorageError as e:
                logger.warning("episodic_relations insert failed: %s", e)

    async def _fetch_embed_result_tracked(
        self, content: str, identifier: str
    ) -> EmbeddingResult:
        """Fetch the embedding for content; on failure, record the skip stat and log the identifier.

        The canonical event id reaches this helper, so the stat and the log line stay in one place.
        """
        embed_result = await self._fetch_embed_result(content)
        if not embed_result.success:
            self.stat_embed_skip += 1
            logger.info(
                "memory.embed_skip: stored without embedding (reason=%s) id=%r",
                embed_result.error_kind,
                identifier,
            )
        return embed_result

    async def _fetch_embed_result(self, content: str) -> EmbeddingResult:
        """Fetch embedding and return result (with fallback on failure)."""
        try:
            return await self._embed_client.fetch(content)
        except Exception:  # noqa: BLE001 — embedding fetch failure must fall back to storing without embedding, not abort ingestion
            return EmbeddingResult(
                success=False,
                error_kind=EmbeddingErrorKind.UNKNOWN_ERROR,
                embedding=None,
            )

    # ── Manual write ──────────────────────────────────────────────────────────
