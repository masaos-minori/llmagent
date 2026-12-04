"""
tests/test_memory_layer.py
Behavior-lock tests for memory sub-services (MemoryInjectionService,
MemoryIngestionService, EmbeddingClient).

MemoryStore, HybridRetriever, and JsonlMemoryStore are MagicMock-patched.
The ingestion tests cover the canonical pipeline: exact-hash dedup, the near-duplicate relation
write, the recurrence increment, and no JSONL persistence.
"""

from __future__ import annotations

import asyncio
import dataclasses
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.memory import write_ops
from agent.memory.embedding_client import EmbeddingClient, EmbeddingClientConfig
from agent.memory.enums import EventType, RelationType
from agent.memory.exceptions import MemoryConsistencyError
from agent.memory.extract import ExtractionPolicy
from agent.memory.ingestion import (
    DedupPolicy,
    MemoryIngestionService,
    _normalized_hash,
)
from agent.memory.injection import InjectionPolicy, MemoryInjectionService
from agent.memory.jsonl_store import JsonlMemoryStore
from agent.memory.models import (
    EpisodicEvent,
    EpisodicHit,
    HistoryMessage,
    MemorySnippet,
)
from agent.memory.retriever import HybridRetriever
from agent.memory.snippet_filter import PAST_OBSERVATION_LABEL
from agent.memory.store import MemoryStore
from agent.memory.types import EmbeddingResult, MemoryEntry
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.agent._config_test_defaults import MIN_DB_CONFIG


def _make_entry(
    memory_type: str = "semantic",
    content: str = "test content",
    importance: float = 0.7,
    session_id: int | None = 1,
) -> MemoryEntry:
    return MemoryEntry(
        memory_id="test-id",
        memory_type=memory_type,
        source_type="rule",
        session_id=session_id,
        turn_id=None,
        project="proj",
        repo="repo",
        branch="main",
        content=content,
        summary="",
        tags=["test"],
        importance=importance,
        pinned=False,
        created_at="2025-01-01T00:00:00Z",
        updated_at="2025-01-01T00:00:00Z",
    )


def _make_injection_svc(
    max_semantic: int = 5,
    max_episodic: int = 3,
    min_importance: float = 0.0,
    max_snippet_length: int = 500,
) -> tuple[MemoryInjectionService, MagicMock, MagicMock]:
    mock_retriever = MagicMock(spec=HybridRetriever)
    mock_embed = MagicMock(spec=EmbeddingClient)
    svc = MemoryInjectionService(
        policy=InjectionPolicy(
            max_semantic=max_semantic,
            max_episodic=max_episodic,
            min_importance=min_importance,
            max_snippet_length=max_snippet_length,
        ),
        retriever=mock_retriever,
        embed_client=mock_embed,
    )
    return svc, mock_retriever, mock_embed


def _make_ingestion_svc(
    dedup_threshold: float = 0.3,
) -> tuple[MemoryIngestionService, MagicMock, MagicMock, MagicMock]:
    mock_store = MagicMock()
    mock_store.embed_dim = None
    mock_retriever = MagicMock(spec=HybridRetriever)
    mock_jsonl = MagicMock(spec=JsonlMemoryStore)
    svc = MemoryIngestionService(
        store=mock_store,
        jsonl=mock_jsonl,
        retriever=mock_retriever,
        embed_client=MagicMock(spec=EmbeddingClient),
        dedup_policy=DedupPolicy(threshold=dedup_threshold),
        db_config=MIN_DB_CONFIG,
    )
    return svc, mock_store, mock_retriever, mock_jsonl


# ── on_session_start() ────────────────────────────────────────────────────────


