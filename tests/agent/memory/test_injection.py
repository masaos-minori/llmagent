"""tests/agent/memory/test_injection.py

Contract tests for the injection service in `agent/memory/injection.py`: the retrieval
limit comes from the policy, scores reach the snippets, and the current session is
requested from the retriever, which owns the exclusion (amem007 REQ-002, REQ-006). The
canonical event set is the whole candidate set; the turn path removes nothing from it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from agent.memory.embedding_client import EmbeddingErrorKind, EmbeddingResult
from agent.memory.enums import EventType, ResolutionState
from agent.memory.injection import (
    InjectionPolicy,
    MemoryInjectionService,
)
from agent.memory.models import EpisodicEvent, EpisodicHit, MemorySnippet
from agent.memory.snippet_filter import PAST_OBSERVATION_LABEL

pytestmark = pytest.mark.contract


def _labelled(summary: str) -> str:
    """The snippet text the injected path produces for one summary."""
    return f"{PAST_OBSERVATION_LABEL} [unknown work_result unknown] {summary}"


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


class TestStageAtTheCallSite:
    """The service returns the canonical event set, with the current session excluded."""

    async def test_scores_reach_the_snippets_the_stage_ranks_on(self) -> None:
        snippets = await _service([_hit("e1", "episodic", 0.75)]).on_user_prompt(
            "question", 7
        )

        assert snippets[0].score == 0.75

    async def test_the_entry_count_cap_still_applies(self) -> None:
        """The entry-count cap is the retrieval limit the policy carries."""
        policy = InjectionPolicy(max_episodic=3)
        hits = [
            _hit("e1", "e1", 0.9),
            _hit("e2", "e2", 0.7),
            _hit("e3", "e3", 0.5),
        ]
        retriever = _retriever(hits)
        limits: list[int] = []

        def _count_limit(
            query: object, embedding: object = None, **kwargs: Any
        ) -> object:
            limits.append(kwargs["limit"])
            return hits

        retriever.search.side_effect = _count_limit
        service = MemoryInjectionService(policy, retriever, _embed_client())
        snippets = await service.on_user_prompt("question", 7)

        assert limits == [3]
        assert len(snippets) == 3

    async def test_the_current_session_is_requested_from_the_retriever(self) -> None:
        """Injection forwards the id; the retriever owns the exclusion (before the cap)."""
        hits = [
            _hit("e1", "kept", 0.9, 8),
            _hit("e2", "current", 0.2, 7),
        ]
        retriever = _retriever(hits)
        service = MemoryInjectionService(InjectionPolicy(), retriever, _embed_client())
        snippets = await service.on_user_prompt("question", 7)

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


async def test_embedding_endpoint_receives_the_masked_query() -> None:
    retriever = MagicMock()
    retriever.search.return_value = []
    embed = MagicMock()
    embed.fetch = AsyncMock(
        return_value=EmbeddingResult(
            success=False, error_kind=EmbeddingErrorKind.DISABLED
        )
    )
    svc = MemoryInjectionService(
        policy=InjectionPolicy(), retriever=retriever, embed_client=embed
    )

    await svc.on_user_prompt("why is password=hunter2 rejected", session_id=1)

    embed.fetch.assert_awaited_once_with("why is password=***MASKED*** rejected")
    assert retriever.search.call_args.args[0] == "why is password=hunter2 rejected"


def test_the_injected_text_comes_from_the_content() -> None:
    event = EpisodicEvent(
        event_id="h1",
        event_type=EventType.WORK_RESULT,
        content="## Summary\nRetention now keeps resumed sessions.",
        summary="## Summary",
    )
    svc = MemoryInjectionService(
        policy=InjectionPolicy(), retriever=MagicMock(), embed_client=MagicMock()
    )

    snippets = svc._build_snippets_from_hits([EpisodicHit(event=event, score=1.0)])

    assert "resumed sessions" in snippets[0].text


async def test_the_repository_identities_reach_the_search() -> None:
    retriever = _retriever([])
    svc = MemoryInjectionService(
        policy=InjectionPolicy(),
        retriever=retriever,
        embed_client=_embed_client(),
        repo="remote:h/a",
        extra_repos=("path:/a", ""),
    )

    await svc.on_user_prompt("query", session_id=1)

    called = retriever.search.call_args.kwargs
    assert (called["repo"], called["extra_repos"]) == ("remote:h/a", ("path:/a", ""))


@pytest.mark.parametrize(
    ("entities", "role"),
    [
        (["srcroleuser"], "user"),
        (["SECRET", "srcroleassistant"], "assistant"),
        ([], "unknown"),
    ],
    ids=["user", "assistant", "row-without-token"],
)
async def test_snippet_states_date_type_and_role(
    entities: list[str], role: str
) -> None:
    event = replace(
        _event("e1", "note"), entities=entities, event_time="2026-01-02T03:04:05Z"
    )
    service = MemoryInjectionService(
        policy=InjectionPolicy(),
        retriever=_retriever([EpisodicHit(event=event, score=1.0)]),
        embed_client=_embed_client(),
    )

    snippets = await service.on_user_prompt("query", session_id=1)

    assert snippets[0].text == (
        f"{PAST_OBSERVATION_LABEL} [2026-01-02 work_result {role}] note"
    )


@pytest.mark.parametrize(
    ("event_type", "resolution", "expected"),
    [
        (EventType.FAILURE, ResolutionState.UNRESOLVED, " unresolved]"),
        (EventType.FAILURE, ResolutionState.RESOLVED, " resolved]"),
        (EventType.FAILURE, ResolutionState.VERIFIED, " resolved]"),
        (EventType.WORK_RESULT, ResolutionState.RESOLVED, " unknown]"),
    ],
)
def test_only_a_recalled_failure_shows_its_state(
    event_type: EventType, resolution: ResolutionState, expected: str
) -> None:
    event = EpisodicEvent(
        event_id="h1",
        event_type=event_type,
        resolution_state=resolution,
        content="the worker exited",
    )
    svc = _service([])

    snippets = svc._build_snippets_from_hits([EpisodicHit(event=event, score=1.0)])

    assert f"{expected} the worker exited" in snippets[0].text


async def test_the_query_is_cut_after_masking() -> None:
    embed_client = _embed_client()
    svc = MemoryInjectionService(
        policy=InjectionPolicy(embed_query_max_chars=10),
        retriever=_retriever([]),
        embed_client=embed_client,
    )

    await svc.on_user_prompt("x" * 25, session_id=1)

    embed_client.fetch.assert_awaited_once_with("x" * 10)
