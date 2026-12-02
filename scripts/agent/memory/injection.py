"""scripts/agent/memory/injection.py

MemoryInjectionService — on_session_start / on_user_prompt lifecycle hooks.

Reads from the memory store and injects relevant snippets into the LLM context.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from agent.memory.embedding_client import EmbeddingClient
from agent.memory.enums import MemoryType
from agent.memory.exceptions import InjectionValidationError
from agent.memory.models import EpisodicHit, MemorySnippet
from agent.memory.retriever import HybridRetriever
from agent.memory.snippet_filter import (
    filter_pii,
    label_as_past_observation,
    truncate_snippet,
)
from agent.memory.types import MemoryEntry, MemoryQuery

logger = logging.getLogger(__name__)


def _exclude_current_session(
    hits: Sequence[EpisodicHit], session_id: int | None
) -> list[EpisodicHit]:
    """Drop hits extracted from the session whose history is already in context.

    Deduplication belongs to injection, not to the session layer: the restored
    history already carries the same information.
    """
    if session_id is None:
        return list(hits)
    return [hit for hit in hits if hit.event.session_id != session_id]


@dataclass(frozen=True)
class InjectionPolicy:
    """Controls how many semantic/episodic memories are injected per turn."""

    max_semantic: int = 5
    max_episodic: int = 3
    min_importance: float = 0.3
    format_prefix_semantic: str = "[Semantic memory]"
    format_prefix_episodic: str = "[Episodic memory]"
    max_snippet_length: int = 500


class MemoryInjectionService:
    """Injects relevant memory snippets into the LLM context per lifecycle hook."""

    def __init__(
        self,
        policy: InjectionPolicy,
        retriever: HybridRetriever,
        embed_client: EmbeddingClient,
        project: str = "",
        repo: str = "",
        branch: str = "",
    ) -> None:
        """Initialize the memory injection service with its dependencies."""
        self._policy = policy
        self._retriever = retriever
        self._embed_client = embed_client
        self._project = project
        self._repo = repo
        self._branch = branch

    def on_session_start(self) -> list[MemorySnippet]:
        """Retrieve pinned and high-importance semantic memories when a new session starts."""
        entries = self._retriever.top_semantic(
            limit=self._policy.max_semantic,
            min_importance=self._policy.min_importance,
            project=self._project,
            repo=self._repo,
            branch=self._branch,
        )
        if not entries:
            return []
        snippets = self._build_snippets_from_entries(
            entries, self._policy.format_prefix_semantic, "semantic"
        )
        logger.info(
            "MemoryInjectionService.on_session_start: injecting %d entries",
            len(snippets),
        )
        return snippets

    def _snippet_text(self, text: str, log_method_name: str) -> str:
        """Apply the redaction and size rules to one snippet text.

        `log_method_name` is embedded in warning logs to preserve the exact
        message text previously emitted by each of this method's two callers.
        The size rule bounds the content, not the label that frames it.
        """
        filtered = filter_pii(text)
        text = filtered.text if filtered.text is not None else text
        truncated = truncate_snippet(text, self._policy.max_snippet_length)
        if filtered.was_filtered:
            logger.warning(
                "MemoryInjectionService.%s: redacted PII from 1 snippet",
                log_method_name,
            )
        if truncated.was_truncated:
            logger.warning(
                "MemoryInjectionService.%s: truncated snippet from %d chars to %d chars",
                log_method_name,
                truncated.original_length,
                self._policy.max_snippet_length,
            )
        return truncated.text

    def _build_snippets_from_entries(
        self,
        entries: Sequence[MemoryEntry],
        prefix: str,
        source: str,
    ) -> list[MemorySnippet]:
        """Build MemorySnippet list from ranked legacy entries."""
        return [
            MemorySnippet(
                text=(
                    f"{prefix} "
                    f"{self._snippet_text(entry.summary if entry.summary else entry.content[:100], '_build_snippets_from_entries')}"
                ),
                source=source,
            )
            for entry in entries
        ]

    def _build_snippets_from_hits(
        self,
        hits: Sequence[EpisodicHit],
        source: str,
    ) -> list[MemorySnippet]:
        """Build MemorySnippet list from ranked canonical events.

        Canonical events are past observation, so the snippet carries the label the redaction
        module owns instead of the policy prefix the legacy entry path uses.
        """
        return [
            MemorySnippet(
                text=label_as_past_observation(
                    self._snippet_text(
                        hit.event.summary
                        if hit.event.summary
                        else hit.event.content[:100],
                        "_build_snippets_from_hits",
                    )
                ),
                source=source,
            )
            for hit in hits
        ]

    async def on_user_prompt(
        self,
        query: str,
        session_id: int | None,
    ) -> list[MemorySnippet]:
        """Perform query-based hybrid retrieval for semantic memory injection.

        Memories whose provenance `session_id` equals the current session are
        excluded because that session's history is already in context.
        """
        # Primary task-specific restoration path. Performs query-based hybrid retrieval.
        if not query.strip():
            raise InjectionValidationError("on_user_prompt query must not be empty")
        embed_result = await self._embed_client.fetch(query)
        embedding = embed_result.embedding if embed_result.success else None
        hits_s = self._retriever.search(
            MemoryQuery(
                query=query,
                memory_type=MemoryType.SEMANTIC,
                limit=self._policy.max_semantic,
            ),
            embedding=embedding,
            project=self._project,
            repo=self._repo,
            branch=self._branch,
        )
        hits_e = self._retriever.search(
            MemoryQuery(
                query=query,
                memory_type=MemoryType.EPISODIC,
                limit=self._policy.max_episodic,
            ),
            embedding=embedding,
            project=self._project,
            repo=self._repo,
            branch=self._branch,
        )
        snippets_s = self._build_snippets_from_hits(
            _exclude_current_session(hits_s, session_id),
            "semantic",
        )
        snippets_e = self._build_snippets_from_hits(
            _exclude_current_session(hits_e, session_id),
            "episodic",
        )
        snippets = snippets_s + snippets_e
        if snippets:
            logger.debug(
                "MemoryInjectionService.on_user_prompt: returning %d snippets",
                len(snippets),
            )
        return snippets
