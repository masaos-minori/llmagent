"""
tests/test_memory_layer.py
Behavior-lock tests for memory sub-services (MemoryInjectionService,
MemoryIngestionService, EmbeddingClient).

MemoryStore and HybridRetriever are MagicMock-patched.
The ingestion tests cover the canonical pipeline: exact-hash dedup, the near-duplicate relation
write, and the recurrence increment.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.memory import write_ops
from agent.memory.embedding_client import (
    EmbeddingClient,
    EmbeddingClientConfig,
    EmbeddingErrorKind,
    EmbeddingResult,
)
from agent.memory.enums import EventType, RelationType
from agent.memory.exceptions import MemoryStorageError
from agent.memory.extract import ExtractionPolicy
from agent.memory.ingestion import (
    DedupPolicy,
    MemoryIngestionService,
    _normalized_hash,
)
from agent.memory.injection import InjectionPolicy, MemoryInjectionService
from agent.memory.models import (
    EpisodicEvent,
    EpisodicHit,
    HistoryMessage,
    MemorySnippet,
)
from agent.memory.retriever import HybridRetriever
from agent.memory.snippet_filter import PAST_OBSERVATION_LABEL
from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from tests.agent._config_test_defaults import MIN_DB_CONFIG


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


def _make_injection_svc(
    max_episodic: int = 3,
    max_snippet_length: int = 500,
) -> tuple[MemoryInjectionService, MagicMock, MagicMock]:
    mock_retriever = MagicMock(spec=HybridRetriever)
    mock_embed = MagicMock(spec=EmbeddingClient)
    svc = MemoryInjectionService(
        policy=InjectionPolicy(
            max_episodic=max_episodic,
            max_snippet_length=max_snippet_length,
        ),
        retriever=mock_retriever,
        embed_client=mock_embed,
    )
    return svc, mock_retriever, mock_embed


async def _persist_with_index(
    svc: MemoryIngestionService, event: EpisodicEvent
) -> None:
    """Persist one event the way `on_session_stop` does: with the scope's dedup index."""
    await svc._persist_event_with_dedup(event, svc._build_dedup_index("repo"))


def _make_ingestion_svc(
    dedup_threshold: float = 0.3,
) -> tuple[MemoryIngestionService, MagicMock, MagicMock]:
    mock_store = MagicMock()
    mock_store.embed_dim = None
    mock_retriever = MagicMock(spec=HybridRetriever)
    svc = MemoryIngestionService(
        store=mock_store,
        retriever=mock_retriever,
        embed_client=MagicMock(spec=EmbeddingClient),
        dedup_policy=DedupPolicy(threshold=dedup_threshold),
        db_config=MIN_DB_CONFIG,
    )
    return svc, mock_store, mock_retriever


def _disabled_embed() -> AsyncMock:
    """The embed client as a disabled client reports, so retrieval runs without a vector."""
    return AsyncMock(
        return_value=EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.DISABLED
        )
    )


# ── on_user_prompt() ─────────────────────────────────────────────────────────


