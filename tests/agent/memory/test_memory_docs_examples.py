"""
tests/test_memory_docs_examples.py
Verify that documented behavior in docs/23_agent/agent_11_*.md matches actual code.

Covers: activation gate, data model schema, RRF formula, embedding disabled behavior.
"""

from __future__ import annotations

import dataclasses

import pytest
from agent.memory.embedding_client import EmbeddingClient, EmbeddingClientConfig
from agent.memory.enums import EventType, ResolutionState
from agent.memory.models import (
    CONTENT_MAX_CHARS,
    SUMMARY_MAX_CHARS,
    EpisodicEvent,
    EpisodicHit,
    MemorySnippet,
)
from agent.memory.rrf import rrf_merge
from agent.memory.types import (
    EmbeddingErrorKind,
    EmbeddingResult,
    MemoryEntry,
)

# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_entry(memory_id: str = "test-id") -> MemoryEntry:
    return MemoryEntry(
        memory_id=memory_id,
        memory_type="semantic",
        source_type="rule",
        session_id=None,
        turn_id=None,
        project="proj",
        repo="repo",
        branch="main",
        content="test content",
        summary="summary",
        tags=[],
        importance=0.5,
        pinned=False,
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )


def _make_event(event_id: str) -> EpisodicEvent:
    return EpisodicEvent(
        event_id=event_id,
        event_type=EventType.FAILURE,
        content="test content",
        repository="repo",
        branch="main",
    )


def _make_hit(event_id: str, score: float = 0.5) -> EpisodicHit:
    return EpisodicHit(event=_make_event(event_id), score=score)


# ── Data model schema verification ────────────────────────────────────────────


class TestMemoryEntrySchema:
    """Documented MemoryEntry fields match the actual dataclass."""

    def test_required_fields_present(self):
        required = {
            "memory_id",
            "memory_type",
            "source_type",
            "session_id",
            "turn_id",
            "project",
            "repo",
            "branch",
            "content",
            "summary",
        }
        field_names = {f.name for f in dataclasses.fields(MemoryEntry)}
        assert required <= field_names

    def test_optional_fields_with_defaults_present(self):
        optional = {"tags", "importance", "pinned", "created_at", "updated_at"}
        field_names = {f.name for f in dataclasses.fields(MemoryEntry)}
        assert optional <= field_names

    def test_importance_range_validated(self):
        with pytest.raises(ValueError, match="importance"):
            _make_entry().__class__(
                memory_id="x",
                memory_type="semantic",
                source_type="rule",
                session_id=None,
                turn_id=None,
                project="",
                repo="",
                branch="",
                content="c",
                summary="s",
                importance=1.5,
            )

    def test_is_frozen_dataclass(self):
        entry = _make_entry()
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            entry.content = "mutated"  # type: ignore[misc]


class TestEpisodicEventSchema:
    """Canonical EpisodicEvent fields match the canonical column set (`REQ-005`)."""

    def test_field_set_matches_canonical_columns(self):
        expected = {
            "event_id",
            "event_type",
            "resolution_state",
            "repository",
            "branch",
            "session_id",
            "turn_id",
            "tool_call_id",
            "content",
            "summary",
            "entities",
            "recurrence",
            "importance",
            "event_time",
            "created_at",
            "updated_at",
        }
        field_names = {f.name for f in dataclasses.fields(EpisodicEvent)}
        assert expected == field_names

    def test_importance_range_validated(self):
        with pytest.raises(ValueError, match="importance"):
            EpisodicEvent(
                event_id="x",
                event_type="failure",
                content="c",
                importance=1.5,
            )

    def test_enum_fields_coerce_from_strings(self):
        event = EpisodicEvent(
            event_id="x",
            event_type="review_finding",
            content="c",
            resolution_state="resolved",
        )
        assert event.event_type == EventType.REVIEW_FINDING
        assert event.resolution_state == ResolutionState.RESOLVED

    def test_unknown_enum_value_is_rejected(self):
        with pytest.raises(ValueError, match="EventType"):
            EpisodicEvent(event_id="x", event_type="semantic", content="c")

    def test_summary_and_content_use_the_length_rule(self):
        event = EpisodicEvent(
            event_id="x",
            event_type="failure",
            content="c" * 600,
            summary="s" * 200,
        )
        assert len(event.summary) == SUMMARY_MAX_CHARS + 1
        assert len(event.content) == CONTENT_MAX_CHARS + 1

    def test_no_legacy_jsonl_shape_fields(self):
        field_names = {f.name for f in dataclasses.fields(EpisodicEvent)}
        assert (
            not {"pinned", "memory_type", "source_type", "tags", "memory_links"}
            & field_names
        )

    def test_is_frozen_dataclass(self):
        event = EpisodicEvent(event_id="x", event_type="failure", content="c")
        with pytest.raises((dataclasses.FrozenInstanceError, AttributeError)):
            event.content = "mutated"

    def test_hit_shape_carries_the_canonical_dto(self):
        event = EpisodicEvent(event_id="x", event_type="failure", content="c")
        hit = EpisodicHit(event=event, score=0.5)
        assert hit.event is event
        assert hit.score == 0.5


