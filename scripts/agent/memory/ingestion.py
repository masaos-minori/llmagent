"""scripts/agent/memory/ingestion.py

MemoryIngestionService — on_session_stop and the dedup policy.

Canonical path (REQ-008): exact-hash dedup runs before the similarity check, a repeated event
increments recurrence on the existing row instead of creating a second one, and the near-duplicate
link is recorded through the relation write.
"""

from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
from collections.abc import Callable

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
    EventType,
    RelationType,
)
from agent.memory.exceptions import MemoryStorageError
from agent.memory.extract import (
    EVIDENCE_PATTERNS,
    ExtractionPolicy,
    extract_indexed_memories,
)
from agent.memory.models import EpisodicEvent, HistoryMessage
from agent.memory.retriever import HybridRetriever
from agent.memory.statement_filter import significant_terms
from agent.memory.store import MemoryStore
from agent.memory.write_ops import (
    increment_recurrence,
    open_failures,
    reopen_failure,
    resolve_failures,
    save_event,
    superseded_event_ids,
    write_relation,
)

logger = logging.getLogger(__name__)

_TRAILING_TERMINATOR = re.compile(r"(?<![.!?。\s])[\s.!?。]+$")


def _normalized_hash(content: str) -> str:
    """Return the hash of the normalized content used for exact-hash dedup.

    Only width (NFKC), case, white space, and a trailing sentence terminator are folded.
    Every other symbol stays significant, so "1.5" and "15" are different statements.
    """
    folded = unicodedata.normalize("NFKC", content).lower()
    normalized = _TRAILING_TERMINATOR.sub("", " ".join(folded.split()))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _matched_failures(failures: list[tuple[str, str]], resolution: str) -> list[str]:
    """Return the ids of the open failures that *resolution* is evidence for.

    Every failure with the same normalized content, plus the failures of one other
    content when it is the only other content sharing a significant term.
    """
    own = _normalized_hash(resolution)
    terms = significant_terms(resolution, EVIDENCE_PATTERNS)
    exact: list[str] = []
    related: dict[str, list[str]] = {}
    for failure_id, content in failures:
        key = _normalized_hash(content)
        if key == own:
            exact.append(failure_id)
        elif terms & significant_terms(content, EVIDENCE_PATTERNS):
            related.setdefault(key, []).append(failure_id)
    if len(related) == 1:
        exact.extend(next(iter(related.values())))
    return exact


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
        deadline_spent: Callable[[], bool] | None = None,
        *,
        resumed: bool = False,
        on_processed: Callable[[int], None] | None = None,
    ) -> bool:
        """Extract canonical events from history and persist them with dedup.

        Exact-hash dedup runs before the embedding similarity check. The stored events of the
        scope are walked once per call into an index keyed by (event type, normalized hash), and
        each saved event is added to it, so a batch costs one scan and intra-batch duplicates are
        still found. `deadline_spent` is checked before each event; an event already started is
        not interrupted. `on_processed` receives the history index of each source message
        whose event was persisted, so a caller can record progress; `resumed` marks a
        suffix of an already processed conversation. Returns `True` when every extracted event was processed (or none was
        extracted) and `False` when the deadline stopped the remaining events.
        """
        events = extract_indexed_memories(
            history=history,
            session_id=session_id,
            turn_id=turn_id,
            repo=self._repo,
            branch=self._branch,
            max_content_chars=self._max_content_chars,
            policy=self._extraction_policy,
            resumed=resumed,
        )
        if not events:
            logger.debug("MemoryIngestionService.on_session_stop: no events extracted")
            return True
        index = self._build_dedup_index(self._repo)
        for processed, (source, event) in enumerate(events):
            if deadline_spent is not None and deadline_spent():
                logger.warning(
                    "MemoryIngestionService.on_session_stop: deadline spent after "
                    "%d of %d events; the remaining events were not persisted",
                    processed,
                    len(events),
                )
                return False
            await self._persist_event_with_dedup(event, index)
            if on_processed is not None:
                on_processed(source)
        logger.info(
            "MemoryIngestionService.on_session_stop: processed %d events; %d embed_skipped",
            len(events),
            self.stat_embed_skip,
        )
        return True

    # ── Canonical pipeline (REQ-008) ──────────────────────────────────────────

    async def _persist_event_with_dedup(
        self,
        event: EpisodicEvent,
        index: dict[tuple[EventType, str], EpisodicEvent],
    ) -> None:
        """Exact-hash dedup, then embed and persist one canonical event.

        An identical normalized content of the same event type increments recurrence on the
        existing event instead of creating a second one, so the pipeline does not duplicate the
        same statement. Identical content of a different type persists as its own event.
        `recurrence` therefore means the same statement of the same type repeated (route A of
        the dedup decision).
        """
        existing = self._find_exact_hash_duplicate(event, index)
        if existing is not None:
            increment_recurrence(existing.event_id, db_config=self._db_config)
            self._apply_lifecycle(existing.event_id, event, repeated=True)
            logger.debug(
                "memory.exact_hash_dup: event_id=%r is the same content as %r; recurrence incremented",
                event.event_id,
                existing.event_id,
            )
            return
        embed_result = await self._fetch_embed_result_tracked(
            event.content, event.event_id
        )
        superseded = await self._persist_event_with_embedding(event, embed_result)
        self._apply_lifecycle(event.event_id, event, repeated=False)
        # A superseded row no longer matches a repeat of its statement.
        for key in [k for k, v in index.items() if v.event_id in superseded]:
            del index[key]
        # An older stored candidate keeps precedence, as in the first-match walk.
        index.setdefault((event.event_type, _normalized_hash(event.content)), event)

    async def _persist_event_with_embedding(
        self, event: EpisodicEvent, embed_result: EmbeddingResult
    ) -> set[str]:
        """Persist one canonical event to SQLite and record its duplicate links.

        Returns the ids of the events the new one supersedes.
        """
        embedding = embed_result.embedding if embed_result.success else None
        save_event(
            event,
            embedding=embedding,
            embed_dim=self._store.embed_dim,
            db_config=self._db_config,
            capacity=self._capacity,
        )
        superseded: set[str] = set()
        if embedding is not None:
            superseded = self._link_canonical_duplicates(event, embedding)
        logger.info(
            "memory.persist event_id=%r type=%s importance=%.2f",
            event.event_id,
            event.event_type.value,
            event.importance,
        )
        return superseded

    def _apply_lifecycle(
        self, event_id: str, event: EpisodicEvent, *, repeated: bool
    ) -> None:
        """Apply the state rules of one stored or repeated event.

        A repeated failure is reopened. A resolution resolves the open failures of its
        session that `_matched_failures` selects. A failed write is logged and does not
        stop ingestion. `event_id` is the stored row.
        """
        try:
            if event.event_type == EventType.FAILURE and repeated:
                reopen_failure(event_id, db_config=self._db_config)
            if event.event_type != EventType.RESOLUTION or event.session_id is None:
                return
            matched = _matched_failures(
                open_failures(self._repo, event.session_id, db_config=self._db_config),
                event.content,
            )
            if matched:
                resolve_failures(event_id, matched, db_config=self._db_config)
        except MemoryStorageError as e:
            logger.warning("episodic lifecycle update failed: %s", e)

    def _build_dedup_index(
        self, repository: str
    ) -> dict[tuple[EventType, str], EpisodicEvent]:
        """Walk the stored events of the scope once into a first-match dedup index.

        The key is (`event_type`, normalized content hash) and the value is the first stored
        event in `iter_events` order, so the result of a lookup equals the first match of a
        linear walk.
        """
        index: dict[tuple[EventType, str], EpisodicEvent] = {}
        try:
            superseded = superseded_event_ids(db_config=self._db_config)
        except MemoryStorageError as e:
            logger.warning("superseded events could not be read: %s", e)
            superseded = set()
        for candidate in self._store.iter_events(repository):
            if candidate.event_id in superseded:
                continue
            index.setdefault(
                (candidate.event_type, _normalized_hash(candidate.content)), candidate
            )
        return index

    def _find_exact_hash_duplicate(
        self,
        event: EpisodicEvent,
        index: dict[tuple[EventType, str], EpisodicEvent],
    ) -> EpisodicEvent | None:
        """Return the in-scope canonical event with the same normalized content hash and type.

        The match key is the pair (`event_type`, normalized content hash): a failure and a
        resolution with identical text are different statements and never match each other.
        The caller passes one shared index built from the store's batched full-scope accessor,
        so the store is walked once and the candidate window is the whole repository
        scope (every branch of the repository), not an accessor's default limit.
        """
        return index.get((event.event_type, _normalized_hash(event.content)))

    def _canonical_neighbor_ids(
        self, embedding: list[float], event: EpisodicEvent
    ) -> list[str]:
        """Return the near-duplicate neighbor ids below the canonical threshold.

        This is the place the canonical path reads the hit shape. The hard repository filter applies
        here, so the comparison stays inside the primary repository identity, across its
        branches; no session value is passed, so events from the current session remain candidates.
        """
        threshold = self._dedup_policy.threshold
        hits = self._retriever.knn_search(
            embedding,
            # Other types of the same message are at distance 0, so ask for more.
            limit=20,
            repo=self._repo,
        )
        return [
            hit.event.event_id
            for hit in hits
            # vec0 scores are negative L2 distances, so `-hit.score` is the distance.
            if hit.event.event_id != event.event_id
            and hit.event.event_type == event.event_type
            and -hit.score < threshold
        ]

    def _link_canonical_duplicates(
        self, event: EpisodicEvent, embedding: list[float]
    ) -> set[str]:
        """Record one DUPLICATE_OF relation per canonical near-duplicate neighbor.

        The event row is persisted before the relation, so both sides of the pair resolve; a relation
        failure is reported through `MemoryStorageError`, which carries the relation kind and pair.
        """
        superseded: set[str] = set()
        for neighbor_id in self._canonical_neighbor_ids(embedding, event):
            try:
                write_relation(
                    event.event_id,
                    neighbor_id,
                    RelationType.DUPLICATE_OF,
                    db_config=self._db_config,
                )
                superseded.add(neighbor_id)
            except MemoryStorageError as e:
                logger.warning("episodic_relations insert failed: %s", e)
        return superseded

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
