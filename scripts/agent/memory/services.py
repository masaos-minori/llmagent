"""scripts/agent/memory/services.py

MemoryServices — facade over the memory service instances.

Replaces MemoryLayer as the AppServices.memory type. The retired maintenance forwardings and the
retired statistics are gone, so the facade carries lifecycle and retrieval delegation only.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from agent.memory.embedding_client import EmbeddingClient
from agent.memory.ingestion import MemoryIngestionService
from agent.memory.injection import MemoryInjectionService
from agent.memory.models import HistoryMessage, MemorySnippet
from agent.memory.retriever import HybridRetriever


@dataclass(frozen=True)
class MemoryCounters:
    """Live operator-facing view of the layer: mode, circuit state, and degradation counts."""

    mode: str
    circuit_open: bool
    fts_fallback_count: int
    embed_skip_count: int


class MemoryServices:
    """Facade over memory sub-services; injected into AppServices.memory."""

    def __init__(
        self,
        injection: MemoryInjectionService,
        ingestion: MemoryIngestionService,
        retriever: HybridRetriever,
        embedding_client: EmbeddingClient,
    ) -> None:
        """Initialize the memory services facade with injection, ingestion, and retrieval components."""
        self.injection = injection
        self.ingestion = ingestion
        self.retriever = retriever
        self.embedding_client = embedding_client

    def get_activation_mode(self) -> str:
        """Return one of: 'fts-only' / 'degraded' / 'hybrid'."""
        embed_status = self.embedding_client.get_status()
        if not embed_status.enabled:
            return "fts-only"
        if embed_status.circuit_open:
            return "degraded"
        return "hybrid"

    def get_counters(self) -> MemoryCounters:
        """Return the live counters, read from the components at call time.

        The values live on the retriever (FTS fallbacks), the ingestion service (embed
        skips), and the embedding client (circuit state), so nothing is forwarded into
        a second store that could go stale.
        """
        return MemoryCounters(
            mode=self.get_activation_mode(),
            circuit_open=self.embedding_client.get_status().circuit_open,
            fts_fallback_count=self.retriever.fts_fallback_count,
            embed_skip_count=self.ingestion.stat_embed_skip,
        )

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
        """Extract and persist memories from session history.

        Returns whether every extracted event was processed; `False` means `deadline_spent`
        stopped the remaining events. `resumed` and `on_processed` are those of
        `MemoryIngestionService.on_session_stop`.
        """
        return await self.ingestion.on_session_stop(
            session_id,
            history,
            turn_id,
            deadline_spent,
            resumed=resumed,
            on_processed=on_processed,
        )

    async def on_user_prompt(
        self,
        query: str,
        session_id: int | None,
    ) -> list[MemorySnippet]:
        """Return relevant snippets for the current user query."""
        return await self.injection.on_user_prompt(query, session_id)