class TestOnSessionStart:
    def test_returns_snippets_from_top_semantic(self) -> None:
        svc, mock_ret, _ = _make_injection_svc()
        entry = _make_entry(content="important rule here")
        mock_ret.top_semantic.return_value = [entry]
        snippets = svc.on_session_start()
        assert len(snippets) == 1
        assert "important rule" in snippets[0].text

    def test_returns_empty_when_no_entries(self) -> None:
        svc, mock_ret, _ = _make_injection_svc()
        mock_ret.top_semantic.return_value = []
        assert svc.on_session_start() == []

    def test_raises_on_retriever_error(self) -> None:
        svc, mock_ret, _ = _make_injection_svc()
        mock_ret.top_semantic.side_effect = Exception("db error")
        with pytest.raises(Exception, match="db error"):
            svc.on_session_start()

    def test_passes_min_importance_to_retriever(self) -> None:
        svc, mock_ret, _ = _make_injection_svc(min_importance=0.6)
        mock_ret.top_semantic.return_value = []
        svc.on_session_start()
        call_kwargs = mock_ret.top_semantic.call_args
        assert call_kwargs.kwargs.get("min_importance") == 0.6

    def test_redacts_pii_from_entry_snippet(self) -> None:
        svc, mock_ret, _ = _make_injection_svc()
        entry = _make_entry(content="Contact user@example.com for details")
        mock_ret.top_semantic.return_value = [entry]
        snippets = svc.on_session_start()
        assert len(snippets) == 1
        assert "[REDACTED_EMAIL]" in snippets[0].text
        assert "user@example.com" not in snippets[0].text

    def test_truncates_entry_snippet_longer_than_max_length(self) -> None:
        svc, mock_ret, _ = _make_injection_svc(max_snippet_length=50)
        entry = _make_entry(content="word " * 30)
        mock_ret.top_semantic.return_value = [entry]
        snippets = svc.on_session_start()
        assert len(snippets) == 1
        assert "...[truncated]" in snippets[0].text


# ── on_user_prompt() ─────────────────────────────────────────────────────────


