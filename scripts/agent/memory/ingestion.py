"""scripts/agent/memory/ingestion.py

MemoryIngestionService — on_session_stop / write_* / dedup policy.

Extracts memory from conversation history, deduplicates via embedding KNN,
and persists to JSONL + SQLite.

DedupAction.SKIP_NEW: if a near-duplicate embedding exists in the store,
the new entry is discarded instead of stored.

Canonical path (REQ-008): exact-hash dedup runs before the similarity check, a repeated event
increments recurrence on the existing row instead of creating a second one, the near-duplicate
link is recorded through the relation write, and no canonical event is written to JSONL.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import uuid

from db.config import DbConfig
from db.helper import SQLiteHelper
from shared.json_utils import now_iso

from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingErrorKind,
    EmbeddingResult,
)
from agent.memory.enums import (
    DEDUP_THRESHOLDS,
    DedupAction,
    DedupPolicy,
    MemoryType,
    RelationType,
)
from agent.memory.exceptions import MemoryConsistencyError
from agent.memory.extract import ExtractionPolicy, extract_memories
from agent.memory.jsonl_store import JsonlMemoryStore
from agent.memory.models import EpisodicEvent, HistoryMessage
from agent.memory.retriever import HybridRetriever
from agent.memory.store import MemoryStore
from agent.memory.types import MemoryEntry, SourceType
from agent.memory.write_ops import (
    increment_recurrence,
    save_event,
    write_relation,
)
from agent.memory.write_ops import (
    upsert as write_upsert,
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
    """Extracts, deduplicates, and persists memory entries from session history."""

    def __init__(
        self,
        store: MemoryStore,
        jsonl: JsonlMemoryStore,
        retriever: HybridRetriever,
        embed_client: EmbeddingClient,
        dedup_policy: DedupPolicy | None = None,
        project: str = "",
        repo: str = "",
        branch: str = "",
        max_content_chars: int = 500,
        *,
        db_config: DbConfig,
        extraction_policy: ExtractionPolicy | None = None,
    ) -> None:
        """Initialize the memory extraction and persistence pipeline."""
        self._db_config = db_config
        self._store = store
        self._jsonl = jsonl
        self._retriever = retriever
        self._embed_client = embed_client
        self._dedup_policy = dedup_policy or DedupPolicy()
        self._extraction_policy = extraction_policy or ExtractionPolicy()
        self._project = project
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

        Exact-hash dedup runs before the embedding similarity check. Manual writes via
        write_semantic/write_episodic bypass dedup intentionally.
        """
        events = extract_memories(
            history=history,
            session_id=session_id,
            turn_id=turn_id,
            project=self._project,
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

    async def _persist_entry_with_dedup(self, entry: MemoryEntry) -> None:
        """Embed, dedup-check, and persist a single memory entry."""
        embed_result = await self._fetch_embed_result_tracked(
            entry.content, entry.memory_id
        )
        if self._should_skip_dedup(embed_result, entry.memory_id, entry):
            return
        await self._persist_entry_with_embedding(entry, embed_result)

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
        """Persist one canonical event to SQLite with no JSONL write and record its duplicate links."""
        embedding = embed_result.embedding if embed_result.success else None
        save_event(
            event,
            embedding=embedding,
            embed_dim=self._store.embed_dim,
            db_config=self._db_config,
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

        The candidate rows come from the store read path, so this row owns only the hash comparison;
        the candidate window is that accessor's default limit.
        """
        key = _normalized_hash(event.content)
        for candidate in self._store.search_events(
            repository=event.repository, branch=event.branch
        ):
            if (
                candidate.event_id != event.event_id
                and _normalized_hash(candidate.content) == key
            ):
                return candidate
        return None

    def _canonical_dedup_threshold(self) -> float:
        """Return the near-duplicate threshold the canonical path uses.

        The canonical DTO has no source_type field, so the canonical path reads the conversation key of
        the existing threshold table; `_get_dedup_threshold` stays the legacy source-type lookup.
        """
        return DEDUP_THRESHOLDS.get("CONVERSATION", self._dedup_policy.threshold)

    def _canonical_neighbor_ids(
        self, embedding: list[float], event_id: str
    ) -> list[str]:
        """Return the near-duplicate neighbor ids below the canonical threshold.

        Isolated in this helper because it is the only place the canonical path reads the hit shape,
        which the retrieval row moves to `EpisodicHit`. The hard repository and branch filters apply
        here as they do at retrieval, so the comparison stays inside the current repository and
        branch; no session value is passed, so events from the current session remain candidates.
        """
        threshold = self._canonical_dedup_threshold()
        hits = self._retriever.knn_search(
            embedding,
            memory_type=None,
            limit=5,
            branch=self._branch,
            repo=self._repo,
        )
        return [
            hit.event.event_id
            for hit in hits
            if hit.event.event_id != event_id and -hit.score < threshold
        ]

    def _link_canonical_duplicates(
        self, event: EpisodicEvent, embedding: list[float]
    ) -> None:
        """Record one DUPLICATE_OF relation per canonical near-duplicate neighbor.

        The event row is persisted before the relation, so both sides of the pair resolve; a relation
        failure is reported through `MemoryConsistencyError`, which carries the relation kind and pair.
        """
        for neighbor_id in self._canonical_neighbor_ids(embedding, event.event_id):
            try:
                write_relation(
                    event.event_id,
                    neighbor_id,
                    RelationType.DUPLICATE_OF,
                    db_config=self._db_config,
                )
            except MemoryConsistencyError as e:
                logger.warning("episodic_relations insert failed: %s", e)

    async def _persist_entry(self, entry: MemoryEntry) -> None:
        """Persist one entry directly without dedup or duplicate-link checks.

        Used by write_semantic() and write_episodic() (manual writes).
        Automatic session extraction uses on_session_stop() which applies dedup.
        """
        embed_result = await self._fetch_embed_result_tracked(
            entry.content, entry.memory_id
        )
        await self._persist_entry_with_embedding(entry, embed_result)

    async def _fetch_embed_result_tracked(
        self, content: str, identifier: str
    ) -> EmbeddingResult:
        """Fetch the embedding for content; on failure, record the skip stat and log the identifier.

        Both the legacy entry id and the canonical event id reach this helper, so the stat and the log
        line are shared instead of duplicated on the canonical path.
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

    async def _persist_entry_with_embedding(
        self, entry: MemoryEntry, embed_result: EmbeddingResult
    ) -> None:
        """Persist an entry to SQLite and JSONL with the given embedding result."""
        embedding = embed_result.embedding if embed_result.success else None
        write_upsert(
            entry,
            embedding=embedding,
            embed_dim=self._store.embed_dim,
            db_config=self._db_config,
        )
        try:
            await self._jsonl.write(entry)
        except OSError as e:
            logger.warning(
                "memory.jsonl_write_failed memory_id=%r — entry saved in SQLite only: %s",
                entry.memory_id,
                e,
            )
        if embed_result.success and embed_result.embedding is not None:
            self._link_duplicates(entry.memory_id, embed_result.embedding)
        logger.info(
            "memory.persist memory_id=%r type=%s importance=%.2f",
            entry.memory_id,
            entry.memory_type,
            entry.importance,
        )

    def _should_skip_dedup(
        self, embed_result: EmbeddingResult, memory_id: str, entry: MemoryEntry
    ) -> bool:
        """Return True when dedup skips this entry."""
        if (
            self._dedup_policy.action == DedupAction.SKIP_NEW
            and embed_result.success
            and embed_result.embedding is not None
            and self._has_near_duplicate(memory_id, embed_result.embedding, entry)
        ):
            logger.debug("memory.skip_dup memory_id=%r", memory_id)
            return True
        return False

    # ── Dedup helpers ─────────────────────────────────────────────────────────

    def _get_dedup_threshold(self, entry: MemoryEntry) -> float:
        """Return the dedup similarity threshold for this entry's source type."""
        source_key = str(entry.source_type).upper()
        threshold: float = DEDUP_THRESHOLDS.get(
            source_key, self._dedup_policy.threshold
        )
        return threshold

    def _has_near_duplicate(
        self, memory_id: str, embedding: list[float], entry: MemoryEntry
    ) -> bool:
        """Return True if a near-duplicate entry exists within source-type dedup threshold.

        The retriever applies repository and branch as hard filters, so the comparison is scoped to
        the service's current values.
        """
        threshold = self._get_dedup_threshold(entry)
        neighbors = self._retriever.knn_search(
            embedding,
            memory_type=None,
            limit=5,
            branch=self._branch,
            repo=self._repo,
        )
        return any(
            -h.score < threshold and h.event.event_id != memory_id for h in neighbors
        )

    def _link_duplicates(self, memory_id: str, embedding: list[float]) -> None:
        """Find near-duplicate entries and record links in memory_links.

        The same hard filters scope the neighbor lookup, and the hit shape carries the row id as
        `event.event_id` after the retrieval row.
        """
        neighbors = self._retriever.knn_search(
            embedding,
            memory_type=None,
            limit=5,
            branch=self._branch,
            repo=self._repo,
        )
        for hit in neighbors:
            if hit.event.event_id == memory_id:
                continue
            distance = -hit.score
            if distance < self._dedup_policy.threshold:
                try:
                    with SQLiteHelper("session", db_config=self._db_config).open(
                        write_mode=True
                    ) as db:
                        db.execute(
                            "INSERT OR IGNORE INTO memory_links(src_id, dst_id) VALUES (?,?)",
                            (memory_id, hit.event.event_id),
                        )
                        db.commit()
                    logger.debug(
                        "memory_links: %r → %r distance=%.3f",
                        memory_id,
                        hit.event.event_id,
                        distance,
                    )
                except (sqlite3.OperationalError, sqlite3.IntegrityError) as e:
                    logger.warning("memory_links insert failed: %s", e)

    # ── Manual write ──────────────────────────────────────────────────────────

    def _build_manual_entry(
        self,
        *,
        memory_type: MemoryType,
        source_type: SourceType,
        content: str,
        session_id: int | None,
        importance: float,
    ) -> MemoryEntry:
        """Build a MemoryEntry for manually injected memory."""
        now = now_iso()
        return MemoryEntry(
            memory_id=str(uuid.uuid4()),
            memory_type=memory_type,
            source_type=source_type,
            session_id=session_id,
            turn_id=None,
            project=self._project,
            repo=self._repo,
            branch=self._branch,
            content=content,
            summary=content[:120],
            tags=["manual"],
            importance=importance,
            pinned=False,
            created_at=now,
            updated_at=now,
        )

    async def write_semantic(self, session_id: int | None, content: str) -> None:
        """Persist a semantic memory entry manually."""
        entry = self._build_manual_entry(
            memory_type=MemoryType.SEMANTIC,
            source_type=SourceType.RULE,
            content=content,
            session_id=session_id,
            importance=0.7,
        )
        await self._persist_entry(entry)

    async def write_episodic(self, session_id: int | None, content: str) -> None:
        """Persist an episodic memory entry manually."""
        entry = self._build_manual_entry(
            memory_type=MemoryType.EPISODIC,
            source_type=SourceType.CONVERSATION,
            content=content,
            session_id=session_id,
            importance=0.5,
        )
        await self._persist_entry(entry)
