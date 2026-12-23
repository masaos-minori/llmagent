"""tests/agent/memory/test_injection.py

Contract tests for the memory reduction stage in `agent/memory/injection.py`
(amem007 REQ-002, REQ-006 / AC-2): the stage trims lowest score first within the
allowance, keeps the entry-count cap as the retrieval limit, and performs no trimming
when no exact count is available. After amem008 the canonical event set is the stage's
candidate set, so there is no semantic group to keep intact.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from unittest.mock import AsyncMock, MagicMock

import pytest
from agent.memory.embedding_client import EmbeddingResult
from agent.memory.enums import EventType
from agent.memory.exceptions import InjectionValidationError
from agent.memory.injection import (
    InjectionPolicy,
    MemoryInjectionService,
    trim_to_budget,
)
from agent.memory.models import EpisodicEvent, EpisodicHit, MemorySnippet
from agent.memory.services import MemoryServices
from agent.memory.snippet_filter import PAST_OBSERVATION_LABEL

pytestmark = pytest.mark.contract

# Length-based count stub: the stage decides on the count the caller gives it, so the test
# supplies one instead of a tokenizer endpoint.
COUNT: Callable[[str], int] = len


def _labelled(summary: str) -> str:
    """The snippet text the injected path produces for one summary."""
    return f"{PAST_OBSERVATION_LABEL} {summary}"


# Provenance session other than the current one, so the exclusion rule keeps the prepared
# hits and the stage is the only thing that can remove them.
OTHER_SESSION = 8


def _event(
    event_id: str, summary: str, session_id: int | None = OTHER_SESSION
) -> EpisodicEvent:
    """One canonical event with the fields the stage reads."""
    return EpisodicEvent(
        event_id=event_id,
        event_type=EventType.WORK_RESULT,
        content=summary,
        summary=summary,
        session_id=session_id,
    )


def _hit(
    event_id: str, summary: str, score: float, session_id: int | None = OTHER_SESSION
) -> EpisodicHit:
    """One ranked retrieval result."""
    return EpisodicHit(event=_event(event_id, summary, session_id), score=score)


def _snippet(text: str, score: float) -> MemorySnippet:
    """One snippet as the stage receives it, carrying the score the retrieval gave it."""
    return MemorySnippet(text=text, score=score)


def _retriever(hits: list[EpisodicHit]) -> MagicMock:
    """A retriever that returns the prepared hits for the canonical retrieval."""
    retriever = MagicMock()

    def _search(query, embedding=None, **kwargs):
        # Like the real retriever, the exclusion is applied by the search itself.
        session_id = kwargs.get("session_id")
        if session_id is None:
            return hits
        return [h for h in hits if h.event.session_id != session_id]

    retriever.search.side_effect = _search
    return retriever


def _embed_client() -> MagicMock:
    """An embed client that reports no embedding, so the prepared hits are the retrieved set."""
    client = MagicMock()
    client.fetch = AsyncMock(
        return_value=EmbeddingResult(success=False, embedding=None)
    )
    return client


def _service(hits: list[EpisodicHit]) -> MemoryInjectionService:
    return MemoryInjectionService(InjectionPolicy(), _retriever(hits), _embed_client())


class TestTrimToBudget:
    """The stage's decision: lowest score first, within the allowance."""

    def test_the_lowest_scoring_entry_is_trimmed_first(self) -> None:
        snippets = [
            _snippet("x" * 60, 0.9),
            _snippet("x" * 40, 0.5),
            _snippet("x" * 30, 0.1),
        ]
        result = trim_to_budget(snippets, 100, exact_count=COUNT)

        assert result.trimmed_count == 1
        assert [snippet.score for snippet in result.snippets] == [0.9, 0.5]

    def test_the_kept_set_stays_in_score_order(self) -> None:
        snippets = [
            _snippet("x" * 60, 0.9),
            _snippet("x" * 40, 0.5),
            _snippet("x" * 30, 0.1),
        ]
        result = trim_to_budget(snippets, 60, exact_count=COUNT)

        assert [snippet.text for snippet in result.snippets] == ["x" * 60]
        assert result.trimmed_count == 2

    def test_equal_scores_trim_deterministically(self) -> None:
        """Ties resolve to the input order, so the same input always trims the same entry."""
        snippets = [_snippet("x" * 40, 0.5), _snippet("y" * 40, 0.5)]
        first = trim_to_budget(snippets, 40, exact_count=COUNT)
        second = trim_to_budget(snippets, 40, exact_count=COUNT)

        assert first.trimmed_count == second.trimmed_count == 1
        assert first.snippets == second.snippets
        assert first.snippets[0].text == "y" * 40

    def test_no_trimming_without_an_allowance(self) -> None:
        result = trim_to_budget([_snippet("text", 0.4)], None, exact_count=COUNT)

        assert result.trimmed_count == 0
        assert len(result.snippets) == 1

    def test_no_trimming_without_an_exact_count(self) -> None:
        """The stage never decides on an estimate, so an absent count means no decision."""
        result = trim_to_budget([_snippet("text", 0.4)], 1, exact_count=None)

        assert result.trimmed_count == 0
        assert len(result.snippets) == 1

    def test_a_negative_allowance_is_refused(self) -> None:
        """A negative allowance cannot describe a budget, so it is an error, not a trim of everything."""
        with pytest.raises(InjectionValidationError):
            trim_to_budget([_snippet("text", 0.4)], -1, exact_count=COUNT)

    def test_the_result_reports_an_aggregate_count(self) -> None:
        result = trim_to_budget([_snippet("text", 0.4)], 10, exact_count=COUNT)

        assert {field.name for field in dataclasses.fields(result)} == {
            "snippets",
            "trimmed_count",
        }
        assert isinstance(result.trimmed_count, int)