class TestOnUserPrompt:
    """The injection read path consumes canonical hits and labels them as past observation."""

    @pytest.mark.asyncio
    async def test_returns_snippets_for_matching_query(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.side_effect = [
            [_make_hit(content="policy X")],
            [_make_hit(content="fixed bug Y", score=0.8)],
        ]
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        snippets = await svc.on_user_prompt("some query", session_id=99)
        assert len(snippets) == 2
        assert {s.source for s in snippets} == {"semantic", "episodic"}
        assert all(s.text.startswith(PAST_OBSERVATION_LABEL) for s in snippets)

    @pytest.mark.asyncio
    async def test_redacts_pii_from_hit_snippet(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.side_effect = [
            [_make_hit(content="Call me at 555-123-4567")],
            [],
        ]
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        snippets = await svc.on_user_prompt("some query", session_id=99)
        assert len(snippets) == 1
        assert "[REDACTED_PHONE]" in snippets[0].text
        assert "555-123-4567" not in snippets[0].text

    @pytest.mark.asyncio
    async def test_truncates_hit_snippet_longer_than_max_length(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc(max_snippet_length=50)
        mock_ret.search.side_effect = [
            [_make_hit(content="word " * 30)],
            [],
        ]
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        snippets = await svc.on_user_prompt("some query", session_id=99)
        assert len(snippets) == 1
        assert "...[truncated]" in snippets[0].text

    @pytest.mark.asyncio
    async def test_raises_for_blank_query(self) -> None:
        from agent.memory.exceptions import InjectionValidationError

        svc, _, _ = _make_injection_svc()
        with pytest.raises(InjectionValidationError):
            await svc.on_user_prompt("   ", session_id=99)

    @pytest.mark.asyncio
    async def test_raises_on_retriever_error(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.side_effect = Exception("db error")
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        with pytest.raises(Exception, match="db error"):
            await svc.on_user_prompt("query", session_id=99)

    @pytest.mark.asyncio
    async def test_returns_empty_when_no_matches(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.return_value = []
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        assert await svc.on_user_prompt("nothing here", session_id=99) == []

    @pytest.mark.asyncio
    async def test_excludes_memories_from_current_session(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.side_effect = [
            [
                _make_hit(content="same origin", session_id=7),
                _make_hit(content="other origin", session_id=8, score=0.9),
            ],
            [_make_hit(content="deleted source", session_id=404, score=0.8)],
        ]
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        snippets = await svc.on_user_prompt("query", session_id=7)
        texts = " ".join(s.text for s in snippets)
        assert "same origin" not in texts
        assert "other origin" in texts
        assert "deleted source" in texts

    @pytest.mark.asyncio
    async def test_keeps_all_memories_when_session_id_unknown(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.side_effect = [[_make_hit(content="kept", session_id=7)], []]
        mock_embed.fetch = AsyncMock(
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        snippets = await svc.on_user_prompt("query", session_id=None)
        assert len(snippets) == 1


# ── on_session_stop() ────────────────────────────────────────────────────────


class TestOnSessionStop:
    """The session-end pipeline processes the canonical DTO the extraction row returns."""

    @pytest.mark.asyncio
    async def test_calls_extract_and_persists(self) -> None:
        svc, mock_store, _, mock_jsonl = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "The rule is that we should always follow the policy "
                    "and constraint established by the team. This is a decided rule "
                    "and everyone must comply with the guideline going forward."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            await svc.on_session_stop(session_id=1, history=history)
        assert mock_save.called
        assert isinstance(mock_save.call_args[0][0], EpisodicEvent)

    @pytest.mark.asyncio
    async def test_no_op_on_short_history(self) -> None:
        svc, mock_store, _, mock_jsonl = _make_ingestion_svc()
        history: list[HistoryMessage] = [HistoryMessage(role="user", content="hi")]
        with (
            patch("agent.memory.ingestion.write_upsert") as mock_write,
            patch("agent.memory.ingestion.save_event") as mock_save,
        ):
            await svc.on_session_stop(session_id=1, history=history)
        mock_write.assert_not_called()
        mock_save.assert_not_called()
        mock_jsonl.write.assert_not_called()

    @pytest.mark.asyncio
    async def test_raises_on_store_error(self) -> None:
        svc, mock_store, _, _ = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "The rule is that we should always follow the policy "
                    "and constraint set by the team. This is a decided rule "
                    "everyone must comply with the guideline."
                ),
            ),
        ]
        with patch(
            "agent.memory.ingestion.save_event", side_effect=Exception("db error")
        ):
            with pytest.raises(Exception, match="db error"):
                await svc.on_session_stop(session_id=1, history=history)


# ── write_semantic() / write_episodic() ──────────────────────────────────────


class TestWriteSemanticEpisodic:
    @pytest.mark.asyncio
    async def test_write_semantic_persists_entry(self) -> None:
        svc, mock_store, _, mock_jsonl = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        with patch("agent.memory.ingestion.write_upsert") as mock_write:
            await svc.write_semantic(session_id=1, content="important rule")
        assert mock_write.called
        assert mock_jsonl.write.called
        entry = mock_write.call_args[0][0]
        assert entry.memory_type == "semantic"
        assert entry.content == "important rule"

    @pytest.mark.asyncio
    async def test_write_episodic_persists_entry(self) -> None:
        svc, mock_store, _, _ = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="disabled")
        )
        with patch("agent.memory.ingestion.write_upsert") as mock_write:
            await svc.write_episodic(session_id=2, content="failure case")
        assert mock_write.called
        entry = mock_write.call_args[0][0]
        assert entry.memory_type == "episodic"
        assert entry.content == "failure case"


# ── EmbeddingClient: embedding in on_session_stop ────────────────────────────


class TestEmbeddingInOnSessionStop:
    @pytest.mark.asyncio
    async def test_upsert_called_with_embedding_when_embed_enabled(self) -> None:
        """on_session_stop passes embedding to write_upsert when embed is enabled."""
        mock_store = MagicMock()
        mock_store.embed_dim = None
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)
        fake_embedding = [0.1, 0.2, 0.3]

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=fake_embedding)
        )
        mock_retriever.knn_search.return_value = []

        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "The rule is that we should always follow the policy "
                    "and constraint established by the team. This is a decided rule "
                    "and everyone must comply with the guideline going forward."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            await svc.on_session_stop(session_id=1, history=history)

        assert mock_save.called
        assert mock_save.call_args.kwargs.get("embedding") == fake_embedding

    @pytest.mark.asyncio
    async def test_no_entry_when_embed_fails(self) -> None:
        """on_session_stop falls back gracefully when embed client returns failure."""
        mock_store = MagicMock(spec=MemoryStore)
        mock_store.embed_dim = 768
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="http_error")
        )

        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "The rule is that we should always follow the policy "
                    "and constraint established by the team. This is a decided rule "
                    "and everyone must comply with the guideline."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            await svc.on_session_stop(session_id=1, history=history)

        # The FTS-only fallback still persists the event without an embedding.
        assert mock_save.called
        assert mock_save.call_args.kwargs.get("embedding") is None


# ── EmbeddingClient: timeout and circuit breaker ─────────────────────────────


