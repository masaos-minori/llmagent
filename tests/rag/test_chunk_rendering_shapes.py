"""tests/rag/test_chunk_rendering_shapes.py

Characterization tests pinning the exact rendered bytes of the three
query-time chunk renderings (piprev002 REQ-001): site 1 the injected block
(`_format_chunks`), site 2 the refiner prompt items (`RagLLM.refine_context`),
and site 3 the rerank preview (`_build_rerank_prompt`).

Created and green against the unmodified source first (Plan Phase 1); the
shared-helper conversions (Phases 3-5) must pass this file unchanged.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import orjson
import pytest
from rag.llm_client import RagLLM
from rag.llm_prompts import _build_rerank_prompt
from rag.stage_lifecycle import _format_chunks
from shared.types import RankedHit

# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_rerank_cfg() -> SimpleNamespace:
    """Stub standing in for RagConfig; only rerank_prompt_template is read."""
    return SimpleNamespace(rerank_prompt_template="Query: {query}\nItems:{items_text}")


def _make_capture_llm() -> tuple[RagLLM, list[tuple[str, dict[str, object]]]]:
    """Build a real RagLLM over a capturing mock httpx client (no network).

    Same capture pattern as tests/rag/test_augment_refiner.py:_make_capture_llm.
    """
    captured: list[tuple[str, dict[str, object]]] = []
    response = MagicMock()
    response.raise_for_status.return_value = None
    response.content = orjson.dumps(
        {"choices": [{"message": {"content": "refined summary"}}]}
    )

    async def _post(url: str, **kwargs: object) -> MagicMock:
        captured.append((url, kwargs))
        return response

    client = MagicMock(spec=httpx.AsyncClient)
    client.post = AsyncMock(side_effect=_post)
    return RagLLM(client, "http://llm.test/v1/chat/completions"), captured


# ── Site 1: injected block (_format_chunks) ───────────────────────────────────


class TestSite1BlockShape:
    def test_exact_rendered_block_bytes(self) -> None:
        hits = [
            RankedHit(
                chunk_id=11,
                content="First paragraph line.\nSecond paragraph line.",
                url="http://example.com/doc",
                title="Doc Title",
            ),
            RankedHit(
                chunk_id=12,
                content="Fallback-label content.",
                url="http://example.com/b",
                title="",
            ),
        ]
        assert _format_chunks(hits) == (
            "[RAG_CONTEXT_START]\n"
            "[Source: Doc Title | http://example.com/doc]\n"
            "First paragraph line.\nSecond paragraph line.\n"
            "\n---\n\n"
            "[Source: http://example.com/b | http://example.com/b]\n"
            "Fallback-label content.\n"
            "[RAG_CONTEXT_END]"
        )

    def test_exact_empty_block_bytes(self) -> None:
        assert _format_chunks([]) == "[RAG_CONTEXT_START]\n\n[RAG_CONTEXT_END]"


# ── Site 2: refiner prompt items (RagLLM.refine_context) ─────────────────────


class TestSite2RefinerShape:
    @pytest.mark.asyncio
    async def test_exact_item_rendering(self) -> None:
        llm, captured = _make_capture_llm()
        chunks = [
            RankedHit(
                chunk_id=21,
                content="Refiner alpha line.\nRefiner beta line.",
                url="http://example.com/a",
                title="Alpha Doc",
            ),
            RankedHit(
                chunk_id=22,
                content="Gamma content.",
                url="http://example.com/b",
                title="",
            ),
        ]
        await llm.refine_context(
            chunks, "query", max_tokens=256, per_chunk_chars=500, timeout=10.0
        )
        assert len(captured) == 1
        body = captured[0][1]["json"]
        assert isinstance(body, dict)
        prompt = body["messages"][0]["content"]
        expected_items = (
            "[1] Alpha Doc\nRefiner alpha line.\nRefiner beta line."
            "\n\n[2] http://example.com/b\nGamma content."
        )
        assert expected_items in prompt

    @pytest.mark.asyncio
    async def test_exact_per_chunk_truncation(self) -> None:
        llm, captured = _make_capture_llm()
        chunks = [
            RankedHit(
                chunk_id=23,
                content="0123456789abcdefghij",
                url="http://example.com/t",
                title="",
            ),
        ]
        await llm.refine_context(
            chunks, "query", max_tokens=256, per_chunk_chars=10, timeout=10.0
        )
        body = captured[0][1]["json"]
        assert isinstance(body, dict)
        prompt = body["messages"][0]["content"]
        assert "[1] http://example.com/t\n0123456789" in prompt
        assert "abcdefghij" not in prompt


# ── Site 3: rerank preview (_build_rerank_prompt) ────────────────────────────


class TestSite3RerankShape:
    def test_exact_prompt_bytes(self) -> None:
        candidates = [
            RankedHit(
                chunk_id=31,
                content="Rerank first line.\nRerank second line.",
                url="http://example.com/r",
                title="ignored by this site",
            ),
        ]
        prompt = _build_rerank_prompt("q", candidates, _make_rerank_cfg())  # type: ignore[arg-type] — SimpleNamespace stub stands in for RagConfig; only rerank_prompt_template is read
        assert prompt == "Query: q\nItems:\n1. Rerank first line. Rerank second line."

    def test_marker_straddling_300_cut_leaves_no_raw_marker(self) -> None:
        """AC-3: sanitize runs before the 300-char cut, so a marker whose
        sanitized form straddles the cut leaves no raw marker in the prompt."""
        content = "x" * 295 + "[RAG_CONTEXT_START] tail"
        candidates = [
            RankedHit(
                chunk_id=32,
                content=content,
                url="http://example.com/s",
                title="",
            ),
        ]
        prompt = _build_rerank_prompt("q", candidates, _make_rerank_cfg())  # type: ignore[arg-type] — SimpleNamespace stub stands in for RagConfig; only rerank_prompt_template is read
        assert "[RAG_CONTEXT_START]" not in prompt
        assert "[RAG_CONTEXT_END]" not in prompt
        assert "tail" not in prompt
        for line in prompt.split("\n"):
            if line and line[0].isdigit():
                body = line.split(". ", 1)[1]
                assert len(body) <= 300