class TestStageAtTheCallSite:
    """The stage runs on the canonical event set, after the current session is excluded."""

    async def test_the_canonical_set_is_trimmed_by_score(self) -> None:
        hits = [
            _hit("e1", "episodic high", 0.9),
            _hit("e2", "episodic low", 0.2),
        ]
        # The allowance holds exactly the highest-scoring snippet.
        allowance = len(_labelled("episodic high"))
        snippets = await _service(hits).on_user_prompt(
            "question", 7, budget_allowance=allowance, exact_count=COUNT
        )

        assert [snippet.text for snippet in snippets] == [_labelled("episodic high")]

    async def test_scores_reach_the_snippets_the_stage_ranks_on(self) -> None:
        snippets = await _service([_hit("e1", "episodic", 0.75)]).on_user_prompt(
            "question", 7
        )

        assert snippets[0].score == 0.75

    async def test_the_entry_count_cap_still_applies(self) -> None:
        """The allowance is a budget cap, not the entry-count cap: both inputs are used.

        On the canonical shape the entry-count cap is the retrieval limit the policy carries.
        """
        policy = InjectionPolicy(max_episodic=3)
        hits = [
            _hit("e1", "e1", 0.9),
            _hit("e2", "e2", 0.7),
            _hit("e3", "e3", 0.5),
        ]
        retriever = _retriever(hits)
        limits: list[int] = []
        retriever.search.side_effect = lambda query, embedding=None, **kwargs: (
            limits.append(kwargs["limit"]) or hits
        )
        service = MemoryInjectionService(policy, retriever, _embed_client())
        # An allowance no snippet can satisfy, so the stage removes every hit it was given.
        snippets = await service.on_user_prompt(
            "question", 7, budget_allowance=1, exact_count=COUNT
        )

        assert limits == [3]
        assert len(snippets) == 0

    async def test_no_trimming_when_no_allowance_is_passed(self) -> None:
        hits = [_hit("e1", "a", 0.9), _hit("e2", "b", 0.2)]
        snippets = await _service(hits).on_user_prompt("question", 7)

        assert len(snippets) == 2

    async def test_the_current_session_is_requested_from_the_retriever(self) -> None:
        """Injection forwards the id; the retriever owns the exclusion (before the cap)."""
        hits = [
            _hit("e1", "kept", 0.9, 8),
            _hit("e2", "current", 0.2, 7),
        ]
        retriever = _retriever(hits)
        service = MemoryInjectionService(InjectionPolicy(), retriever, _embed_client())
        snippets = await service.on_user_prompt(
            "question", 7, budget_allowance=len(_labelled("kept")), exact_count=COUNT
        )

        assert retriever.search.call_args.kwargs["session_id"] == 7
        assert [snippet.text for snippet in snippets] == [_labelled("kept")]

    async def test_current_session_rows_do_not_starve_the_cap(self) -> None:
        """With max_episodic=1 the best row is current-session; the other row still returns."""
        hits = [
            _hit("current", "current", 0.9, 7),
            _hit("other", "other", 0.5, 8),
        ]
        retriever = _retriever(hits)
        # Honor `limit` after the exclusion, as the real retriever does.
        base = retriever.search.side_effect
        retriever.search.side_effect = lambda query, embedding=None, **kw: base(
            query, embedding, **kw
        )[: kw["limit"]]
        service = MemoryInjectionService(
            InjectionPolicy(max_episodic=1), retriever, _embed_client()
        )
        snippets = await service.on_user_prompt("question", 7)

        assert [snippet.text for snippet in snippets] == [_labelled("other")]

    async def test_the_facade_forwards_the_budget_inputs_unchanged(self) -> None:
        injection = MagicMock()
        injection.on_user_prompt = AsyncMock(return_value=[])
        services = MemoryServices(
            injection, MagicMock(), MagicMock(), MagicMock(), db_config=MagicMock()
        )
        await services.on_user_prompt(
            "question", 7, budget_allowance=20, exact_count=COUNT
        )

        kwargs = injection.on_user_prompt.call_args.kwargs
        assert kwargs["budget_allowance"] == 20
        assert kwargs["exact_count"] is COUNT