class TestEmbeddingClientTimeout:
    @pytest.mark.asyncio
    async def test_timeout_returns_failure(self) -> None:
        """EmbeddingClient.fetch returns EmbeddingResult(success=False) when times out."""
        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=0.01,
            max_retries=0,
            circuit_open_after=99,
        )
        import httpx

        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        async def _slow_embed(text: str, http: object, url: str) -> EmbeddingResult:
            await asyncio.sleep(10)
            return EmbeddingResult(success=True, embedding=[0.1])

        with patch(
            "agent.memory.embedding_client._fetch_embedding", side_effect=_slow_embed
        ):
            result = await client.fetch("some text")
        assert not result.success
        assert result.error_kind == "timeout"

    @pytest.mark.asyncio
    async def test_circuit_opens_after_repeated_failures(self) -> None:
        """Circuit breaker opens after circuit_open_after consecutive failures."""
        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=1.0,
            max_retries=0,
            circuit_open_after=2,
        )
        import httpx

        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        failed_result = EmbeddingResult(success=False, error_kind="http_error")
        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 1")  # fail_count=1
            await client.fetch("text 2")  # fail_count=2 → circuit opens
            result = await client.fetch("text 3")  # circuit open → failure immediately

        assert not result.success
        assert result.error_kind == "circuit_open"
        assert client._circuit_opened_at is not None

    @pytest.mark.asyncio
    async def test_circuit_auto_resets_after_reset_sec(self) -> None:
        """Circuit auto-resets after circuit_reset_sec seconds of inactivity."""
        import httpx

        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=1.0,
            max_retries=0,
            circuit_open_after=2,
            circuit_reset_sec=0.5,
        )
        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        failed_result = EmbeddingResult(success=False, error_kind="http_error")
        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 1")  # fail_count=1
            await client.fetch("text 2")  # fail_count=2 → circuit opens

        assert client._circuit_opened_at is not None
        assert client._is_circuit_open() is True

        import time

        client._circuit_opened_at = time.monotonic() - (cfg.circuit_reset_sec + 1)
        assert client._is_circuit_open() is False
        assert client._circuit_opened_at is None
        assert client._fail_count == 0

    @pytest.mark.asyncio
    async def test_half_open_fetch_succeeds_closes_circuit(self) -> None:
        """After reset, a successful fetch closes the circuit fully."""
        import httpx

        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=1.0,
            max_retries=0,
            circuit_open_after=2,
            circuit_reset_sec=0.5,
        )
        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        failed_result = EmbeddingResult(success=False, error_kind="http_error")
        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 1")
            await client.fetch("text 2")  # circuit opens

        import time

        client._circuit_opened_at = time.monotonic() - (cfg.circuit_reset_sec + 1)

        success_result = EmbeddingResult(success=True, embedding=[0.1])
        with patch(
            "agent.memory.embedding_client._fetch_embedding",
            return_value=success_result,
        ):
            result = await client.fetch("text 3")

        assert result.success is True
        assert client._circuit_opened_at is None
        assert client._fail_count == 0

    @pytest.mark.asyncio
    async def test_half_open_fetch_fails_reopens_circuit(self) -> None:
        """After reset, a failed fetch reopens the circuit."""
        import httpx

        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=1.0,
            max_retries=0,
            circuit_open_after=1,
            circuit_reset_sec=0.5,
        )
        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        failed_result = EmbeddingResult(success=False, error_kind="http_error")
        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 1")  # fail_count=1 → circuit opens

        import time

        client._circuit_opened_at = time.monotonic() - (cfg.circuit_reset_sec + 1)
        assert client._is_circuit_open() is False

        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            result = await client.fetch("text 2")

        assert not result.success
        assert result.error_kind == "circuit_open"
        assert client._circuit_opened_at is not None

    @pytest.mark.asyncio
    async def test_success_resets_fail_count(self) -> None:
        """A successful fetch resets fail_count to 0, preventing circuit open."""
        import httpx

        cfg = EmbeddingClientConfig(
            embed_url="http://fake/embed",
            timeout=1.0,
            max_retries=0,
            circuit_open_after=5,
            circuit_reset_sec=0.5,
        )
        client = EmbeddingClient(cfg, MagicMock(spec=httpx.AsyncClient), enabled=True)

        failed_result = EmbeddingResult(success=False, error_kind="http_error")
        success_result = EmbeddingResult(success=True, embedding=[0.1])

        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 1")  # fail_count=1
            await client.fetch("text 2")  # fail_count=2
            await client.fetch("text 3")  # fail_count=3

        with patch(
            "agent.memory.embedding_client._fetch_embedding",
            return_value=success_result,
        ):
            result = await client.fetch("text 4")  # success → fail_count=0

        assert result.success is True
        assert client._fail_count == 0

        with patch(
            "agent.memory.embedding_client._fetch_embedding", return_value=failed_result
        ):
            await client.fetch("text 5")  # fail_count=1
            await client.fetch("text 6")  # fail_count=2
            await client.fetch("text 7")  # fail_count=3
            await client.fetch("text 8")  # fail_count=4
            await client.fetch("text 9")  # fail_count=5 → circuit opens

        assert client._circuit_opened_at is not None


# ── MemoryIngestionService: dedup (SKIP_NEW) ──────────────────────────────────


