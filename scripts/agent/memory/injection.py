"""scripts/agent/memory/injection.py

MemoryInjectionService — the on_user_prompt lifecycle hook.

Reads from the canonical event store and injects relevant snippets into the LLM context.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from shared.memory_defaults import (
    MEMORY_EMBED_QUERY_MAX_CHARS,
    MEMORY_MAX_CONTENT_CHARS,
    MEMORY_MAX_INJECT_EPISODIC,
)

from agent.memory.embedding_client import EmbeddingClient
from agent.memory.enums import EventType, ResolutionState
from agent.memory.exceptions import InjectionValidationError
from agent.memory.models import EpisodicEvent, EpisodicHit, MemorySnippet
from agent.memory.retriever import HybridRetriever
from agent.memory.snippet_filter import (
    author_role,
    filter_pii,
    label_as_past_observation,
    truncate_snippet,
)
from agent.secrets_masker import mask_secrets

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class InjectionPolicy:
    """Controls how many canonical events are injected per turn."""

    max_episodic: int = MEMORY_MAX_INJECT_EPISODIC
    max_snippet_length: int = MEMORY_MAX_CONTENT_CHARS
    embed_query_max_chars: int = MEMORY_EMBED_QUERY_MAX_CHARS


def _failure_state(event: EpisodicEvent) -> str:
    """State shown in the label of a recalled failure; empty for other events."""
    if event.event_type != EventType.FAILURE:
        return ""
    if event.resolution_state == ResolutionState.UNRESOLVED:
        return "unresolved"
    return "resolved"


class MemoryInjectionService:
    """Injects relevant memory snippets into the LLM context per lifecycle hook."""

    def __init__(
        self,
        policy: InjectionPolicy,
        retriever: HybridRetriever,
        embed_client: EmbeddingClient,
        repo: str = "",
        branch: str = "",
        extra_repos: tuple[str, ...] = (),
    ) -> None:
        """Initialize the memory injection service with its dependencies.

        ``extra_repos`` are further repository identities to recall besides ``repo``.
        """
        self._policy = policy
        self._retriever = retriever
        self._embed_client = embed_client
        self._repo = repo
        self._branch = branch
        self._extra_repos = extra_repos

    def _snippet_text(self, text: str) -> str:
        """Apply the redaction and size rules to one snippet text.

        Warning logs name this method when redaction or truncation fires.
        The size rule bounds the content, not the label that frames it.
        """
        filtered = filter_pii(text)
        text = filtered.text
        truncated = truncate_snippet(text, self._policy.max_snippet_length)
        if filtered.was_filtered:
            logger.warning(
                "MemoryInjectionService._snippet_text: redacted PII from 1 snippet"
            )
        if truncated.was_truncated:
            logger.warning(
                "MemoryInjectionService._snippet_text: truncated snippet from %d "
                "chars to %d chars",
                truncated.original_length,
                self._policy.max_snippet_length,
            )
        return truncated.text

    def _build_snippets_from_hits(
        self,
        hits: Sequence[EpisodicHit],
    ) -> list[MemorySnippet]:
        """Build MemorySnippet list from ranked canonical events.

        Canonical events are past observation, so the snippet carries the label the redaction
        module owns. The score is carried too, because the reduction stage ranks on it.
        """
        return [
            MemorySnippet(
                text=label_as_past_observation(
                    self._snippet_text(hit.event.content),
                    date=hit.event.event_time[:10],
                    event_type=hit.event.event_type.value,
                    role=author_role(hit.event.entities),
                    state=_failure_state(hit.event),
                ),
                score=hit.score,
            )
            for hit in hits
        ]

    async def on_user_prompt(
        self,
        query: str,
        session_id: int | None,
    ) -> list[MemorySnippet]:
        """Perform query-based retrieval for canonical event injection.

        Memories whose provenance `session_id` equals the current session are
        excluded because that session's history is already in context. The exclusion is
        requested from the retriever, which applies it before the result cap, so a
        current-session row never consumes one of the `max_episodic` slots.
        """
        # Primary task-specific restoration path. Performs query-based hybrid retrieval.
        if not query.strip():
            raise InjectionValidationError("on_user_prompt query must not be empty")
        # The endpoint receives the masked query; the local text search keeps it as typed.
        embed_result = await self._embed_client.fetch(
            mask_secrets(query)[: self._policy.embed_query_max_chars]
        )
        embedding = embed_result.embedding if embed_result.success else None
        hits = self._retriever.search(
            query,
            limit=self._policy.max_episodic,
            embedding=embedding,
            repo=self._repo,
            branch=self._branch,
            session_id=session_id,
            extra_repos=self._extra_repos,
        )
        snippets = self._build_snippets_from_hits(hits)
        if snippets:
            logger.debug(
                "MemoryInjectionService.on_user_prompt: returning %d snippets",
                len(snippets),
            )
        return snippets