class TestOnUserPrompt:
    """The injection read path consumes canonical hits and labels them as past observation."""

    @pytest.mark.asyncio
    async def test_returns_snippets_for_matching_query(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.return_value = [
            _make_hit(content="policy X"),
            _make_hit(content="fixed bug Y", score=0.8),
        ]
        mock_embed.fetch = _disabled_embed()
        snippets = await svc.on_user_prompt("some query", session_id=99)
        assert len(snippets) == 2
        assert all(s.text.startswith(PAST_OBSERVATION_LABEL) for s in snippets)

    @pytest.mark.asyncio
    async def test_redacts_pii_from_hit_snippet(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.return_value = [_make_hit(content="Call me at 555-123-4567")]
        mock_embed.fetch = _disabled_embed()
        snippets = await svc.on_user_prompt("some query", session_id=99)
        assert len(snippets) == 1
        assert "[REDACTED_PHONE]" in snippets[0].text
        assert "555-123-4567" not in snippets[0].text

    @pytest.mark.asyncio
    async def test_truncates_hit_snippet_longer_than_max_length(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc(max_snippet_length=50)
        mock_ret.search.return_value = [_make_hit(content="word " * 30)]
        mock_embed.fetch = _disabled_embed()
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
        mock_embed.fetch = _disabled_embed()
        with pytest.raises(Exception, match="db error"):
            await svc.on_user_prompt("query", session_id=99)

    @pytest.mark.asyncio
    async def test_returns_empty_when_no_matches(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.return_value = []
        mock_embed.fetch = _disabled_embed()
        assert await svc.on_user_prompt("nothing here", session_id=99) == []

    @pytest.mark.asyncio
    async def test_excludes_hits_from_the_current_session(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        hits = [
            _make_hit(content="same origin", session_id=7),
            _make_hit(content="other origin", session_id=8, score=0.9),
        ]
        # The retriever owns the exclusion, so the double honors the forwarded id.
        mock_ret.search.side_effect = lambda *args, **kwargs: [
            hit for hit in hits if hit.event.session_id != kwargs["session_id"]
        ]
        mock_embed.fetch = _disabled_embed()
        snippets = await svc.on_user_prompt("query", session_id=7)
        assert mock_ret.search.call_args.kwargs["session_id"] == 7
        texts = " ".join(s.text for s in snippets)
        assert "same origin" not in texts
        assert "other origin" in texts

    @pytest.mark.asyncio
    async def test_keeps_all_hits_when_session_id_unknown(self) -> None:
        svc, mock_ret, mock_embed = _make_injection_svc()
        mock_ret.search.return_value = [_make_hit(content="kept", session_id=7)]
        mock_embed.fetch = _disabled_embed()
        snippets = await svc.on_user_prompt("query", session_id=None)
        assert len(snippets) == 1


# ── on_session_stop() ────────────────────────────────────────────────────────


class TestOnSessionStop:
    """The session-end pipeline processes the canonical DTO the extraction row returns."""

    @pytest.mark.asyncio
    async def test_calls_extract_and_persists(self) -> None:
        svc, _, _ = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.DISABLED
            )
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
        svc, _, _ = _make_ingestion_svc()
        history: list[HistoryMessage] = [HistoryMessage(role="user", content="hi")]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            await svc.on_session_stop(session_id=1, history=history)
        mock_save.assert_not_called()

    @pytest.mark.asyncio
    async def test_raises_on_store_error(self) -> None:
        svc, _, _ = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.DISABLED
            )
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


class TestOnSessionStopSingleScan:
    """One call walks the stored events at most once and can stop at a deadline."""

    @staticmethod
    def _svc() -> tuple[MemoryIngestionService, MagicMock]:
        svc, mock_store, _ = _make_ingestion_svc()
        mock_store.iter_events.return_value = []
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.DISABLED
            )
        )
        return svc, mock_store

    @staticmethod
    async def _run(
        svc: MemoryIngestionService, events: list[EpisodicEvent], **kwargs
    ) -> bool:
        history: list[HistoryMessage] = []
        with patch(
            "agent.memory.ingestion.extract_indexed_memories",
            return_value=list(enumerate(events)),
        ):
            return await svc.on_session_stop(session_id=1, history=history, **kwargs)

    @pytest.mark.asyncio
    async def test_one_scan_for_a_batch(self) -> None:
        svc, mock_store = self._svc()
        events = [
            _make_event(event_id=f"e{i}", content=f"distinct content number {i}")
            for i in range(3)
        ]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            assert await self._run(svc, events) is True
        mock_store.iter_events.assert_called_once_with(svc._repo)
        assert mock_save.call_count == 3

    @pytest.mark.asyncio
    async def test_no_extracted_event_means_no_scan(self) -> None:
        svc, mock_store = self._svc()
        assert await self._run(svc, []) is True
        mock_store.iter_events.assert_not_called()

    @pytest.mark.asyncio
    async def test_an_intra_batch_duplicate_increments_recurrence(self) -> None:
        svc, mock_store = self._svc()
        events = [
            _make_event(event_id="first", content="the run failed again"),
            _make_event(event_id="second", content="The run failed again!"),
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await self._run(svc, events)
        mock_save.assert_called_once()
        mock_increment.assert_called_once_with("first", db_config=MIN_DB_CONFIG)
        mock_store.iter_events.assert_called_once()

    @pytest.mark.asyncio
    async def test_the_earliest_stored_match_is_incremented(self) -> None:
        svc, mock_store = self._svc()
        mock_store.iter_events.return_value = [
            _make_event(event_id="older", content="The run failed again!"),
            _make_event(event_id="newer", content="the run failed again"),
        ]
        events = [
            _make_event(event_id="a", content="the run failed again"),
            _make_event(event_id="b", content="the run failed again"),
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await self._run(svc, events)
        mock_save.assert_not_called()
        assert [c.args[0] for c in mock_increment.call_args_list] == ["older", "older"]

    @pytest.mark.asyncio
    async def test_a_spent_deadline_stops_the_remaining_events(self) -> None:
        svc, _ = self._svc()
        events = [
            _make_event(event_id=f"e{i}", content=f"distinct content number {i}")
            for i in range(3)
        ]
        answers = iter([False, True, True])
        with patch("agent.memory.ingestion.save_event") as mock_save:
            result = await self._run(svc, events, deadline_spent=lambda: next(answers))
        assert result is False
        assert mock_save.call_count == 1

    @pytest.mark.asyncio
    @pytest.mark.parametrize("deadline_spent", [None, lambda: False])
    async def test_a_full_run_returns_true(self, deadline_spent) -> None:
        svc, _ = self._svc()
        events = [_make_event(event_id="e0", content="distinct content number 0")]
        with patch("agent.memory.ingestion.save_event") as mock_save:
            result = await self._run(svc, events, deadline_spent=deadline_spent)
        assert result is True
        mock_save.assert_called_once()


# ── EmbeddingClient: embedding in on_session_stop ────────────────────────────


class TestEmbeddingInOnSessionStop:
    @pytest.mark.asyncio
    async def test_save_called_with_embedding_when_embed_enabled(self) -> None:
        """on_session_stop passes embedding to the canonical write when embed is enabled."""
        svc, _, mock_ret = _make_ingestion_svc()
        fake_embedding = [0.1, 0.2, 0.3]
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=fake_embedding)
        )
        mock_ret.knn_search.return_value = []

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
    async def test_no_embedding_when_embed_fails(self) -> None:
        """on_session_stop falls back gracefully when the embed client reports a failure."""
        svc, _, _ = _make_ingestion_svc()
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
            )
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

        failed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
        )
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

        failed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
        )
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

        failed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
        )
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

        failed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
        )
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

        failed_result = EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
        )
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