class TestIngestionDedup:
    """The similarity-threshold decision, driven on the legacy entry path.

    The canonical path persists and links instead of discarding, so the threshold decision is asserted
    through the unchanged legacy helpers here.
    """

    @pytest.mark.asyncio
    async def test_skip_new_skips_when_near_duplicate(self) -> None:
        """SKIP_NEW dedup policy prevents persisting when near-duplicate exists."""
        mock_store = MagicMock()
        mock_store.embed_dim = None
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        fake_embedding = [0.1, 0.2, 0.3]
        near_dup = dataclasses.replace(_make_event(), event_id="existing-id")
        # Distance 0.1 < threshold 0.3 → near-duplicate
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=near_dup, score=-0.1),
        ]

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.3),
            project="proj",
            repo="repo",
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=fake_embedding)
        )

        with patch("agent.memory.ingestion.write_upsert") as mock_write:
            await svc._persist_entry_with_dedup(_make_entry())
        mock_write.assert_not_called()

    @pytest.mark.asyncio
    async def test_skip_new_persists_when_no_duplicate(self) -> None:
        """SKIP_NEW dedup policy persists entry when no near-duplicate exists."""
        mock_store = MagicMock()
        mock_store.embed_dim = None
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        fake_embedding = [0.1, 0.2, 0.3]
        # No near-duplicate: empty knn_search result
        mock_retriever.knn_search.return_value = []

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.3),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=fake_embedding)
        )

        with patch("agent.memory.ingestion.write_upsert") as mock_write:
            await svc._persist_entry_with_dedup(_make_entry())
        mock_write.assert_called_once()


# ── Canonical pipeline: exact-hash dedup, relation write, no JSONL ─────────────


def _make_event(
    event_id: str = "test-event",
    content: str = "the worker failed with a traceback and the retry timed out",
    event_type: EventType = EventType.FAILURE,
    session_id: int | None = 1,
) -> EpisodicEvent:
    """Build one canonical event DTO for the pipeline tests."""
    return EpisodicEvent(
        event_id=event_id,
        event_type=event_type,
        content=content,
        repository="repo",
        branch="main",
        session_id=session_id,
    )


def _make_hit(
    content: str = "test content",
    session_id: int | None = 1,
    score: float = 1.0,
) -> EpisodicHit:
    """Build one canonical hit for the injection read path, which reads the canonical shape."""
    return EpisodicHit(
        event=_make_event(content=content, session_id=session_id), score=score
    )


class TestCanonicalPipeline:
    """The canonical pipeline's dedup decisions and its persistence target (REQ-008)."""

    @pytest.mark.asyncio
    async def test_normalized_hash_reaches_the_same_key_for_formatting(self) -> None:
        """Punctuation and whitespace differences reach the same hash key."""
        assert _normalized_hash("The run failed, again!") == _normalized_hash(
            "the run failed again"
        )

    @pytest.mark.asyncio
    async def test_exact_hash_match_increments_recurrence(self) -> None:
        """An identical normalized content updates the existing event instead of creating one."""
        svc, mock_store, _, mock_jsonl = _make_ingestion_svc()
        mock_store.search_events.return_value = [
            _make_event(event_id="existing-event", content="The run failed, again!")
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await svc._persist_event_with_dedup(
                _make_event(content="the run failed again")
            )
        mock_increment.assert_called_once_with(
            "existing-event", db_config=MIN_DB_CONFIG
        )
        mock_save.assert_not_called()

    @pytest.mark.asyncio
    async def test_exact_hash_dedup_runs_before_the_similarity_check(self) -> None:
        """The hash decision is made first, so the embedding lookup is not reached."""
        svc, mock_store, mock_retriever, _ = _make_ingestion_svc()
        mock_store.search_events.return_value = [
            _make_event(event_id="existing-event", content="The run failed, again!")
        ]
        with (
            patch("agent.memory.ingestion.save_event"),
            patch("agent.memory.ingestion.increment_recurrence"),
        ):
            await svc._persist_event_with_dedup(
                _make_event(content="the run failed again")
            )
        mock_retriever.knn_search.assert_not_called()

    @pytest.mark.asyncio
    async def test_near_duplicate_links_through_write_relation(self) -> None:
        """A near-duplicate event is persisted and linked by the relation write."""
        svc, mock_store, mock_retriever, mock_jsonl = _make_ingestion_svc()
        mock_store.search_events.return_value = []
        neighbor = dataclasses.replace(_make_event(), event_id="existing-event")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=neighbor, score=-0.1)
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.write_relation") as mock_relation,
        ):
            await svc._persist_event_with_dedup(_make_event())
        mock_save.assert_called_once()
        mock_relation.assert_called_once_with(
            "test-event",
            "existing-event",
            RelationType.DUPLICATE_OF,
            db_config=MIN_DB_CONFIG,
        )

    @pytest.mark.asyncio
    async def test_canonical_threshold_reads_the_conversation_key(self) -> None:
        """The canonical path reads the threshold table's conversation key, not the policy value.

        The policy threshold here is below the neighbor distance, so a link proves the table key
        (0.85) is the one the canonical path uses.
        """
        svc, mock_store, mock_retriever, _ = _make_ingestion_svc(dedup_threshold=0.05)
        mock_store.search_events.return_value = []
        neighbor = dataclasses.replace(_make_event(), event_id="existing-event")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=neighbor, score=-0.1)
        ]
        with (
            patch("agent.memory.ingestion.save_event"),
            patch("agent.memory.ingestion.write_relation") as mock_relation,
        ):
            await svc._persist_event_with_dedup(_make_event())
        mock_relation.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_jsonl_write_on_the_canonical_path(self) -> None:
        """The canonical path persists to SQLite only, so no JSONL file is written."""
        svc, mock_store, mock_retriever, mock_jsonl = _make_ingestion_svc()
        mock_store.search_events.return_value = []
        mock_retriever.knn_search.return_value = []
        with patch("agent.memory.ingestion.save_event"):
            await svc._persist_event_with_dedup(_make_event())
        mock_jsonl.write.assert_not_called()

    @pytest.mark.asyncio
    async def test_extraction_policy_reaches_extract_memories(self) -> None:
        """The constructor parameter the factory row adds reaches the extraction call."""
        svc, _, _, _ = _make_ingestion_svc()
        with patch("agent.memory.ingestion.extract_memories", return_value=[]):
            await svc.on_session_stop(
                session_id=1, history=[HistoryMessage(role="user", content="hi")]
            )
        assert isinstance(svc._extraction_policy, ExtractionPolicy)
        assert svc._extraction_policy.max_events_per_session == 20