class TestMemorySnippetSchema:
    """Documented MemorySnippet fields match the actual dataclass."""

    def test_fields_present(self):
        expected = {"text", "source", "score"}
        field_names = {f.name for f in dataclasses.fields(MemorySnippet)}
        assert expected == field_names

    def test_default_values(self):
        s = MemorySnippet(text="hello")
        assert s.source == ""
        assert s.score == 0.0

    def test_score_is_float(self):
        s = MemorySnippet(text="x", score=0.75)
        assert isinstance(s.score, float)


# ── RRF formula verification ──────────────────────────────────────────────────


class TestRrfFormula:
    """Verify documented RRF formula: rrf_score = 1.0 / (k + rank + 1), k=60."""

    def test_single_hit_score_matches_formula(self):
        # rank=0 in a single-item list → score = 1/(60 + 0 + 1) = 1/61
        hits = [_make_hit("a")]
        merged = rrf_merge([hits])
        expected = 1.0 / (60 + 0 + 1)
        assert abs(merged[0].score - expected) < 1e-9

    def test_second_rank_score_matches_formula(self):
        # rank=1 → score = 1/(60 + 1 + 1) = 1/62
        hits = [_make_hit("first"), _make_hit("second")]
        merged = rrf_merge([hits])
        second = next(h for h in merged if h.event.event_id == "second")
        expected = 1.0 / (60 + 1 + 1)
        assert abs(second.score - expected) < 1e-9

    def test_two_lists_accumulate_scores(self):
        # "shared" appears at rank 0 in both lists → score = 2 * 1/(60+0+1) = 2/61
        list1 = [_make_hit("shared")]
        list2 = [_make_hit("shared")]
        merged = rrf_merge([list1, list2])
        expected = 2.0 / (60 + 0 + 1)
        assert abs(merged[0].score - expected) < 1e-9

    def test_top_ranked_entry_has_highest_score(self):
        hits = [_make_hit("best"), _make_hit("mid"), _make_hit("last")]
        merged = rrf_merge([hits])
        scores = [h.score for h in merged]
        assert scores == sorted(scores, reverse=True)


# ── Embedding client disabled behavior ────────────────────────────────────────


class TestEmbeddingClientDisabled:
    """Verify Layer 2 gate: disabled EmbeddingClient returns DISABLED without HTTP."""

    @pytest.mark.asyncio
    async def test_disabled_returns_disabled_error_kind(self):
        client = EmbeddingClient(
            config=EmbeddingClientConfig(embed_url="http://unused"),
            http=None,
            enabled=False,
        )
        result = await client.fetch("some text")
        assert isinstance(result, EmbeddingResult)
        assert result.success is False
        assert result.error_kind == EmbeddingErrorKind.DISABLED

    @pytest.mark.asyncio
    async def test_disabled_no_embedding_in_result(self):
        client = EmbeddingClient(
            config=EmbeddingClientConfig(embed_url="http://unused"),
            http=None,
            enabled=False,
        )
        result = await client.fetch("test")
        assert result.embedding is None