# ── Canonical pipeline: exact-hash dedup and the relation write ───────────────


class TestCanonicalPipeline:
    """The canonical pipeline's dedup decisions and its persistence target (REQ-008)."""

    @pytest.mark.asyncio
    async def test_normalized_hash_reaches_the_same_key_for_formatting(self) -> None:
        """Case, whitespace, and a trailing terminator reach the same hash key."""
        assert _normalized_hash("The  run failed again!") == _normalized_hash(
            "the run failed again"
        )
        assert _normalized_hash("The run failed, again") != _normalized_hash(
            "the run failed again"
        )

    @pytest.mark.asyncio
    async def test_exact_hash_match_increments_recurrence(self) -> None:
        """An identical normalized content updates the existing event instead of creating one."""
        svc, mock_store, _ = _make_ingestion_svc()
        mock_store.iter_events.return_value = [
            _make_event(event_id="existing-event", content="The run failed again!")
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await _persist_with_index(svc, _make_event(content="the run failed again"))
        mock_increment.assert_called_once_with(
            "existing-event", db_config=MIN_DB_CONFIG
        )
        mock_save.assert_not_called()

    @pytest.mark.asyncio
    async def test_exact_hash_match_beyond_a_ten_row_window(self) -> None:
        """The full-scope walk finds a duplicate that the old 10-row window would have missed."""
        svc, mock_store, _ = _make_ingestion_svc()
        candidates = [
            _make_event(event_id=f"cand-{i}", content=f"distinct content number {i}")
            for i in range(15)
        ]
        candidates[11] = _make_event(
            event_id="deep-duplicate", content="The run failed AGAIN."
        )
        mock_store.iter_events.return_value = candidates
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await _persist_with_index(svc, _make_event(content="the run failed again"))
        mock_store.iter_events.assert_called_once_with("repo")
        mock_increment.assert_called_once_with(
            "deep-duplicate", db_config=MIN_DB_CONFIG
        )
        mock_save.assert_not_called()

    def test_first_matching_candidate_wins(self) -> None:
        """Only the first matching candidate of the same type is returned."""
        svc, mock_store, _ = _make_ingestion_svc()
        event = _make_event(content="the run failed again")
        mock_store.iter_events.return_value = [
            _make_event(event_id="other", content="unrelated content here"),
            _make_event(
                event_id="other-type",
                content="the run failed again",
                event_type=EventType.RESOLUTION,
            ),
            _make_event(event_id="match-two", content="THE RUN FAILED AGAIN!"),
        ]
        found = svc._find_exact_hash_duplicate(event, svc._build_dedup_index("repo"))
        assert found is not None
        assert found.event_id == "match-two"

    @pytest.mark.asyncio
    async def test_identical_content_of_another_type_is_persisted(self) -> None:
        """A different event type is a different statement: it persists, not increments."""
        svc, mock_store, _ = _make_ingestion_svc()
        mock_store.iter_events.return_value = [
            _make_event(
                event_id="existing-failure",
                content="The run failed again!",
                event_type=EventType.FAILURE,
            )
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await _persist_with_index(
                svc,
                _make_event(
                    content="the run failed again", event_type=EventType.RESOLUTION
                ),
            )
        mock_save.assert_called_once()
        mock_increment.assert_not_called()

    @pytest.mark.asyncio
    async def test_identical_content_of_the_same_type_increments_recurrence(
        self,
    ) -> None:
        """The same statement of the same type still dedups onto the existing event."""
        svc, mock_store, _ = _make_ingestion_svc()
        mock_store.iter_events.return_value = [
            _make_event(
                event_id="existing-resolution",
                content="The run failed again!",
                event_type=EventType.RESOLUTION,
            )
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.increment_recurrence") as mock_increment,
        ):
            await _persist_with_index(
                svc,
                _make_event(
                    content="the run failed again", event_type=EventType.RESOLUTION
                ),
            )
        mock_increment.assert_called_once_with(
            "existing-resolution", db_config=MIN_DB_CONFIG
        )
        mock_save.assert_not_called()

    @pytest.mark.asyncio
    async def test_exact_hash_dedup_runs_before_the_similarity_check(self) -> None:
        """The hash decision is made first, so the embedding lookup is not reached."""
        svc, mock_store, mock_retriever = _make_ingestion_svc()
        mock_store.iter_events.return_value = [
            _make_event(event_id="existing-event", content="The run failed again!")
        ]
        with (
            patch("agent.memory.ingestion.save_event"),
            patch("agent.memory.ingestion.increment_recurrence"),
        ):
            await _persist_with_index(svc, _make_event(content="the run failed again"))
        mock_retriever.knn_search.assert_not_called()

    @pytest.mark.asyncio
    async def test_near_duplicate_links_through_write_relation(self) -> None:
        """A near-duplicate event is persisted and linked by the relation write."""
        svc, mock_store, mock_retriever = _make_ingestion_svc()
        mock_store.iter_events.return_value = []
        neighbor = dataclasses.replace(_make_event(), event_id="existing-event")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=neighbor, score=-0.1)
        ]
        with (
            patch("agent.memory.ingestion.save_event") as mock_save,
            patch("agent.memory.ingestion.write_relation") as mock_relation,
        ):
            await _persist_with_index(svc, _make_event())
        mock_save.assert_called_once()
        mock_relation.assert_called_once_with(
            "test-event",
            "existing-event",
            RelationType.DUPLICATE_OF,
            db_config=MIN_DB_CONFIG,
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("policy_threshold", "distance", "linked"),
        [
            (0.05, 0.1, False),  # policy below the distance: no link
            (0.3, 0.1, True),  # policy above the distance: link
            (0.3, 0.5, False),  # the retired table value 0.85 would have linked
        ],
    )
    async def test_canonical_threshold_reads_the_policy_value(
        self, policy_threshold: float, distance: float, linked: bool
    ) -> None:
        """The policy threshold is the only source of the near-duplicate distance bound.

        vec0 scores are negative L2 distances, so a neighbor links when its distance is below
        the policy threshold.
        """
        svc, mock_store, mock_retriever = _make_ingestion_svc(
            dedup_threshold=policy_threshold
        )
        mock_store.iter_events.return_value = []
        neighbor = dataclasses.replace(_make_event(), event_id="existing-event")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=neighbor, score=-distance)
        ]
        with (
            patch("agent.memory.ingestion.save_event"),
            patch("agent.memory.ingestion.write_relation") as mock_relation,
        ):
            await _persist_with_index(svc, _make_event())
        assert mock_relation.called is linked

    @pytest.mark.asyncio
    async def test_extraction_policy_reaches_extract_memories(self) -> None:
        """The constructor parameter the factory row adds reaches the extraction call."""
        svc, _, _ = _make_ingestion_svc()
        with patch("agent.memory.ingestion.extract_indexed_memories", return_value=[]):
            await svc.on_session_stop(
                session_id=1, history=[HistoryMessage(role="user", content="hi")]
            )
        assert isinstance(svc._extraction_policy, ExtractionPolicy)
        assert svc._extraction_policy.max_events_per_session == 20