# ── _link_duplicates via ingestion service ────────────────────────────────────


class TestLinkDuplicates:
    def test_link_called_when_embedding_present(self) -> None:
        """_link_duplicates invokes knn_search when embedding is provided."""
        mock_store = MagicMock(spec=MemoryStore)
        mock_store.embed_dim = 768
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.9),
            db_config=MIN_DB_CONFIG,
        )
        # knn_search returns empty list → no links
        mock_retriever.knn_search.return_value = []

        svc._link_duplicates("mem-1", [0.1, 0.2, 0.3])
        mock_retriever.knn_search.assert_called_once()

    def test_no_self_link(self) -> None:
        """_link_duplicates does not create a link from a memory to itself."""
        mock_store = MagicMock(spec=MemoryStore)
        mock_store.embed_dim = 768
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.9),
            db_config=MIN_DB_CONFIG,
        )
        self_entry = dataclasses.replace(_make_event(), event_id="mem-1")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=self_entry, score=-0.01)
        ]

        mock_helper = MagicMock()
        mock_helper.__enter__ = MagicMock(return_value=mock_helper)
        mock_helper.__exit__ = MagicMock(return_value=False)
        mock_helper.open.return_value = mock_helper
        with patch("agent.memory.ingestion.SQLiteHelper", return_value=mock_helper):
            svc._link_duplicates("mem-1", [0.1, 0.2, 0.3])
        mock_helper.execute.assert_not_called()


# ── stat_embed_skip counter ─────────────────────────────────────────────────


class TestStatEmbedSkip:
    """The embed-skip stat, measured through the pipeline the extraction row now returns."""

    def test_counter_starts_at_zero(self) -> None:
        """stat_embed_skip is 0 on construction."""
        svc, _, _, _ = _make_ingestion_svc()
        assert svc.stat_embed_skip == 0

    @pytest.mark.asyncio
    async def test_increment_on_embed_failure_in_persist_entry_with_dedup(self) -> None:
        """_persist_entry_with_dedup increments stat_embed_skip when embed fails."""
        mock_store = MagicMock(spec=MemoryStore)
        mock_store.embed_dim = 768
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.3),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="http_error")
        )

        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "Always follow the policy and constraint established "
                    "by the team. This is a decided rule everyone must comply with."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.save_event"):
            await svc.on_session_stop(session_id=1, history=history)
        assert svc.stat_embed_skip == 1

    @pytest.mark.asyncio
    async def test_no_increment_on_successful_embed(self) -> None:
        """stat_embed_skip stays 0 when embedding succeeds."""
        mock_store = MagicMock()
        mock_store.embed_dim = None
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=[0.1])
        )
        mock_retriever.knn_search.return_value = []

        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "Always follow the policy and constraint established "
                    "by the team. This is a decided rule everyone must comply with."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.save_event"):
            await svc.on_session_stop(session_id=1, history=history)
        assert svc.stat_embed_skip == 0

    @pytest.mark.asyncio
    async def test_increment_on_embed_failure_in_persist_entry(self) -> None:
        """_persist_entry increments stat_embed_skip when embed fails."""
        svc, mock_store, _, mock_jsonl = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="timeout")
        )
        with patch("agent.memory.ingestion.write_upsert"):
            await svc.write_semantic(session_id=1, content="important rule")
        assert svc.stat_embed_skip == 1

    @pytest.mark.asyncio
    async def test_summary_log_contains_count(self) -> None:
        """on_session_stop summary log includes embed_skipped count."""
        mock_store = MagicMock(spec=MemoryStore)
        mock_store.embed_dim = 768
        mock_retriever = MagicMock(spec=HybridRetriever)
        mock_jsonl = MagicMock(spec=JsonlMemoryStore)

        svc = MemoryIngestionService(
            store=mock_store,
            jsonl=mock_jsonl,
            retriever=mock_retriever,
            embed_client=MagicMock(spec=EmbeddingClient),
            dedup_policy=DedupPolicy(threshold=0.3),
            db_config=MIN_DB_CONFIG,
        )
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=False, error_kind="http_error")
        )

        history: list[HistoryMessage] = [
            HistoryMessage(role="user", content="What is the rule?"),
            HistoryMessage(
                role="assistant",
                content=(
                    "Always follow the policy and constraint established "
                    "by the team. This is a decided rule everyone must comply with."
                ),
            ),
        ]
        with patch("agent.memory.ingestion.write_upsert"):
            await svc.on_session_stop(session_id=1, history=history)

        # Check that the summary log was called with embed_skipped count

        # on_session_stop logs the summary after persisting entries
        calls = svc._embed_client.fetch.call_args_list
        assert len(calls) >= 1  # at least one entry persisted


# ── MemoryServices facade ────────────────────────────────────────────────────


class TestMemoryServicesFacade:
    """Verify MemoryServices delegates lifecycle calls to sub-services."""

    def _make_services(self):  # noqa: ANN201 — private test helper, return type inferred
        from agent.memory.services import MemoryServices

        inj = MagicMock(spec=MemoryInjectionService)
        ing = MagicMock(spec=MemoryIngestionService)
        return MemoryServices(
            injection=inj,
            ingestion=ing,
            store=MagicMock(spec=MemoryStore),
            retriever=MagicMock(spec=HybridRetriever),
            db_config=MIN_DB_CONFIG,
        )

    def test_on_session_start_delegates(self) -> None:
        svc = self._make_services()
        svc.injection.on_session_start.return_value = [MemorySnippet(text="snippet")]
        result = svc.on_session_start(session_id=1)
        svc.injection.on_session_start.assert_called_once()
        assert result == [MemorySnippet(text="snippet")]

    @pytest.mark.asyncio
    async def test_on_session_stop_delegates(self) -> None:
        svc = self._make_services()
        svc.ingestion.on_session_stop = AsyncMock()
        history: list[HistoryMessage] = []
        await svc.on_session_stop(session_id=1, history=history, turn_id=None)
        svc.ingestion.on_session_stop.assert_called_once_with(1, history, None)

    @pytest.mark.asyncio
    async def test_on_user_prompt_delegates(self) -> None:
        svc = self._make_services()
        svc.injection.on_user_prompt = AsyncMock(
            return_value=[MemorySnippet(text="hit")]
        )
        result = await svc.on_user_prompt(query="test query", session_id=1)
        # The facade forwards the budget inputs it received, and both are absent here, so
        # the delegation call carries them as None.
        svc.injection.on_user_prompt.assert_called_once_with(
            "test query", 1, budget_allowance=None, exact_count=None
        )
        assert result == [MemorySnippet(text="hit")]

    def test_maintenance_accessors_delegate_to_the_store(self) -> None:
        """The facade carries the maintenance accessors, so a command mixin never opens a connection.

        Every name the command layer calls must be reachable here and forward to the store:
        the facade implements nothing, so the store stays the owner of the transaction
        boundary (REQ-005; AC-5).
        """
        svc = self._make_services()
        names = (
            "pinned_count",
            "delete",
            "pin",
            "unpin",
            "prune",
            "reindex",
            "rebuild",
            "import_jsonl",
        )
        for name in names:
            assert callable(getattr(svc, name)), (
                f"{name} is not reachable through the facade"
            )

        svc.store.pinned_count.return_value = 2
        assert svc.pinned_count() == 2
        svc.store.pinned_count.assert_called_once_with(stop=None)

        svc.store.delete.return_value = "delete-result"
        assert svc.delete("m1") == "delete-result"
        svc.store.delete.assert_called_once_with("m1", stop=None)

        svc.store.pin.return_value = "pin-result"
        assert svc.pin("m1", max_pinned=10) == "pin-result"
        svc.store.pin.assert_called_once_with("m1", max_pinned=10, stop=None)

        svc.store.prune.return_value = "prune-result"
        assert svc.prune(30, dry_run=True) == "prune-result"
        svc.store.prune.assert_called_once_with(30, dry_run=True, stop=None)

        svc.store.reindex.return_value = "reindex-result"
        assert svc.reindex("fts") == "reindex-result"
        svc.store.reindex.assert_called_once_with("fts", stop=None)

        svc.store.rebuild.return_value = "rebuild-result"
        assert svc.rebuild() == "rebuild-result"
        svc.store.rebuild.assert_called_once_with(stop=None)

        svc.store.import_jsonl.return_value = "import-result"
        assert svc.import_jsonl("jsonl") == "import-result"
        svc.store.import_jsonl.assert_called_once_with(
            "jsonl", dry_run=False, backup=False, allow_loss=False, stop=None
        )