# ── canonical duplicate links ────────────────────────────────────────────────


class TestCanonicalDuplicateLinks:
    def test_link_called_when_embedding_present(self) -> None:
        """The canonical link reads the neighbor set through the vector search."""
        svc, _, mock_retriever = _make_ingestion_svc(dedup_threshold=0.9)
        mock_retriever.knn_search.return_value = []
        svc._link_canonical_duplicates(_make_event(event_id="mem-1"), [0.1, 0.2, 0.3])
        mock_retriever.knn_search.assert_called_once()

    def test_no_self_link(self) -> None:
        """A neighbor that is the event itself is skipped, so no pair links an event to itself."""
        svc, _, mock_retriever = _make_ingestion_svc(dedup_threshold=0.9)
        self_event = dataclasses.replace(_make_event(), event_id="mem-1")
        mock_retriever.knn_search.return_value = [
            EpisodicHit(event=self_event, score=-0.01)
        ]
        with patch("agent.memory.ingestion.write_relation") as mock_relation:
            svc._link_canonical_duplicates(self_event, [0.1, 0.2, 0.3])
        mock_relation.assert_not_called()


# ── stat_embed_skip counter ─────────────────────────────────────────────────


class TestStatEmbedSkip:
    """The embed-skip stat, measured through the pipeline the extraction row returns."""

    def test_counter_starts_at_zero(self) -> None:
        """stat_embed_skip is 0 on construction."""
        svc, _, _ = _make_ingestion_svc()
        assert svc.stat_embed_skip == 0

    @pytest.mark.asyncio
    async def test_increment_on_embed_failure_in_persist_event_with_dedup(self) -> None:
        """_persist_event_with_dedup increments stat_embed_skip when embed fails."""
        svc, _, mock_retriever = _make_ingestion_svc(dedup_threshold=0.3)
        mock_retriever.knn_search.return_value = []
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
            )
        )
        with patch("agent.memory.ingestion.save_event"):
            await _persist_with_index(svc, _make_event())
        assert svc.stat_embed_skip == 1

    @pytest.mark.asyncio
    async def test_no_increment_on_successful_embed(self) -> None:
        """stat_embed_skip stays 0 when embedding succeeds."""
        svc, _, mock_retriever = _make_ingestion_svc()
        mock_retriever.knn_search.return_value = []
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(success=True, embedding=[0.1])
        )
        with patch("agent.memory.ingestion.save_event"):
            await _persist_with_index(svc, _make_event())
        assert svc.stat_embed_skip == 0

    @pytest.mark.asyncio
    async def test_increment_through_the_extraction_path(self) -> None:
        """on_session_stop counts the events whose embedding was skipped."""
        svc, _, mock_retriever = _make_ingestion_svc(dedup_threshold=0.3)
        mock_retriever.knn_search.return_value = []
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
            )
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
    async def test_summary_log_contains_count(self, caplog) -> None:
        """on_session_stop's summary log includes the embed_skipped count."""
        caplog.set_level(logging.INFO)
        svc, _, mock_retriever = _make_ingestion_svc(dedup_threshold=0.3)
        mock_retriever.knn_search.return_value = []
        svc._embed_client.fetch = AsyncMock(  # type: ignore[method-assign]
            return_value=EmbeddingResult(
                success=False, error_kind=EmbeddingErrorKind.HTTP_ERROR
            )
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
        assert "embed_skipped" in caplog.text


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
            retriever=MagicMock(spec=HybridRetriever),
            embedding_client=MagicMock(spec=EmbeddingClient),
        )

    @pytest.mark.asyncio
    async def test_on_session_stop_delegates(self) -> None:
        svc = self._make_services()
        svc.ingestion.on_session_stop = AsyncMock()
        history: list[HistoryMessage] = []
        await svc.on_session_stop(session_id=1, history=history, turn_id=None)
        svc.ingestion.on_session_stop.assert_called_once_with(
            1, history, None, None, resumed=False, on_processed=None
        )

    @pytest.mark.asyncio
    async def test_on_session_stop_forwards_the_deadline_and_returns_the_result(
        self,
    ) -> None:
        svc = self._make_services()
        svc.ingestion.on_session_stop = AsyncMock(return_value=False)
        history: list[HistoryMessage] = []

        def spent() -> bool:
            return True

        result = await svc.on_session_stop(
            session_id=1, history=history, turn_id="t", deadline_spent=spent
        )

        svc.ingestion.on_session_stop.assert_called_once_with(
            1, history, "t", spent, resumed=False, on_processed=None
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_on_user_prompt_delegates(self) -> None:
        svc = self._make_services()
        svc.injection.on_user_prompt = AsyncMock(
            return_value=[MemorySnippet(text="hit")]
        )
        result = await svc.on_user_prompt(query="test query", session_id=1)
        svc.injection.on_user_prompt.assert_called_once_with("test query", 1)
        assert result == [MemorySnippet(text="hit")]


class TestMemoryCounters:
    """`get_counters` reads the live values of the layer's components (REQ-001)."""

    @staticmethod
    def _services(*, circuit_open: bool, enabled: bool = True):  # noqa: ANN205 — private test helper
        from agent.memory.embedding_client import EmbeddingClientStatus
        from agent.memory.services import MemoryServices

        embed = MagicMock(spec=EmbeddingClient)
        embed.get_status.return_value = EmbeddingClientStatus(
            enabled=enabled,
            circuit_open=circuit_open,
        )
        retriever = MagicMock(spec=HybridRetriever)
        retriever.fts_fallback_count = 0
        ingestion = MagicMock(spec=MemoryIngestionService)
        ingestion.stat_embed_skip = 0
        services = MemoryServices(
            injection=MagicMock(spec=MemoryInjectionService),
            ingestion=ingestion,
            retriever=retriever,
            embedding_client=embed,
        )
        return services, retriever, ingestion

    def test_counts_are_read_live(self) -> None:
        services, retriever, ingestion = self._services(circuit_open=False)
        assert services.get_counters().fts_fallback_count == 0
        retriever.fts_fallback_count = 3
        ingestion.stat_embed_skip = 2

        counters = services.get_counters()

        assert counters.fts_fallback_count == 3
        assert counters.embed_skip_count == 2

    def test_mode_and_circuit_follow_the_embedding_client(self) -> None:
        healthy, _, _ = self._services(circuit_open=False)
        assert healthy.get_counters().mode == "hybrid"
        assert healthy.get_counters().circuit_open is False

        tripped, _, _ = self._services(circuit_open=True)
        assert tripped.get_counters().mode == "degraded"
        assert tripped.get_counters().circuit_open is True

        fts_only, _, _ = self._services(circuit_open=False, enabled=False)
        assert fts_only.get_counters().mode == "fts-only"

    def test_the_snapshot_is_frozen(self) -> None:
        services, _, _ = self._services(circuit_open=False)
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(services.get_counters(), "mode", "x")


class TestCapacityAdmissionAtTheMemoryWritePath:
    """REQ-005, AC-4: the canonical event write is refused at critical."""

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
        # The canonical write measures its postcondition on the connection.
        connection.fetchall.return_value = [(1,)]
        return helper, connection

    def test_event_write_is_refused_at_critical(self, caplog) -> None:
        helper, connection = self._fake_helper()
        event = _make_event()
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            with pytest.raises(MemoryStorageError, match="critical"):
                write_ops.save_event(
                    event, db_config=MIN_DB_CONFIG, capacity=self._critical()
                )
        connection.execute.assert_not_called()
        helper.open.assert_not_called()
        assert "refused" in caplog.text

    def test_write_runs_when_the_level_is_not_critical(self) -> None:
        helper, connection = self._fake_helper()
        tracker = RevalidationTracker()
        tracker.record("session", CapacityLevel.WARNING, integrity_ok=True)
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            write_ops.save_event(
                _make_event(), db_config=MIN_DB_CONFIG, capacity=tracker
            )
        connection.execute.assert_called()

    def test_write_runs_when_no_tracker_is_supplied(self) -> None:
        """A process that does not pass the tracker keeps the previous behavior."""
        helper, connection = self._fake_helper()
        with patch("agent.memory.write_ops.SQLiteHelper", return_value=helper):
            write_ops.save_event(_make_event(), db_config=MIN_DB_CONFIG)
        connection.execute.assert_called()