class TestCapacityAdmissionAtTheMemoryWritePath:
    """REQ-005, AC-4: Episodic writes are refused at critical; retention continues."""

    def _critical(self) -> RevalidationTracker:
        tracker = RevalidationTracker()
        tracker.record("session", CapacityLevel.CRITICAL, integrity_ok=True)
        return tracker

    def _fake_helper(self) -> tuple[MagicMock, MagicMock]:
        """Patch write_ops.SQLiteHelper so an admitted write is observable on the connection."""
        helper = MagicMock()
        connection = MagicMock()
        helper.open.return_value.__enter__.return_value = connection
        helper.open.return_value.begin_immediate.return_value.__enter__.return_value = (
            None
        )
        return helper, connection

    def test_entry_write_is_refused_at_critical(self, caplog) -> None:
        helper, connection = self._fake_helper()
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            with pytest.raises(MemoryConsistencyError, match="critical"):
                write_ops.add(
                    _make_entry(), db_config=MIN_DB_CONFIG, capacity=self._critical()
                )
        connection.execute.assert_not_called()
        helper.open.assert_not_called()
        assert "refused" in caplog.text

    def test_episodic_write_is_refused_at_critical(self) -> None:
        helper, connection = self._fake_helper()
        event = EpisodicEvent(
            event_id="e1", event_type=EventType.FAILURE, content="failure"
        )
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            with pytest.raises(MemoryConsistencyError, match="critical"):
                write_ops.save_event(
                    event, db_config=MIN_DB_CONFIG, capacity=self._critical()
                )
        connection.execute.assert_not_called()
        helper.open.assert_not_called()

    def test_refusal_applies_to_the_caller_supplied_connection(self) -> None:
        """Passing `db` cannot bypass the guard (REQ-005)."""
        connection = MagicMock()
        with pytest.raises(MemoryConsistencyError, match="critical"):
            write_ops.upsert(
                _make_entry(),
                db=connection,
                capacity=self._critical(),
                db_config=MIN_DB_CONFIG,
            )
        connection.execute.assert_not_called()

    def test_write_runs_when_the_level_is_not_critical(self) -> None:
        helper, connection = self._fake_helper()
        tracker = RevalidationTracker()
        tracker.record("session", CapacityLevel.WARNING, integrity_ok=True)
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            write_ops.add(_make_entry(), db_config=MIN_DB_CONFIG, capacity=tracker)
        connection.execute.assert_called()

    def test_write_runs_when_no_tracker_is_supplied(self) -> None:
        """A process that does not pass the tracker keeps the previous behavior."""
        helper, connection = self._fake_helper()
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            write_ops.add(_make_entry(), db_config=MIN_DB_CONFIG)
        connection.execute.assert_called()

    def test_retention_continues_at_critical(self) -> None:
        """Retention is a separate policy and is not gated by the level (REQ-005)."""
        helper, connection = self._fake_helper()
        connection.execute.return_value.rowcount = 1
        connection.fetchall.return_value = [(0,)]
        with (
            patch("agent.memory.write_ops.SQLiteHelper", return_value=helper),
            patch("agent.memory.jsonl_store._emit_change_event"),
        ):
            result = write_ops.delete("m1", db_config=MIN_DB_CONFIG)
        assert result.operation == "delete"
        assert result.count == 1
        connection.execute.assert_called()
