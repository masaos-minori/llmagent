"""tests/test_chunk_splitter.py
Behavior-lock tests for ChunkSplitter._is_markdown_source(), chunking_strategy in chunk JSON,
and fetched_at propagation across all written chunk files.
"""

from __future__ import annotations

import logging
import os
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import patch

import orjson
import pytest
from rag.enums import IngestionFailureReason
from rag.exceptions import (
    ChunkFormatError,
    PipelineValidationError,
    TokenizationError,
)
from rag.ingestion.chunk_english import ChunkEnglishMixin
from rag.ingestion.chunk_japanese import ChunkJapaneseMixin
from rag.ingestion.chunk_splitter import ChunkSplitter, _crawl_to_chunk_document
from rag.ingestion.pipeline_utils import (
    ARTIFACT_TYPE_CHUNK,
    CREATED_BY_BY_TYPE,
    ENVELOPE_SCHEMA_VERSION,
    read_chunk_json,
    read_pointer,
)
from rag.models_data import ChunkDocument, ChunkSettings, CrawlDocument
from rag.utils import normalize_unicode


class _StubToken:
    """Minimal morpheme stand-in implementing the Tokenizer Protocol's token shape."""

    def part_of_speech(self) -> list[str]:
        return []

    def normalized_form(self) -> str:
        return ""


class _StubTokenizer:
    """Minimal Tokenizer Protocol implementation for unit tests (no Sudachi)."""

    def tokenize(self, text: str, mode: object) -> list[_StubToken]:
        return []


class _StubMorpheme:
    """Fixed morpheme stand-in: part_of_speech()[0] is a value ja_stop_pos can drop."""

    def __init__(self, pos: str, normalized: str) -> None:
        self._pos = pos
        self._normalized = normalized

    def part_of_speech(self) -> list[str]:
        return [self._pos]

    def normalized_form(self) -> str:
        return self._normalized


class _FixedTokenizer:
    """Tokenizer stub returning fixed morphemes for every text (no Sudachi)."""

    def __init__(self, morphemes: list[_StubMorpheme]) -> None:
        self._morphemes = morphemes

    def tokenize(self, text: str, mode: object) -> list[_StubMorpheme]:
        return list(self._morphemes)


class _RaisingTokenizer:
    """Tokenizer stub that raises RuntimeError, the shape Sudachi failure takes.

    Only one marked text fails, so a single source in a multi-file run reaches the
    TokenizationError conversion while the other sources still chunk (adrr008 REQ-001).
    """

    def __init__(self, fail_on: str) -> None:
        self._fail_on = fail_on

    def tokenize(self, text: str, mode: object) -> list[_StubToken]:
        if self._fail_on in text:
            raise RuntimeError("sudachi dictionary failure")
        return []


def _make_splitter(md_index_enable: bool = False) -> ChunkSplitter:
    """Build a real ChunkSplitter (no object.__new__) seeded via config.

    ragcrv006: construction seeds the shared ChunkSettings value object so the
    settings-object contract holds; Sudachi resolves to the default 'core' dict.
    """
    return ChunkSplitter(
        config={
            "rag_src_dir": "",
            "min_chunk": 40,
            "max_chunk": 500,
            "chunk_overlap": 50,
            "en_stopwords": [],
            "ja_stop_pos": [],
            "md_index_enable": md_index_enable,
            "md_snippet_max_chars": 400,
        }
    )


@pytest.fixture
def splitter_config() -> dict[str, Any]:
    """Single builder for the splitter-`config` dict used across this suite."""

    return dict(_CRAWL_CONFIG)


@pytest.fixture
def splitter(splitter_config: dict[str, Any]) -> ChunkSplitter:
    """Seed a real ChunkSplitter through its public constructor."""

    return ChunkSplitter(config=splitter_config)


def _make_chunk_doc(url: str, content: str = "", lang: str = "en") -> ChunkDocument:
    return ChunkDocument(
        url=url,
        title="",
        lang=lang,
        content=content,
        code_blocks=[],
        etag=None,
        last_modified=None,
        chunking_strategy="text",
        normalized_content=None,
        chunk_index=0,
        source_file="",
        chunk_type="",
        fetched_at="2024-01-01T00:00:00Z",
    )


class TestMaxChunkValidation:
    def test_non_positive_max_chunk_raises_at_construction(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["max_chunk"] = 0
        with pytest.raises(PipelineValidationError):
            ChunkSplitter(config=cfg)

    def test_min_chunk_greater_than_max_chunk_raises_at_construction(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["min_chunk"] = 600  # > max_chunk (500)
        with pytest.raises(PipelineValidationError, match="min_chunk"):
            ChunkSplitter(config=cfg)
        with pytest.raises(PipelineValidationError, match="max_chunk"):
            ChunkSplitter(config=cfg)

    def test_negative_min_chunk_raises_at_construction(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["min_chunk"] = -1
        with pytest.raises(PipelineValidationError, match="min_chunk"):
            ChunkSplitter(config=cfg)

    def test_chunk_overlap_at_max_chunk_raises_at_construction(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["chunk_overlap"] = 500  # == max_chunk
        with pytest.raises(PipelineValidationError, match="chunk_overlap"):
            ChunkSplitter(config=cfg)

    def test_negative_chunk_overlap_raises_at_construction(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["chunk_overlap"] = -10
        with pytest.raises(PipelineValidationError, match="chunk_overlap"):
            ChunkSplitter(config=cfg)

    def test_wrong_type_max_chunk_raises_pipeline_error(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["max_chunk"] = "abc"  # str, not int
        with pytest.raises(PipelineValidationError, match="max_chunk"):
            ChunkSplitter(config=cfg)

    def test_wrong_type_float_min_chunk_raises_pipeline_error(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["min_chunk"] = 40.5  # float, not int
        with pytest.raises(PipelineValidationError, match="min_chunk"):
            ChunkSplitter(config=cfg)

    def test_valid_tight_boundary_config_constructs(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["chunk_overlap"] = 499  # < max_chunk (500); tightest valid overlap
        splitter = ChunkSplitter(config=cfg)  # must not raise
        assert splitter._settings.min_chunk == 40
        assert splitter._settings.max_chunk == 500
        assert splitter._settings.chunk_overlap == 499


class TestMdSnippetValidation:
    def test_md_snippet_above_max_chunk_raises_when_enabled(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["md_index_enable"] = True
        cfg["md_snippet_max_chars"] = 600  # > max_chunk (500)
        with pytest.raises(PipelineValidationError, match="md_snippet_max_chars"):
            ChunkSplitter(config=cfg)

    def test_md_snippet_within_range_constructs_when_enabled(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        cfg["md_index_enable"] = True
        cfg["md_snippet_max_chars"] = 400  # within [40, 500]
        splitter = ChunkSplitter(config=cfg)  # must not raise
        assert splitter._settings.md_index_enable is True
        assert splitter._settings.md_snippet_max_chars == 400

    def test_md_snippet_not_checked_when_disabled(
        self, splitter_config: dict[str, Any]
    ) -> None:
        cfg = splitter_config
        # md_index_enable absent -> False; the 600 vs 500 mismatch is unchecked.
        splitter = ChunkSplitter(config=cfg)  # must not raise
        assert splitter._settings.md_index_enable is False


class TestIsMarkdownSource:
    def test_md_extension_returns_true_regardless_of_flag(self) -> None:
        splitter = _make_splitter(md_index_enable=False)
        doc = _make_chunk_doc("https://example.com/README.md")
        assert splitter._is_markdown_source(doc) is True

    def test_markdown_extension_returns_true(self) -> None:
        splitter = _make_splitter(md_index_enable=False)
        doc = _make_chunk_doc("docs/guide.markdown")
        assert splitter._is_markdown_source(doc) is True

    def test_mdx_extension_returns_true(self) -> None:
        splitter = _make_splitter(md_index_enable=False)
        doc = _make_chunk_doc("component.mdx")
        assert splitter._is_markdown_source(doc) is True

    def test_non_md_url_returns_false_when_flag_disabled(self) -> None:
        splitter = _make_splitter(md_index_enable=False)
        doc = _make_chunk_doc("https://example.com/page.html")
        assert splitter._is_markdown_source(doc) is False

    def test_non_md_url_heuristic_when_flag_enabled(self) -> None:
        splitter = _make_splitter(md_index_enable=True)
        content = "# Heading 1\nsome text\n## Heading 2\nmore text"
        doc = _make_chunk_doc("page.html", content=content)
        assert splitter._is_markdown_source(doc) is True

    def test_non_md_no_headings_returns_false_even_when_flag_enabled(self) -> None:
        splitter = _make_splitter(md_index_enable=True)
        doc = _make_chunk_doc("page.html", content="plain text")
        assert splitter._is_markdown_source(doc) is False

    def test_empty_content_returns_false_even_when_flag_enabled(self) -> None:
        """The empty-content corner the deleted guards never covered: no headings found, so False (chunkrev006 REQ-003)."""
        splitter = _make_splitter(md_index_enable=True)
        doc = _make_chunk_doc("page.html", content="")
        assert splitter._is_markdown_source(doc) is False


class TestCodeChunkSizeBound:
    def test_long_single_line_code_block_capped_to_max_chunk(self) -> None:
        splitter = _make_splitter()
        code = "x" * 1200
        chunks = splitter._chunk_code(code)
        assert len(chunks) >= 2
        assert all(len(chunk) <= splitter._settings.max_chunk for chunk in chunks)
        assert "".join(chunks) == code


# ── Helpers for Japanese chunk overlap characterization ───────────────────────


def _make_ja_mixin(**kwargs: Any) -> ChunkJapaneseMixin:
    """Build a real ChunkJapaneseMixin seeded with a ChunkSettings value object and
    a stub tokenizer for direct overlap testing (ragcrv006: no object.__new__)."""
    mixin = ChunkJapaneseMixin()
    mixin._settings = ChunkSettings(
        min_chunk=kwargs.get("_min_chunk", 10),
        max_chunk=kwargs.get("_max_chunk", 500),
        chunk_overlap=kwargs.get("_chunk_overlap", 10),
        md_snippet_max_chars=600,
        md_index_enable=False,
        en_stopwords=frozenset(),
        ja_stop_pos=frozenset(kwargs.get("ja_stop_pos", ())),
    )
    mixin._tokenizer = _StubTokenizer()
    return mixin


# ── TestJapaneseChunkOverlap ──────────────────────────────────────────────────

# Note: These tests exercise the overlap behavior end-to-end through
# _merge_ja_sentence_pairs (the loop now lives in the accumulate_items
# collaborator) without Sudachi, using raw string buffers.


class TestJapaneseChunkOverlap:
    """Characterization tests for Japanese chunking with chunk_overlap > 0.

    These exercise the overlap behavior end-to-end through
    ``_merge_ja_sentence_pairs`` (the accumulation loop now lives in the
    ``accumulate_items`` collaborator); the observable pair output is identical
    to the pre-refactor helper behavior.
    """

    @staticmethod
    def _run(
        mixin: ChunkJapaneseMixin, pairs: list[tuple[str, str | None]]
    ) -> list[tuple[str, str | None]]:
        return mixin._merge_ja_sentence_pairs(list(pairs))

    def test_emit_with_overlap_carries_tail_into_new_buffer(self) -> None:
        mixin = _make_ja_mixin(_chunk_overlap=10, _min_chunk=10, _max_chunk=22)
        result = self._run(
            mixin,
            [("abcdefghij1234567890", "abcdefghij1234567890"), ("xyz", "xyz")],
        )
        assert result == [
            ("abcdefghij1234567890", "abcdefghij1234567890"),
            ("1234567890 xyz", "1234567890 xyz"),
        ]

    def test_emit_without_overlap_starts_fresh(self) -> None:
        mixin = _make_ja_mixin(_chunk_overlap=0, _min_chunk=10, _max_chunk=15)
        result = self._run(
            mixin,
            [("abcdefghij", "abcdefghij"), ("klmnopqrst", "klmnopqrst")],
        )
        assert result == [
            ("abcdefghij", "abcdefghij"),
            ("klmnopqrst", "klmnopqrst"),
        ]

    def test_emit_short_buffer_below_min_chunk_keeps_it_as_own_chunk(self) -> None:
        # A short (< min_chunk) buffer that cannot grow is emitted as its own
        # chunk mid-stream (ragc002), then a fresh buffer starts.
        mixin = _make_ja_mixin(_chunk_overlap=10, _min_chunk=10, _max_chunk=11)
        result = self._run(
            mixin,
            [("ab", "ab"), ("klmnopqrst", "klmnopqrst")],
        )
        assert result == [
            ("ab", "ab"),
            ("klmnopqrst", "klmnopqrst"),
        ]

    def test_multiple_emits_preserve_consecutive_overlaps(self) -> None:
        mixin = _make_ja_mixin(_chunk_overlap=5, _min_chunk=10, _max_chunk=25)
        result = self._run(
            mixin,
            [
                ("aaaaaaaaaa", "aaaaaaaaaa"),
                ("bbbbbbbbbb", "bbbbbbbbbb"),
                ("cccccccccc", "cccccccccc"),
                ("dddddddddd", "dddddddddd"),
            ],
        )
        assert [orig for orig, _ in result] == [
            "aaaaaaaaaa bbbbbbbbbb",
            "bbbbb cccccccccc",
            "ccccc dddddddddd",
        ]

    def test_empty_input_returns_empty(self) -> None:
        mixin = _make_ja_mixin()
        assert self._run(mixin, []) == []

    def test_overlap_equals_buffer_length_uses_whole_buffer(self) -> None:
        mixin = _make_ja_mixin(_chunk_overlap=10, _min_chunk=10, _max_chunk=15)
        result = self._run(
            mixin,
            [("aaaaaaaaaa", "aaaaaaaaaa"), ("bbbbbbbbbb", "bbbbbbbbbb")],
        )
        assert result == [
            ("aaaaaaaaaa", "aaaaaaaaaa"),
            ("aaaaaaaaaa bbbbbbbbbb", "aaaaaaaaaa bbbbbbbbbb"),
        ]

    def test_overlap_larger_than_buffer_returns_full_buffer_plus_new(self) -> None:
        mixin = _make_ja_mixin(_chunk_overlap=100, _min_chunk=10, _max_chunk=13)
        result = self._run(
            mixin,
            [("aaaaaaaaaa", "aaaaaaaaaa"), ("xyz", "xyz")],
        )
        # overlap (100) > buffer (10): the whole first buffer is carried over.
        assert result == [
            ("aaaaaaaaaa", "aaaaaaaaaa"),
            ("aaaaaaaaaa xyz", "aaaaaaaaaa xyz"),
        ]

    def test_strip_removes_trailing_space_before_sep(self) -> None:
        # Joining an empty buffer with the first item must not leave a leading
        # separator; the merged chunk is a clean single-space join.
        mixin = _make_ja_mixin(_chunk_overlap=0, _min_chunk=10, _max_chunk=100)
        result = self._run(
            mixin,
            [
                ("aaaaaaaaaa", "aaaaaaaaaa"),
                ("bbbbbbbbbb", "bbbbbbbbbb"),
            ],
        )
        assert result == [
            ("aaaaaaaaaa bbbbbbbbbb", "aaaaaaaaaa bbbbbbbbbb"),
        ]


# ── TestEmptyNormalization (RAG-002 regression) ───────────────────────────────


class TestEmptyNormalization:
    """Regression tests that Japanese sentences whose normalized result is empty
    are retained (not dropped) and surfaced with a NULL normalized value.

    Covers RAG-002 / ADR-009 INV-11: normalization must not lose original text.
    """

    def test_empty_normalization_kept_not_dropped(self) -> None:
        mixin = _make_ja_mixin()
        with patch.object(mixin, "_normalize_ja_sentence", return_value=""):
            pairs = mixin._split_into_ja_sentences("。")
        assert pairs == [("。", None)]

    def test_all_empty_normalization_chunk_surfaces_original_with_none(
        self,
    ) -> None:
        mixin = _make_ja_mixin(_min_chunk=10)
        with patch.object(mixin, "_normalize_ja_sentence", return_value=""):
            chunks = mixin._chunk_japanese("。" * 11)
        assert len(chunks) == 1
        original, normalized = chunks[0]
        assert original.count("。") == 11
        assert normalized is None


# ── TestJapaneseMergeRegression (raging001 REQ-003) ────────────────────────────


class TestJapaneseMergeRegression:
    """Regression: every chunk emitted by _merge_ja_sentence_pairs is returned.

    Pre-fix the helpers appended to a never-initialized self._result, raising
    AttributeError as soon as a boundary emit happened.
    """

    def test_multi_emit_overlap_returns_all_chunks_in_order(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=20, _min_chunk=10, _chunk_overlap=5)
        pairs: list[tuple[str, str | None]] = [
            ("あ" * 12, "あ" * 12),
            ("い" * 12, "い" * 12),
            ("う" * 12, "う" * 12),
        ]
        chunks = mixin._merge_ja_sentence_pairs(pairs)
        assert len(chunks) == 3
        original = [o for o, _ in chunks]
        normalized = [n for _, n in chunks]
        assert all(n is not None for n in normalized)
        assert all(len(chunk) >= 10 for chunk in original)
        assert original[0] == "あ" * 12
        assert "う" * 12 in original[2]

    def test_multi_emit_zero_overlap_returns_all_chunks(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=20, _min_chunk=10, _chunk_overlap=0)
        pairs: list[tuple[str, str | None]] = [
            ("あ" * 12, "あ" * 12),
            ("い" * 12, "い" * 12),
            ("う" * 12, "う" * 12),
        ]
        chunks = mixin._merge_ja_sentence_pairs(pairs)
        assert chunks == [
            ("あ" * 12, "あ" * 12),
            ("い" * 12, "い" * 12),
            ("う" * 12, "う" * 12),
        ]

    def test_short_tail_merge_returns_all_chunks(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=14, _min_chunk=10, _chunk_overlap=0)
        pairs: list[tuple[str, str | None]] = [
            ("あ" * 12, "あ" * 12),
            ("い" * 12, "い" * 12),
            ("うう", "うう"),
        ]
        chunks = mixin._merge_ja_sentence_pairs(pairs)
        assert len(chunks) == 2
        assert chunks[1][0] == "い" * 12 + " うう"
        assert chunks[1][1] == "い" * 12 + " うう"


# ── TestJapaneseMergeRetention (ragc002 REQ-001 / REQ-002) ─────────────────────


class TestJapaneseMergeRetention:
    """_merge_ja_sentence_pairs must never drop a short sentence that precedes an
    oversized next sentence (ragc002)."""

    def test_short_lead_before_oversized_is_retained(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=500, _min_chunk=40, _chunk_overlap=50)
        lead = "l" * 30
        sentence = "s" * 480
        pairs: list[tuple[str, str | None]] = [(lead, None), (sentence, None)]
        chunks = mixin._merge_ja_sentence_pairs(pairs)
        originals = [o for o, _ in chunks]
        assert lead in originals
        assert sentence in originals
        # No source text dropped: every input original appears in output.
        assert "".join(o for o, _ in pairs) == "".join(originals)
        # None-normalized COALESCE fallback preserved for both chunks.
        assert all(n is None for _, n in chunks)

    def test_merged_stopword_only_pair_flushes_none_normalized(self) -> None:
        # chunkrev003 REQ-002: a merged pair whose normalized element is the
        # empty working value (stopword-only) is flushed as None through
        # emit_and_overlap, matching the documented pair shape at every flush site.
        mixin = _make_ja_mixin(_max_chunk=500, _min_chunk=40, _chunk_overlap=50)
        p1 = ("a" * 20, "")
        p2 = ("b" * 20, "")
        # 41 chars merged; this pair does not fit, so emit_and_overlap flushes.
        p3 = ("c" * 460, "")
        chunks = mixin._merge_ja_sentence_pairs([p1, p2, p3])
        flushed = chunks[0]
        # Normalized element is None, not the "" working value.
        assert flushed == ("a" * 20 + " " + "b" * 20, None)


# ── TestJapaneseMergeOversized (ragcrv001) ───────────────────────────────────


class TestJapaneseMergeOversized:
    """_merge_ja_sentence_pairs must never emit an empty chunk and must segment any
    oversized sentence so no emitted pair exceeds max_chunk (ragcrv001)."""

    def test_single_oversized_first_sentence_no_empty_no_oversized(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=500, _min_chunk=40, _chunk_overlap=0)
        oversized = "あ" * 600  # exceeds max_chunk
        chunks = mixin._merge_ja_sentence_pairs([(oversized, None)])
        originals = [o for o, _ in chunks]
        # No empty pair (the sentinel must carry real content).
        assert all(o for o in originals)
        # No pair exceeds max_chunk.
        assert all(len(o) <= mixin._settings.max_chunk for o in originals)
        # No source text dropped.
        assert "".join(originals) == oversized
        # Split sub-parts surface normalized_content = None (COALESCE fallback).
        assert all(n is None for _, n in chunks)

    @pytest.mark.parametrize(
        ("min_chunk",),
        [(10,), (40,), (200,)],
    )
    def test_oversized_first_sentence_segmented_across_min_chunk(
        self, min_chunk: int
    ) -> None:
        max_chunk = 500
        mixin = _make_ja_mixin(
            _max_chunk=max_chunk, _min_chunk=min_chunk, _chunk_overlap=0
        )
        oversized = "い" * (max_chunk + 120)
        chunks = mixin._merge_ja_sentence_pairs([(oversized, None)])
        originals = [o for o, _ in chunks]
        assert originals  # at least one chunk produced
        assert all(o for o in originals), "no empty pair allowed"
        assert all(len(o) <= max_chunk for o in originals), "no oversized pair allowed"
        assert "".join(originals) == oversized, "no source text dropped"

    def test_oversized_sentence_with_space_breaks_keeps_words(self) -> None:
        mixin = _make_ja_mixin(_max_chunk=20, _min_chunk=10, _chunk_overlap=0)
        # Space-separated tokens total > max_chunk; greedy fill breaks at spaces.
        sentence = " ".join("x" * 3 for _ in range(20))  # 20 * 3 + 19 spaces = 79 chars
        chunks = mixin._merge_ja_sentence_pairs([(sentence, None)])
        originals = [o for o, _ in chunks]
        assert all(o for o in originals)
        assert all(len(o) <= mixin._settings.max_chunk for o in originals)
        # Every input token survives somewhere.
        assert all(tok in " ".join(originals) for tok in sentence.split(" "))

    def test_oversized_sentence_after_a_full_buffer_is_segmented(self) -> None:
        """An oversized sentence that arrives after a min_chunk-long buffer must also
        be segmented: emitting the buffered lead, then the split pieces."""
        mixin = _make_ja_mixin(_max_chunk=500, _min_chunk=40, _chunk_overlap=0)
        lead = "x" * 400  # already >= min_chunk, so it is emitted on its own
        oversized = "あ" * 1200
        chunks = mixin._merge_ja_sentence_pairs([(lead, None), (oversized, None)])
        originals = [o for o, _ in chunks]
        assert lead in originals  # ragc002: the lead is not dropped
        assert all(o for o in originals)
        assert all(len(o) <= 500 for o in originals), "no oversized pair allowed"
        assert "".join(originals) == lead + oversized  # no source text dropped
        assert all(n is None for _, n in chunks)

    def test_short_final_sentence_merge_is_the_documented_max_chunk_exception(
        self,
    ) -> None:
        """Documented REQ-002 exception: a final sentence shorter than min_chunk is
        merged into the last chunk instead of dropped, and that merged chunk may
        exceed max_chunk. Same rule as merge_text_items in chunk_utils."""
        mixin = _make_ja_mixin(_max_chunk=500, _min_chunk=40, _chunk_overlap=0)
        chunks = mixin._merge_ja_sentence_pairs([("x" * 499, None), ("う" * 10, None)])
        originals = [o for o, _ in chunks]
        assert [len(o) for o in originals] == [510]  # 499 + sep + 10, nothing dropped
        assert "".join(originals).replace(" ", "") == "x" * 499 + "う" * 10


# ── Helpers for fetched_at propagation tests ───────────────────────────────────
_FAKE_EMBEDDING = [0.1] * 384

_CRAWL_PAYLOAD_BASE: dict[str, Any] = {
    "schema_version": "1",
    "artifact_type": "crawl",
    "created_by": "crawler",
    "generation_id": "0123456789abcdef",
    "url": "http://example.com/page",
    "title": "Test Page",
    "lang": "en",
    "etag": None,
    "last_modified": None,
    "fetched_at": "2026-01-01T00:00:00Z",
}

_CHUNK_JSON_TEMPLATE: dict[str, Any] = {
    "schema_version": "1",
    "artifact_type": "chunk",
    "created_by": "chunk_splitter",
    "generation_id": "0123456789abcdef",
    "url": "http://example.com/page",
    "title": "Test Page",
    "lang": "en",
    "content": "",
    "chunking_strategy": "heading",
    "normalized_content": None,
    "chunk_index": 0,
    "etag": None,
    "last_modified": None,
    "fetched_at": "2026-01-01T00:00:00Z",
    "chunk_type": "",
    "source_file": "",
    "code_blocks": [],
}

_CRAWL_CONFIG = {
    "rag_src_dir": "",
    "min_chunk": 40,
    "max_chunk": 500,
    "chunk_overlap": 50,
    "en_stopwords": [
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "in",
        "on",
        "at",
        "to",
        "for",
        "with",
        "by",
        "from",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "having",
        "has",
        "had",
        "do",
        "does",
        "did",
        "will",
        "would",
        "could",
        "should",
        "may",
        "might",
        "shall",
        "can",
        "this",
        "that",
        "these",
        "those",
        "it",
        "its",
        "i",
        "you",
        "he",
        "she",
        "we",
        "they",
        "them",
        "their",
        "our",
        "your",
        "my",
        "his",
        "her",
        "not",
        "no",
        "nor",
        "so",
        "yet",
        "both",
        "either",
        "each",
        "other",
        "such",
        "into",
        "through",
        "about",
        "than",
        "then",
        "when",
        "where",
        "who",
        "which",
        "what",
        "how",
        "all",
        "any",
        "more",
        "most",
        "also",
        "up",
        "out",
        "as",
        "just",
        "over",
        "after",
        "before",
        "while",
        "since",
        "because",
        "although",
        "however",
        "therefore",
        "thus",
        "hence",
        "whether",
        "once",
        "only",
        "even",
        "still",
        "now",
        "here",
        "there",
        "very",
        "too",
        "much",
        "many",
        "some",
        "few",
        "must",
        "let",
        "get",
        "got",
        "make",
        "made",
        "use",
        "used",
        "using",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "new",
        "old",
        "first",
        "last",
        "long",
        "great",
        "little",
        "own",
        "right",
        "big",
        "high",
        "small",
        "large",
        "next",
        "early",
        "young",
        "important",
        "public",
        "private",
        "real",
        "best",
        "free",
        "same",
        "different",
    ],
    "ja_stop_pos": ["助詞", "助動詞", "補助記号", "空白", "感動詞", "接続詞"],
}

# Long single-paragraph content exceeding max_chunk=500 so English chunking
# splits it at sentence boundaries into >=2 chunks.
_LONG_SINGLE = (
    "The quick brown fox jumps over the lazy dog near the riverbank today with great enthusiasm and determination. "
    "A swift white rabbit hops across the meadow while the sun sets behind the hills casting long shadows. "
    "The ancient castle stands atop the mountain overlooking the valley below where streams flow. "
    "Deep within the forest a small stream winds its way toward the distant ocean beyond the horizon. "
    "Birds sing their morning songs as the dew drops glisten on every leaf and blade of grass. "
    "Mountains rise majestically above the clouds creating a breathtaking panorama for all to see. "
    "Rivers carve through stone over millennia forming deep canyons and dramatic waterfalls along their paths. "
    "Forests stretch endlessly across the landscape providing shelter for countless species of wildlife. "
    "Oceans cover most of the earth surface with waves crashing against rocky shores and sandy beaches. "
    "Deserts expand and contract with changing seasons revealing hidden oases and ancient ruins beneath sand."
)

_CODE_BLOCK = "def foo():\n    return 42\n\ndef bar():\n    return 99"

_CRAWL_WITH_MULTI_PARAGRAPHS = dict(_CRAWL_PAYLOAD_BASE)
_CRAWL_WITH_MULTI_PARAGRAPHS["content"] = _LONG_SINGLE
_CRAWL_WITH_MULTI_PARAGRAPHS["code_blocks"] = []

_CRAWL_WITH_TEXT_AND_CODE = dict(_CRAWL_PAYLOAD_BASE)
_CRAWL_WITH_TEXT_AND_CODE["content"] = _LONG_SINGLE
_CRAWL_WITH_TEXT_AND_CODE["code_blocks"] = [_CODE_BLOCK]

_CRAWL_WITH_LONG_SINGLE = dict(_CRAWL_PAYLOAD_BASE)
_CRAWL_WITH_LONG_SINGLE["content"] = (
    "The quick brown fox jumps over the lazy dog near the riverbank today."
)
_CRAWL_WITH_LONG_SINGLE["code_blocks"] = []

_CRAWL_WITH_CODE_ONLY = dict(_CRAWL_PAYLOAD_BASE)
_CRAWL_WITH_CODE_ONLY["content"] = ""
_CRAWL_WITH_CODE_ONLY["code_blocks"] = [_CODE_BLOCK]

_CRAWL_WITH_MD_HEADINGS = dict(_CRAWL_PAYLOAD_BASE)
_CRAWL_WITH_MD_HEADINGS["content"] = (
    "# Heading One\n"
    "First section of text here.\n\n"
    "## Second Heading\n"
    "Second section of text here.\n\n"
    "### Third Heading\n"
    "Third section of text here.\n\n"
    "#### Fourth Heading\n"
    "Fourth section of text here.\n"
)
_CRAWL_WITH_MD_HEADINGS["code_blocks"] = []


def _make_io_splitter(tmp_path: Path, md_index_enable: bool = False) -> ChunkSplitter:
    """Create a ChunkSplitter with temp directories rooted at tmp_path."""
    src_dir = tmp_path / "rag-src"
    src_dir.mkdir(exist_ok=True)
    cfg = dict(_CRAWL_CONFIG)
    cfg["rag_src_dir"] = str(src_dir)
    if md_index_enable:
        cfg["md_index_enable"] = True
    return ChunkSplitter(config=cfg)


# ── TestFetchedAtPropagation ──────────────────────────────────────────────────


class TestFetchedAtPropagation:
    """Every chunk file written by ChunkSplitter carries the same fetched_at value."""

    def _write_crawl_json(self, tmp_path: Path, payload: dict) -> Path:
        stem = Path(payload["url"]).name.replace("/", "_").replace(".", "_")
        path = tmp_path / "rag-src" / f"{stem}.json"
        path.write_bytes(orjson.dumps(payload))
        return path

    def test_long_text_splits_into_multiple_chunks_with_matching_fetched_at(
        self, tmp_path: Path
    ) -> None:
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_MULTI_PARAGRAPHS)
        total = splitter.process_all(force=True)
        assert total >= 2
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) >= 2
        expected = "2026-01-01T00:00:00Z"
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert data["fetched_at"] == expected

    def test_text_plus_code_block_both_have_matching_fetched_at(
        self, tmp_path: Path
    ) -> None:
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_TEXT_AND_CODE)
        total = splitter.process_all(force=True)
        assert total >= 2
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) >= 2
        expected = "2026-01-01T00:00:00Z"
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert data["fetched_at"] == expected

    def test_long_single_paragraph_has_fetched_at(self, tmp_path: Path) -> None:
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_LONG_SINGLE)
        total = splitter.process_all(force=True)
        assert total == 1
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) == 1
        expected = "2026-01-01T00:00:00Z"
        data = orjson.loads(chunk_files[0].read_bytes())
        assert data["fetched_at"] == expected

    def test_code_only_chunk_has_fetched_at(self, tmp_path: Path) -> None:
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_CODE_ONLY)
        total = splitter.process_all(force=True)
        assert total == 1
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) == 1
        expected = "2026-01-01T00:00:00Z"
        data = orjson.loads(chunk_files[0].read_bytes())
        assert data["fetched_at"] == expected

    def test_md_heading_splits_have_matching_fetched_at(self, tmp_path: Path) -> None:
        src_dir = tmp_path / "rag-src"
        src_dir.mkdir(exist_ok=True)
        cfg = dict(_CRAWL_CONFIG)
        cfg["rag_src_dir"] = str(src_dir)
        cfg["md_index_enable"] = True
        cfg["md_snippet_max_chars"] = 400  # valid: within [min_chunk=40, max_chunk=500]
        splitter = ChunkSplitter(config=cfg)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_MD_HEADINGS)
        total = splitter.process_all(force=True)
        assert total >= 3
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) >= 3
        expected = "2026-01-01T00:00:00Z"
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert data["fetched_at"] == expected

    def test_different_fetched_at_values_are_preserved_per_file(
        self, tmp_path: Path
    ) -> None:
        splitter = _make_io_splitter(tmp_path)
        payload_a = dict(_CRAWL_PAYLOAD_BASE)
        payload_a["url"] = "http://example.com/pageA"
        payload_a["content"] = _LONG_SINGLE
        payload_a["code_blocks"] = []
        payload_a["fetched_at"] = "2026-02-01T00:00:00Z"
        self._write_crawl_json(tmp_path, payload_a)
        payload_b = dict(_CRAWL_PAYLOAD_BASE)
        payload_b["url"] = "http://example.com/pageB"
        payload_b["content"] = _LONG_SINGLE
        payload_b["code_blocks"] = [_CODE_BLOCK]
        payload_b["fetched_at"] = "2026-03-01T00:00:00Z"
        self._write_crawl_json(tmp_path, payload_b)
        total = splitter.process_all(force=True)
        assert total >= 2
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        page_a_files = [cf for cf in chunk_files if "pageA" in cf.name]
        page_b_files = [cf for cf in chunk_files if "pageB" in cf.name]
        for cf in page_a_files:
            data = orjson.loads(cf.read_bytes())
            assert data["fetched_at"] == "2026-02-01T00:00:00Z"
        for cf in page_b_files:
            data = orjson.loads(cf.read_bytes())
            assert data["fetched_at"] == "2026-03-01T00:00:00Z"


# ── TestChunkPayloadKeyContract ───────────────────────────────────────────────


class TestChunkPayloadKeyContract:
    """The real ChunkSplitter writer output must satisfy read_chunk_json's key contract."""

    _EXPECTED_KEYS = {
        "schema_version",
        "artifact_type",
        "created_by",
        "generation_id",
        "url",
        "content",
        "title",
        "lang",
        "code_blocks",
        "etag",
        "last_modified",
        "normalized_content",
        "chunk_index",
        "source_file",
        "chunk_type",
        "chunking_strategy",
        "fetched_at",
    }

    def _write_crawl_json(self, tmp_path: Path, payload: dict) -> Path:
        stem = Path(payload["url"]).name.replace("/", "_").replace(".", "_")
        path = tmp_path / "rag-src" / f"{stem}.json"
        path.write_bytes(orjson.dumps(payload))
        return path

    def test_written_chunk_payload_satisfies_key_contract(self, tmp_path: Path) -> None:
        """Every chunk file written by the real writer must pass read_chunk_json (AC-001/003)."""
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_TEXT_AND_CODE)
        splitter.process_all(force=True)
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert chunk_files
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert set(data.keys()) == self._EXPECTED_KEYS
            parsed = read_chunk_json(cf)
            assert parsed.code_blocks == []

    def test_written_chunk_envelope_matches_shared_constants(
        self, tmp_path: Path
    ) -> None:
        """The writer's envelope values come from the shared constants the reader validates."""
        splitter = _make_io_splitter(tmp_path)
        self._write_crawl_json(tmp_path, _CRAWL_WITH_TEXT_AND_CODE)
        splitter.process_all(force=True)
        chunk_files = sorted((tmp_path / "rag-src" / "chunk").glob("*.json"))
        assert chunk_files
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert list(data.keys())[:4] == [
                "schema_version",
                "artifact_type",
                "created_by",
                "generation_id",
            ]
            assert data["schema_version"] == ENVELOPE_SCHEMA_VERSION
            assert data["artifact_type"] == ARTIFACT_TYPE_CHUNK
            assert data["created_by"] == CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CHUNK]


def _make_crawl_json(
    lang: str,
    content: str,
    url: str = "http://example.com/page",
    title: str = "Test Page",
) -> dict:
    return {
        "url": url,
        "title": title,
        "lang": lang,
        "fetched_at": "2024-01-01T00:00:00",
        "content": content,
        "code_blocks": [],
        "schema_version": "1",
        "artifact_type": "crawl",
        "created_by": "crawler",
        "generation_id": "0123456789abcdef",
        "etag": "etag-test",
        "last_modified": "2024-01-01T00:00:00",
    }


class TestProcessFileEndToEnd:
    def test_process_file_end_to_end_english(
        self, tmp_path: Path, splitter_config: dict[str, Any]
    ) -> None:
        import json

        content = "Hello world from the test page. " * 50
        data = _make_crawl_json(lang="en", content=content)
        src = tmp_path / "en-page.json"
        src.write_text(json.dumps(data), encoding="utf-8")

        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir(exist_ok=True)
        chunker = ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )

        result = chunker.process_file(src, force=True)
        assert result >= 1

        outputs = sorted(chunk_dir.glob(f"{src.stem}-*.json"))
        assert len(outputs) == result
        reassembled = ""
        for i, out_path in enumerate(outputs):
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            assert payload["lang"] == "en"
            assert payload["source_file"] == src.name
            assert payload["chunk_index"] == i
            assert payload["content"]
            reassembled += payload["content"]
        assert "Hello world" in reassembled

    def test_process_file_end_to_end_english_keeps_stopwords_shape_b(
        self, tmp_path: Path, splitter_config: dict[str, Any]
    ) -> None:
        """ragcrv002 (Shape B): a non-empty en_stopwords config must NOT strip words
        from the stored English content, and normalized_content must be NULL."""
        import json

        stopwords = ["the", "a", "is", "and"]
        content = "The cat is on the mat and a dog is here. " * 10
        data = _make_crawl_json(lang="en", content=content)
        src = tmp_path / "en-page-sw.json"
        src.write_text(json.dumps(data), encoding="utf-8")

        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir(exist_ok=True)
        chunker = ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": stopwords,
                "ja_stop_pos": [],
            }
        )

        result = chunker.process_file(src, force=True)
        assert result >= 1

        outputs = sorted(chunk_dir.glob(f"{src.stem}-*.json"))
        assert len(outputs) == result
        for out_path in outputs:
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            assert payload["lang"] == "en"
            lowered = payload["content"].lower()
            for sw in stopwords:
                assert sw in lowered, f"stopword '{sw}' was removed from content"
            assert payload["normalized_content"] is None

    def test_process_file_end_to_end_japanese(
        self, tmp_path: Path, splitter_config: dict[str, Any]
    ) -> None:
        import json

        content = "日本語のテストページです。これはテスト用の文章です。" * 50
        data = _make_crawl_json(lang="ja", content=content)
        src = tmp_path / "ja-page.json"
        src.write_text(json.dumps(data), encoding="utf-8")

        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir(exist_ok=True)
        chunker = ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )
        result = chunker.process_file(src, force=True)
        assert result >= 1

        outputs = sorted(chunk_dir.glob(f"{src.stem}-*.json"))
        assert len(outputs) == result
        reassembled = ""
        for i, out_path in enumerate(outputs):
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            assert payload["lang"] == "ja"
            assert payload["source_file"] == src.name
            assert payload["chunk_index"] == i
            assert payload["content"]
            reassembled += payload["content"]
        # Coverage: content lost to a swallowed chunk would break any of these.
        assert result >= 2
        stripped = reassembled.replace(" ", "")
        assert stripped.startswith("日本語のテストページです。")
        assert stripped.endswith("これはテスト用の文章です。")
        assert stripped.count("。") >= content.count("。")

    def test_process_file_end_to_end_japanese_oversized_first_sentence(
        self, tmp_path: Path, splitter_config: dict[str, Any]
    ) -> None:
        """ragcrv001: a document whose only sentence exceeds max_chunk writes a
        contiguous series whose index-0 sentinel carries real content, so the next
        force=False run skips the source instead of re-chunking it."""
        import json

        content = "あ" * 2500  # one sentence, no terminator: len > max_chunk
        data = _make_crawl_json(
            lang="ja",
            content=content,
            url="http://example.com/ja-oversized",
        )
        src = tmp_path / "ja-oversized.json"
        src.write_text(json.dumps(data), encoding="utf-8")

        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir(exist_ok=True)
        chunker = ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 40,
                "max_chunk": 500,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )

        written = chunker.process_file(src, force=True)
        assert written >= 5
        outputs = sorted(chunk_dir.glob(f"{src.stem}-*.json"))
        assert len(outputs) == written
        for i, out_path in enumerate(outputs):
            payload = read_chunk_json(out_path)
            assert payload.chunk_index == i
            assert payload.lang == "ja"
            assert payload.content  # index 0 and every index carries real content
        # The index-0 file of the active generation must be consumable.
        assert read_chunk_json(outputs[0]).content
        # The loop symptom is gone: a rerun is skipped, not re-chunked.
        assert chunker.process_file(src, force=False) == 0


# ── ChunkSplitter dictionary resolver wiring (REQ-003) ───────────────────────


class TestSudachiResolverWiring:
    def test_init_passes_resolver_arg_to_dictionary(
        self, monkeypatch, tmp_path, splitter_config: dict[str, Any]
    ) -> None:
        """ChunkSplitter builds Dictionary with the resolver's dict argument."""
        from pathlib import Path
        from unittest.mock import MagicMock

        import rag.ingestion.chunk_japanese as cj_mod

        sentinel = Path("/tmp/sentinel-sudachi.dic")
        monkeypatch.setattr(cj_mod, "resolve_sudachi_dict_path", lambda: sentinel)
        mock_dictionary = MagicMock(name="Dictionary")
        monkeypatch.setattr("sudachipy.dictionary.Dictionary", mock_dictionary)

        ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )

        # The resolver's return value is forwarded verbatim to Dictionary(dict=...).
        mock_dictionary.assert_called_once_with(dict=sentinel)

    def test_init_default_core_when_unset_uncompiled(
        self, monkeypatch, tmp_path, splitter_config: dict[str, Any]
    ) -> None:
        """With LLMAGENT_SUDACHI_DICT unset and uncompiled, Dictionary gets "core"."""
        from unittest.mock import MagicMock

        import rag.ingestion.chunk_japanese as cj_mod

        monkeypatch.delenv("LLMAGENT_SUDACHI_DICT", raising=False)
        monkeypatch.delattr(cj_mod, "__compiled__", raising=False)

        mock_dictionary = MagicMock(name="Dictionary")
        monkeypatch.setattr("sudachipy.dictionary.Dictionary", mock_dictionary)

        ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )

        mock_dictionary.assert_called_once_with(dict="core")


# ── TestSudachiTokenizerSeam (chunkrev011 REQ-005) ─────────────────────────────


class TestSudachiTokenizerSeam:
    """Tokenizer construction seam: factory output and injection (chunkrev011 REQ-005)."""

    def test_factory_output_exposes_protocol_shape(self) -> None:
        """The factory's tokenizer tokenizes a Japanese sentence with _SPLIT_MODE_C."""
        import rag.ingestion.chunk_japanese as cj_mod

        tokenizer = cj_mod.build_sudachi_tokenizer()
        tokens = list(
            tokenizer.tokenize("私は猫を飼っています。", cj_mod._SPLIT_MODE_C)
        )
        assert tokens
        for token in tokens:
            token.part_of_speech()
            token.normalized_form()

    def test_splitter_calls_the_factory_exactly_once_and_stores_its_return(
        self, monkeypatch, tmp_path, splitter_config: dict[str, Any]
    ) -> None:
        """Injection through the factory name in the splitter module, no sudachipy patch."""
        import rag.ingestion.chunk_splitter as cs_mod

        calls: list[int] = []
        stub_return = object()

        def counting_factory() -> object:
            calls.append(1)
            return stub_return

        monkeypatch.setattr(cs_mod, "build_sudachi_tokenizer", counting_factory)

        splitter = ChunkSplitter(
            config={
                **splitter_config,
                "rag_src_dir": str(tmp_path),
                "min_chunk": 10,
                "max_chunk": 1000,
                "en_stopwords": [],
                "ja_stop_pos": [],
            }
        )

        # The seam pins one call per construction and that the splitter stores the
        # factory's return as _tokenizer without touching any sudachipy symbol.
        assert len(calls) == 1
        assert splitter._tokenizer is stub_return


# ── Helpers for forced re-chunk prune tests (raging004) ────────────────────────


def _make_prune_splitter(
    tmp_path: Path, min_chunk: int = 40, max_chunk: int = 500
) -> ChunkSplitter:
    """ChunkSplitter rooted at tmp_path for forced re-chunk prune tests."""
    cfg = dict(_CRAWL_CONFIG)
    cfg["rag_src_dir"] = str(tmp_path)
    cfg["min_chunk"] = min_chunk
    cfg["max_chunk"] = max_chunk
    cfg["en_stopwords"] = []
    cfg["ja_stop_pos"] = []
    return ChunkSplitter(config=cfg)


def _write_prune_src(tmp_path: Path, stem: str, content: str) -> Path:
    """Write a crawler JSON source named {stem}.json under the splitter's rag_src_dir."""
    src = tmp_path / f"{stem}.json"
    src.write_bytes(
        orjson.dumps(
            _make_crawl_json(
                lang="en", content=content, url=f"http://example.com/{stem}"
            )
        )
    )
    return src


def _chunk_series(chunk_dir: Path, stem: str) -> list[Path]:
    """Files of chunk_dir whose full name belongs to the stem's chunk series."""
    if not chunk_dir.exists():
        return []
    pattern = re.compile(rf"^{re.escape(stem)}-[0-9a-f]{{16}}-\d{{4,}}\.json$")
    return sorted(p for p in chunk_dir.glob("*.json") if pattern.fullmatch(p.name))


def _series_indices(files: list[Path]) -> list[str]:
    """Chunk suffix (zero-padded index part) of each series file."""
    return [p.name[len(p.name) - 9 : -5] for p in files]


def _patch_write_bytes(fail_on: int | None = None) -> Any:
    """Patch Path.write_bytes to delegate to the real write, optionally failing once.

    The fail-th call raises OSError; every other call performs a real write so
    partial-output and success-path assertions exercise actual filesystem state.
    """
    real = Path.write_bytes
    state: dict[str, int] = {"n": 0}

    def wrapped(instance: Path, data: bytes, *args: object, **kwargs: object):
        state["n"] += 1
        if fail_on is not None and state["n"] == fail_on:
            raise OSError("simulated disk error")
        return real(instance, data, *args, **kwargs)

    return patch.object(Path, "write_bytes", wrapped)


def _patch_os_replace(order: list[str], fail_on: int | None = None) -> Any:
    """Patch os.replace to record final names, optionally failing once.

    Every non-failing call delegates to the real os.replace so published files
    actually appear; the fail-th call raises to simulate a publish-phase error.
    """
    real = os.replace
    state: dict[str, int] = {"n": 0}

    def wrapped(temp: Any, final: Any, *args: Any, **kwargs: Any) -> Any:
        state["n"] += 1
        order.append(Path(final).name)
        if fail_on is not None and state["n"] == fail_on:
            raise OSError("simulated publish error")
        return real(temp, final, *args, **kwargs)

    return patch("os.replace", wrapped)


# ── TestForceRechunkPrune (raging004 REQ-001 / REQ-003) ────────────────────────


class TestForceRechunkPrune:
    """A force=True run is authoritative for its source's chunk series.

    Red before the fix: shrink (a) and zero-chunk (c). Characterization:
    grow (b), stem isolation (d), broken source (e), chunking error (f),
    non-forced rerun (g).
    """

    def test_shrink_forced_run_replaces_full_series(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        old_count = _make_prune_splitter(tmp_path, max_chunk=200).process_file(
            src, force=True
        )
        new_count = _make_prune_splitter(tmp_path, max_chunk=600).process_file(
            src, force=True
        )
        assert new_count < old_count  # shrink precondition
        files = _chunk_series(tmp_path / "chunk", "page")
        assert len(files) == new_count
        assert _series_indices(files) == [f"{i:04d}" for i in range(new_count)]
        for i, path in enumerate(files):
            assert orjson.loads(path.read_bytes())["chunk_index"] == i

    def test_grow_forced_run_leaves_no_gaps(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        old_count = _make_prune_splitter(tmp_path, max_chunk=600).process_file(
            src, force=True
        )
        new_count = _make_prune_splitter(tmp_path, max_chunk=200).process_file(
            src, force=True
        )
        assert new_count > old_count  # grow precondition
        files = _chunk_series(tmp_path / "chunk", "page")
        assert len(files) == new_count
        assert _series_indices(files) == [f"{i:04d}" for i in range(new_count)]

    def test_zero_chunk_forced_run_removes_old_series(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        old_count = _make_prune_splitter(tmp_path, max_chunk=200).process_file(
            src, force=True
        )
        assert old_count >= 1
        new_count = _make_prune_splitter(
            tmp_path, min_chunk=100000, max_chunk=100001
        ).process_file(src, force=True)
        assert new_count == 0
        assert _chunk_series(tmp_path / "chunk", "page") == []

    def test_forced_run_does_not_touch_numeric_suffix_stem(
        self, tmp_path: Path
    ) -> None:
        src_page = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        src_other = _write_prune_src(tmp_path, "page-1234", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path, max_chunk=200)
        assert splitter.process_file(src_page, force=True) >= 1
        assert splitter.process_file(src_other, force=True) >= 1
        before = {
            p.name: p.read_bytes()
            for p in _chunk_series(tmp_path / "chunk", "page-1234")
        }
        assert before
        _make_prune_splitter(tmp_path, max_chunk=600).process_file(src_page, force=True)
        after = {
            p.name: p.read_bytes()
            for p in _chunk_series(tmp_path / "chunk", "page-1234")
        }
        assert after == before

    def test_broken_source_preserves_existing_series(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        old_count = _make_prune_splitter(tmp_path, max_chunk=200).process_file(
            src, force=True
        )
        assert old_count >= 1
        before = [p.name for p in _chunk_series(tmp_path / "chunk", "page")]
        src.write_text("{ not json", encoding="utf-8")
        with pytest.raises(ChunkFormatError):
            _make_prune_splitter(tmp_path, max_chunk=600).process_file(src, force=True)
        assert [p.name for p in _chunk_series(tmp_path / "chunk", "page")] == before

    def test_chunking_error_preserves_existing_series(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        old_count = _make_prune_splitter(tmp_path, max_chunk=200).process_file(
            src, force=True
        )
        assert old_count >= 1
        before = [p.name for p in _chunk_series(tmp_path / "chunk", "page")]
        splitter = _make_prune_splitter(tmp_path, max_chunk=600)
        with patch.object(
            splitter, "_build_chunk_list", side_effect=RuntimeError("chunking boom")
        ):
            with pytest.raises(RuntimeError, match="chunking boom"):
                splitter.process_file(src, force=True)
        assert [p.name for p in _chunk_series(tmp_path / "chunk", "page")] == before

    def test_non_forced_rerun_skips_and_keeps_files(self, tmp_path: Path) -> None:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path, max_chunk=200)
        old_count = splitter.process_file(src, force=True)
        assert old_count >= 1
        before = [p.name for p in _chunk_series(tmp_path / "chunk", "page")]
        assert splitter.process_file(src, force=False) == 0
        assert [p.name for p in _chunk_series(tmp_path / "chunk", "page")] == before


# ── TestEnglishMarkdownCharacterization ────────────────────────────────────────

_EN_MD_CHAR_CONTENT = (
    "# Alpha Section\n"
    "This fitting section is comfortably longer than the minimum chunk size.\n\n"
    "## Beta Oversized Section\n"
    + "The oversized section contains many sentences so that it exceeds the snippet maximum. "
    * 8
    + "\n\n### Tiny\n"
    "Too small to keep.\n\n"
    "## Gamma Fit\n"
    "Another fitting section that stays comfortably within the snippet maximum limit.\n"
)

_EN_MD_CHAR_BASELINE: list[tuple[str, str, str | None]] = [
    (
        "text",
        "# Alpha Section\nThis fitting section is comfortably longer than the minimum "
        "chunk size.",
        "",
    ),
    (
        "text",
        "## Beta Oversized Section\nThe oversized section contains many sentences so "
        "that it exceeds the snippet maximum. The oversized section contains many "
        "sentences so that it exceeds the snippet maximum. The oversized section "
        "contains many sentences so that it exceeds the snippet maximum. The "
        "oversized section contains many sentences so that it exceeds the snippet "
        "maximum. The oversized section contains many sentences so that it exceeds "
        "the snippet maximum.",
        "",
    ),
    (
        "text",
        "The oversized section contains many sentences so that it exceeds the "
        "snippet maximum. The oversized section contains many sentences so that it "
        "exceeds the snippet maximum. The oversized section contains many sentences "
        "so that it exceeds the snippet maximum.",
        "",
    ),
    (
        "text",
        "## Gamma Fit\nAnother fitting section that stays comfortably within the "
        "snippet maximum limit.",
        "",
    ),
]


class TestEnglishMarkdownCharacterization:
    """REQ-003: pin today's English .md heading chunk output byte-identical (behavior lock)."""

    def _write_md_crawl(self, tmp_path: Path, lang: str, content: str) -> None:
        payload = dict(_CRAWL_PAYLOAD_BASE)
        payload["url"] = "http://example.com/docs/README.md"
        payload["lang"] = lang
        payload["content"] = content
        payload["code_blocks"] = []
        (tmp_path / "rag-src" / "readme.json").write_bytes(orjson.dumps(payload))

    def _split(self, tmp_path: Path) -> list[tuple[str, str, str | None]]:
        splitter = _make_io_splitter(tmp_path)
        return splitter._build_chunk_list(
            _make_chunk_doc("http://example.com/README.md", _EN_MD_CHAR_CONTENT)
        )

    def test_english_markdown_snapshot_is_byte_identical(self, tmp_path: Path) -> None:
        assert self._split(tmp_path) == _EN_MD_CHAR_BASELINE

    def test_english_markdown_normalized_content_is_empty(self, tmp_path: Path) -> None:
        assert all(norm == "" for _, _, norm in self._split(tmp_path))

    def test_english_markdown_sub_min_chunk_section_is_dropped(
        self, tmp_path: Path
    ) -> None:
        assert all("Tiny" not in content for _, content, _ in self._split(tmp_path))

    def test_english_markdown_strategy_pin_is_heading(self, tmp_path: Path) -> None:
        splitter = _make_io_splitter(tmp_path)
        self._write_md_crawl(tmp_path, "en", _EN_MD_CHAR_CONTENT)
        assert splitter.process_all(force=True) >= 1
        chunk_files = sorted((tmp_path / "rag-src" / "chunk").glob("*.json"))
        assert chunk_files
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert data["chunking_strategy"] == "heading"


# ── TestJapaneseMarkdownChunking ───────────────────────────────────────────────

_JA_MD_FIT_SECTION = (
    "# First Section\n"
    "これは日本語の見出し内セクションです。固定長で、四十字を超える十分な本文を含みます。"
)
_JA_MD_OVERSIZED_BODY = (
    "これは日本語の過大セクションです。文を繰り返して六百字を超えます。" * 25
)
_JA_MD_OVERSIZED_SECTION = "## Second Section\n" + _JA_MD_OVERSIZED_BODY
_JA_MD_CONTENT = _JA_MD_FIT_SECTION + "\n\n" + _JA_MD_OVERSIZED_SECTION


class TestJapaneseMarkdownChunking:
    """REQ-004: ja .md sources must follow Japanese chunking semantics with normalized pairs."""

    def _split(
        self, tmp_path: Path
    ) -> tuple[ChunkSplitter, list[tuple[str, str, str | None]]]:
        splitter = _make_io_splitter(tmp_path)
        triples = splitter._build_chunk_list(
            _make_chunk_doc("http://example.com/README.md", _JA_MD_CONTENT, lang="ja")
        )
        return splitter, triples

    def test_ja_oversized_section_is_segmented_by_japanese_rules(
        self, tmp_path: Path
    ) -> None:
        splitter, triples = self._split(tmp_path)
        expected = splitter._chunk_japanese(_JA_MD_OVERSIZED_SECTION)
        assert len(expected) > 1
        assert triples[1:] == [("text", orig, norm) for orig, norm in expected]

    def test_ja_oversized_chunks_carry_non_empty_normalized(
        self, tmp_path: Path
    ) -> None:
        _, triples = self._split(tmp_path)
        assert triples[1:]
        assert all(norm for _, _, norm in triples[1:])

    def test_ja_in_section_stays_whole_but_carries_normalized(
        self, tmp_path: Path
    ) -> None:
        splitter, triples = self._split(tmp_path)
        expected_norm = splitter._normalize_ja_sentence(
            re.sub(r"\n{3,}", "\n\n", normalize_unicode(_JA_MD_FIT_SECTION)).strip()
        )
        assert expected_norm
        assert triples[0] == ("text", _JA_MD_FIT_SECTION, expected_norm)

    def test_ja_markdown_strategy_pin_is_heading(self, tmp_path: Path) -> None:
        splitter = _make_io_splitter(tmp_path)
        payload = dict(_CRAWL_PAYLOAD_BASE)
        payload["url"] = "http://example.com/docs/README.md"
        payload["lang"] = "ja"
        payload["content"] = _JA_MD_CONTENT
        payload["code_blocks"] = []
        (tmp_path / "rag-src" / "readme.json").write_bytes(orjson.dumps(payload))
        assert splitter.process_all(force=True) >= 1
        chunk_files = sorted((tmp_path / "rag-src" / "chunk").glob("*.json"))
        assert chunk_files
        for cf in chunk_files:
            data = orjson.loads(cf.read_bytes())
            assert data["chunking_strategy"] == "heading"


# ── TestAtomicChunkWrite (ragrev017 REQ-001..REQ-005 / AC-1..AC-5) ─────────────


class TestAtomicChunkWrite:
    """A document's chunk set is all-or-nothing: temp writes then sentinel-last publish.

    Red before the fix: a write error leaves a gapped set whose sentinel skips the
    next non-forced run. Characterization: write-error cleanup+regenerate (a/b),
    publish-order and publish-error cleanup (c), leftover temp removal (d),
    success-path unchanged (e).
    """

    _FIVE_CHUNKS: list[tuple[str, str, str | None]] = [
        ("text", f"word{i} " * 40, "") for i in range(5)
    ]

    def test_write_error_leaves_no_output_and_regenerates(self, tmp_path: Path) -> None:
        # AC-1: a write error for one chunk removes this run's partial output.
        # AC-2: a non-forced rerun regenerates the full set.
        src = _write_prune_src(tmp_path, "atomic", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes(fail_on=3):
                with pytest.raises(OSError):
                    splitter.process_file(src, force=False)
            chunk_dir = tmp_path / "chunk"
            assert _chunk_series(chunk_dir, "atomic") == []
            assert [p.name for p in chunk_dir.glob("atomic-*.json.tmp")] == []
            count = splitter.process_file(src, force=False)
        assert count == 5
        series = _chunk_series(chunk_dir, "atomic")
        assert len(series) == 5
        assert _series_indices(series) == [f"{i:04d}" for i in range(5)]

    def test_process_all_logs_one_error_on_write_failure(self, tmp_path: Path) -> None:
        # AC-1: the failure is logged once at error level by process_all.
        import sys

        _write_prune_src(tmp_path, "logged", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        mod = sys.modules[type(splitter).__module__]
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes(fail_on=3):
                with patch.object(mod, "logger") as mock_logger:
                    result = splitter.process_all()
        assert result == 0
        mock_logger.exception.assert_called_once()

    def test_sentinel_published_last_and_publish_error_cleans_up(
        self, tmp_path: Path
    ) -> None:
        # AC-3: the -0000 sentinel is published last; a publish-step error cleans up.
        src = _write_prune_src(tmp_path, "order", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        order: list[str] = []
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_os_replace(order):
                splitter.process_file(src, force=False)
        chunk_order = [name for name in order if name.endswith(".json")]
        assert chunk_order[-1].endswith("-0000.json")
        assert chunk_order[0].endswith("-0004.json")
        # The pointer rename is the activation step and comes last.
        assert order[-1].endswith("order.active")

        # publish-step OSError variant: cleanup removes published finals + remaining temps
        chunk_dir = tmp_path / "chunk"
        order.clear()
        src2 = _write_prune_src(tmp_path, "puberr", _LONG_SINGLE)
        splitter2 = _make_prune_splitter(tmp_path)
        with patch.object(
            splitter2, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes():
                with _patch_os_replace(order, fail_on=3):
                    with pytest.raises(OSError):
                        splitter2.process_file(src2, force=False)
        assert [p.name for p in chunk_dir.glob("puberr-*.json.tmp")] == []
        assert _chunk_series(chunk_dir, "puberr") == []

    def test_leftover_temp_removed_by_next_run(self, tmp_path: Path) -> None:
        # AC-4: a leftover {stem}-*.json.tmp from a crashed run is removed before writing.
        chunk_dir = tmp_path / "chunk"
        chunk_dir.mkdir(parents=True)
        leftover = chunk_dir / "lefty-0002.json.tmp"
        leftover.write_bytes(orjson.dumps({"chunk_index": 2}))
        src = _write_prune_src(tmp_path, "lefty", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes():
                assert splitter.process_file(src, force=False) == 5
        assert not leftover.exists()
        assert [p.name for p in chunk_dir.glob("lefty-*.json.tmp")] == []
        assert len(_chunk_series(chunk_dir, "lefty")) == 5

    def test_success_path_names_contents_and_return_unchanged(
        self, tmp_path: Path
    ) -> None:
        # AC-5: the success path still writes the same names/contents and returns the count.
        src = _write_prune_src(tmp_path, "success", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes():
                count = splitter.process_file(src, force=False)
        assert count == 5
        series = _chunk_series(tmp_path / "chunk", "success")
        assert len(series) == 5
        for i, path in enumerate(series):
            assert orjson.loads(path.read_bytes())["chunk_index"] == i
        assert [p.name for p in tmp_path.glob("success-*.json.tmp")] == []


class _CaptureHandler(logging.Handler):
    """Capture LogRecords emitted on a module logger without caplog."""

    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


class TestDiscardOwnership:
    """Discard accumulator boundary and accumulation contract (chunkrev009 REQ-004).

    Pins the documented reset-boundary contract before the ownership move: totals
    are valid only between the reset in _build_chunk_list and the process_file
    report, and a directly called chunker accumulates across calls.
    """

    def test_reset_boundary_second_call_reports_only_its_own_discards(self) -> None:
        splitter = _make_splitter()
        doc1 = _make_chunk_doc("http://example.com/a", content="short")
        assert splitter._build_chunk_list(doc1) == []
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == 5
        doc2 = _make_chunk_doc("http://example.com/b", content="tiny")
        assert splitter._build_chunk_list(doc2) == []
        # The reset inside _build_chunk_list makes the second call's totals
        # reflect only its own discards, not the first call's.
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == 4

    def test_direct_chunker_call_accumulates_across_calls(self) -> None:
        splitter = _make_splitter()
        assert splitter._chunk_code("aaa") == []
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == 3
        assert splitter._chunk_code("ddddd") == []
        # Documented contract: a chunker called directly (no _build_chunk_list
        # reset between calls) accumulates; totals are valid only between the
        # reset and the process_file report.
        assert splitter._discarded_count == 2
        assert splitter._discarded_chars == 8

    def test_reproduction_5_30_5_records_true_dropped_chars(self) -> None:
        # chunkrev002 REQ-002/REQ-003 reproduction (blocks 5/30/5, sep "\n\n",
        # min_chunk 10, max_chunk 18): the old length-diff basis recorded 3,
        # masking the true dropped item of 5 characters; the callback basis
        # records 5.
        splitter = ChunkSplitter(
            config={
                "rag_src_dir": "",
                "min_chunk": 10,
                "max_chunk": 18,
                "chunk_overlap": 0,
                "en_stopwords": [],
                "ja_stop_pos": [],
                "md_index_enable": False,
                "md_snippet_max_chars": 600,
            }
        )
        assert splitter._chunk_code("\n\n".join(["a" * 5, "b" * 30, "c" * 5])) == [
            "b" * 18,
            "b" * 12 + "\n\n" + "c" * 5,
        ]
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == 5

    def test_japanese_finalize_buffer_drop_is_recorded(self) -> None:
        # chunkrev001 REQ-001: the Japanese empty-result drop in finalize_buffer
        # is recorded through the host hook, so the boundary contract holds for
        # the ja path as well.
        splitter = _make_splitter()
        text = "短いテキスト"
        doc = _make_chunk_doc("http://example.com/ja", content=text, lang="ja")
        assert splitter._build_chunk_list(doc) == []
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == len(text)

    def test_counters_and_hook_are_owned_by_chunk_splitter(self) -> None:
        # chunkrev009 REQ-001/REQ-004, written after the seq 01/02 edits: the
        # English mixin keeps only the hook contract annotation, while
        # ChunkSplitter declares both counters and owns both methods.
        assert "_discarded_count" not in ChunkEnglishMixin.__dict__
        assert "_discarded_chars" not in ChunkEnglishMixin.__dict__
        assert "_discarded_count" in ChunkSplitter.__annotations__
        assert "_discarded_chars" in ChunkSplitter.__annotations__
        assert callable(getattr(ChunkSplitter, "_record_discard", None))
        assert callable(getattr(ChunkSplitter, "_reset_discard_counters", None))


class TestDiscardLogging:
    """Size-rule discard is observable via a per-file log record (ragcrv004)."""

    def _run_capture(
        self,
        tmp_path: Path,
        *,
        lang: str,
        content: str,
        url: str,
        code_blocks: list[str] | None = None,
        min_chunk: int = 100,
        max_chunk: int = 1000,
    ) -> tuple[int, list[logging.LogRecord]]:
        import json

        import rag.ingestion.chunk_splitter as chunk_splitter_module

        data = _make_crawl_json(lang=lang, content=content, url=url)
        data["code_blocks"] = code_blocks or []
        src = tmp_path / "discard-src.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        (tmp_path / "chunk").mkdir(exist_ok=True)
        cfg = dict(_CRAWL_CONFIG)
        cfg["rag_src_dir"] = str(tmp_path)
        cfg["min_chunk"] = min_chunk
        cfg["max_chunk"] = max_chunk
        cfg["en_stopwords"] = []
        cfg["ja_stop_pos"] = []
        chunker = ChunkSplitter(config=cfg)
        handler = _CaptureHandler()
        chunk_splitter_module.logger.addHandler(handler)
        try:
            written = chunker.process_file(src, force=True)
        finally:
            chunk_splitter_module.logger.removeHandler(handler)
        return written, handler.records

    @staticmethod
    def _discards(records: list[logging.LogRecord]) -> list[logging.LogRecord]:
        return [
            r
            for r in records
            if getattr(r, "discard_reason", None) == "below_min_chunk"
        ]

    @staticmethod
    def _int(record: logging.LogRecord, name: str, default: int = 0) -> int:
        """Read a structured extra field set via logger extra= (not a LogRecord attr)."""
        return getattr(record, name, default)

    def test_T_001_below_min_chunk_english_logs_warning(self, tmp_path: Path) -> None:
        written, records = self._run_capture(
            tmp_path,
            lang="en",
            content="Short English note.",
            url="http://example.com/en.txt",
        )
        assert written == 0
        disc = self._discards(records)
        assert len(disc) == 1
        rec = disc[0]
        assert rec.levelno == logging.WARNING
        assert self._int(rec, "discarded_count") >= 1
        assert self._int(rec, "discarded_chars") > 0
        assert "discarded" in rec.getMessage()
        # REQ-004: no document content in the message.
        assert "Short English note." not in rec.getMessage()

    def test_T_002_below_min_chunk_markdown_logs_warning(self, tmp_path: Path) -> None:
        written, records = self._run_capture(
            tmp_path,
            lang="en",
            content="# Heading\n\nTiny body.",
            url="http://example.com/doc.md",
        )
        assert written == 0
        disc = self._discards(records)
        assert len(disc) == 1
        rec = disc[0]
        assert rec.levelno == logging.WARNING
        assert self._int(rec, "discarded_chars") > 0
        assert "Tiny body." not in rec.getMessage()

    def test_T_003_short_code_block_logs_discard(self, tmp_path: Path) -> None:
        written, records = self._run_capture(
            tmp_path,
            lang="en",
            content="",
            url="http://example.com/code.txt",
            code_blocks=["x" * 10],
        )
        disc = self._discards(records)
        assert len(disc) == 1
        rec = disc[0]
        assert self._int(rec, "discarded_count") >= 1
        assert self._int(rec, "discarded_chars") > 0

    def test_T_004_kept_and_discarded_logs_info(self, tmp_path: Path) -> None:
        big = "A" * 200
        written, records = self._run_capture(
            tmp_path,
            lang="en",
            content=f"# Big\n\n{big}\n\n# Small\n\nTiny",
            url="http://example.com/mixed.md",
        )
        assert written == 1
        disc = self._discards(records)
        assert len(disc) == 1
        rec = disc[0]
        assert rec.levelno == logging.INFO
        assert self._int(rec, "discarded_count") >= 1
        assert self._int(rec, "discarded_chars") > 0
        assert "Tiny" not in rec.getMessage()

    def test_T_005_below_min_chunk_japanese_logs_warning(self, tmp_path: Path) -> None:
        # chunkrev001 REQ-001/REQ-002: the ja path reaches the discard-report
        # gate; the recorded reason keeps the existing below_min_chunk vocabulary.
        text = "短いテキスト"
        written, records = self._run_capture(
            tmp_path,
            lang="ja",
            content=text,
            url="http://example.com/ja.txt",
        )
        assert written == 0
        disc = self._discards(records)
        assert len(disc) == 1
        rec = disc[0]
        assert rec.levelno == logging.WARNING
        assert self._int(rec, "discarded_count") == 1
        assert self._int(rec, "discarded_chars") == len(text)
        # REQ-004: no document content in the message.
        assert text not in rec.getMessage()


class TestRunAllAndMainExitStatus:
    """run_all aggregate counts, distinct-exception logging, main exit-status.

    Covers ragcrv007 REQ-001 (run_all counts + reason mapping), REQ-002
    (distinct exception class logged per failed file), REQ-003 (main exit
    status) and REQ-004 (continue-after-failure policy).
    """

    _FIVE_CHUNKS: list[tuple[str, str, str | None]] = [
        ("text", f"word{i} " * 40, "") for i in range(5)
    ]

    def test_run_all_counts_processed_and_failed_with_storage_reason(
        self, tmp_path: Path
    ) -> None:
        # One valid file (processed) + one write-failing file (failed -> STORAGE_FAILED).
        _write_prune_src(tmp_path, "ok", _LONG_SINGLE)
        _write_prune_src(tmp_path, "boom", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        mod = sys.modules[type(splitter).__module__]
        handler = _CaptureHandler()
        mod.logger.addHandler(handler)
        try:
            with patch.object(
                splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
            ):
                with _patch_write_bytes(fail_on=3):
                    result = splitter.run_all()
        finally:
            mod.logger.removeHandler(handler)
        assert result.processed == 1
        assert result.failed == 1
        assert result.skipped == 0
        failed_path = next(p for p in result.failures if p.name == "boom.json")
        assert result.failures[failed_path] == IngestionFailureReason.STORAGE_FAILED
        error_records = [r for r in handler.records if r.levelno == logging.ERROR]
        assert len(error_records) == 1
        assert error_records[0].exc_info is not None
        assert error_records[0].exc_info[0] is OSError

    def test_run_all_classifies_already_chunked_as_skipped(
        self, tmp_path: Path
    ) -> None:
        # A file whose generation is active and valid is skipped under force=False.
        _write_prune_src(tmp_path, "skipme", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        assert splitter.run_all().processed == 1
        result = _make_prune_splitter(tmp_path).run_all()
        assert result.skipped == 1
        assert result.processed == 0
        assert result.failed == 0
        assert result.failures == {}

    def test_run_all_continues_after_one_failure(self, tmp_path: Path) -> None:
        # AC: one failing file does not stop the remaining file from processing.
        _write_prune_src(tmp_path, "ok", _LONG_SINGLE)
        _write_prune_src(tmp_path, "boom", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path)
        with patch.object(
            splitter, "_build_chunk_list", return_value=list(self._FIVE_CHUNKS)
        ):
            with _patch_write_bytes(fail_on=3):
                result = splitter.run_all()
        assert result.processed == 1
        assert result.failed == 1
        assert len(_chunk_series(tmp_path / "chunk", "ok")) == 5
        assert _chunk_series(tmp_path / "chunk", "boom") == []

    def test_main_returns_nonzero_when_any_file_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import rag.ingestion.chunk_splitter as cs

        monkeypatch.setattr(sys, "argv", ["chunk_splitter"])
        monkeypatch.setattr(
            cs.ConfigLoader,
            "load",
            lambda *names: {
                "rag_src_dir": str(tmp_path),
                "min_chunk": 40,
                "max_chunk": 500,
                "en_stopwords": [],
                "ja_stop_pos": [],
            },
        )
        _write_prune_src(tmp_path, "boom", _LONG_SINGLE)
        with patch.object(
            cs.ChunkSplitter,
            "_build_chunk_list",
            return_value=list(self._FIVE_CHUNKS),
        ):
            with patch.object(Path, "write_bytes", side_effect=OSError("disk down")):
                exit_code = cs.main()
        assert exit_code == 1

    def test_main_returns_zero_when_all_skipped(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import rag.ingestion.chunk_splitter as cs

        monkeypatch.setattr(sys, "argv", ["chunk_splitter"])
        monkeypatch.setattr(
            cs.ConfigLoader,
            "load",
            lambda *names: {
                "rag_src_dir": str(tmp_path),
                "min_chunk": 40,
                "max_chunk": 500,
                "en_stopwords": [],
                "ja_stop_pos": [],
            },
        )
        _write_prune_src(tmp_path, "skipme", _LONG_SINGLE)
        (tmp_path / "chunk").mkdir(exist_ok=True)
        (tmp_path / "chunk" / "skipme-0000.json").write_bytes(orjson.dumps({}))
        assert cs.main() == 0


# ── TestNormalizationFailureIngest (adrr008 REQ-001) ────────────────────────────

_JA_FAILURE_PAGE = "これは正規化失敗マーカーを含む日本語の本文です。" * 20
_JA_FAILURE_OTHER = "別の日本語の本文です。この側は正規化に成功します。" * 20


class TestNormalizationFailureIngest:
    """A tokenizer failure on the Japanese normalization path fails one source only.

    Covers ADR-009 INV-05 / INV-08 (adrr008 REQ-001): the failing source writes no chunk
    file, its pre-existing chunk series is untouched, and the other sources of the same
    run are still processed with unchanged ``content``.
    """

    _FAIL_MARKER = "正規化失敗マーカー"

    def test_normalization_failure_produces_no_chunks(self, tmp_path: Path) -> None:
        src_page = tmp_path / "page.json"
        src_other = tmp_path / "other.json"
        src_page.write_bytes(
            orjson.dumps(
                _make_crawl_json(
                    lang="ja", content=_JA_FAILURE_PAGE, url="http://example.com/page"
                )
            )
        )
        src_other.write_bytes(
            orjson.dumps(
                _make_crawl_json(
                    lang="ja",
                    content=_JA_FAILURE_OTHER,
                    url="http://example.com/other",
                )
            )
        )

        control = _make_prune_splitter(tmp_path, max_chunk=600)
        control_run = control.run_all(force=True)
        assert control_run.processed == 2
        before = _chunk_series(tmp_path / "chunk", "page")
        assert before
        before_bytes = {p.name: p.read_bytes() for p in before}
        control_other_content = {
            p.name: read_chunk_json(p).content
            for p in _chunk_series(tmp_path / "chunk", "other")
        }
        assert control_other_content

        injected = _make_prune_splitter(tmp_path, max_chunk=600)
        with patch.object(injected, "_tokenizer", _RaisingTokenizer(self._FAIL_MARKER)):
            result = injected.run_all(force=True)

        assert result.failed == 1
        assert result.skipped == 0
        assert result.processed == 1
        assert result.failures == {src_page: IngestionFailureReason.UNEXPECTED_FAILURE}
        after = _chunk_series(tmp_path / "chunk", "page")
        assert after == before
        assert {p.name: p.read_bytes() for p in after} == before_bytes
        assert list((tmp_path / "chunk").glob("*.json.tmp")) == []
        # The other source rebuilt successfully: same content, possibly a new generation.
        assert sorted(
            read_chunk_json(p).content
            for p in _chunk_series(tmp_path / "chunk", "other")
        ) == sorted(control_other_content.values())

    def test_normalization_failure_raises_tokenization_error_with_cause(
        self, tmp_path: Path
    ) -> None:
        """The RuntimeError of the tokenizer is converted, keeping it as the cause."""
        splitter = _make_prune_splitter(tmp_path, max_chunk=600)
        with (
            patch.object(splitter, "_tokenizer", _RaisingTokenizer(self._FAIL_MARKER)),
            pytest.raises(TokenizationError, match="Sudachi tokenize error") as excinfo,
        ):
            splitter._normalize_ja_sentence(f"本文に{self._FAIL_MARKER}を含む。")
        assert isinstance(excinfo.value.__cause__, RuntimeError)


# ── TestTokenizerIndependence (adrr008 REQ-002) ────────────────────────────────

_JA_INDEPENDENCE_TEXT = "日本語の本文です。次の文も日本語です。" * 8


class TestTokenizerIndependence:
    """Normalization settings change the normalized text; the original text does not.

    Covers ADR-009 INV-08 (adrr008 REQ-002): the original chunk text the LLM-facing
    path reads is independent of the tokenizer's normalization settings.
    """

    _STOP_POS = "助詞"

    def test_content_unchanged_across_normalization_settings(self) -> None:
        morphemes = [
            _StubMorpheme(self._STOP_POS, "は"),
            _StubMorpheme("名詞", "日本語"),
        ]
        mixin_default = _make_ja_mixin(_min_chunk=20, _max_chunk=120)
        mixin_filtered = _make_ja_mixin(
            _min_chunk=20,
            _max_chunk=120,
            ja_stop_pos=frozenset({self._STOP_POS}),
        )
        with patch.object(mixin_default, "_tokenizer", _FixedTokenizer(morphemes)):
            pairs_default = mixin_default._chunk_japanese(_JA_INDEPENDENCE_TEXT)
        with patch.object(mixin_filtered, "_tokenizer", _FixedTokenizer(morphemes)):
            pairs_filtered = mixin_filtered._chunk_japanese(_JA_INDEPENDENCE_TEXT)

        assert len(pairs_default) >= 2
        assert [original for original, _ in pairs_default] == [
            original for original, _ in pairs_filtered
        ]
        norm_default = [norm for _, norm in pairs_default]
        norm_filtered = [norm for _, norm in pairs_filtered]
        assert norm_default != norm_filtered


# ── Generation-scoped layout: names, manifest, pointer (ragrem006) ─────────────


class TestGenerationScopedLayout:
    """The writer publishes {stem}-{gen}-{idx}.json, a manifest, and an active pointer."""

    def _build(self, tmp_path: Path) -> tuple[ChunkSplitter, Path, int]:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        splitter = _make_prune_splitter(tmp_path, max_chunk=200)
        return splitter, src, splitter.process_file(src, force=True)

    def test_names_manifest_and_pointer(self, tmp_path: Path) -> None:
        _, _, count = self._build(tmp_path)
        chunk_dir = tmp_path / "chunk"
        generation_id = (chunk_dir / "page.active").read_text().strip()

        assert re.fullmatch(r"[0-9a-f]{16}", generation_id)
        files = sorted(chunk_dir.glob(f"page-{generation_id}-*.json"))
        assert [f.name for f in files] == [
            f"page-{generation_id}-{i:04d}.json" for i in range(count)
        ]
        manifest = orjson.loads(
            (chunk_dir / f"page-{generation_id}.manifest").read_bytes()
        )
        assert manifest["generation_id"] == generation_id
        assert manifest["expected_count"] == count
        assert [e["name"] for e in manifest["files"]] == [f.name for f in files]
        assert all(len(e["sha256"]) == 64 for e in manifest["files"])
        assert {read_chunk_json(f).generation_id for f in files} == {generation_id}

    def test_non_forced_rerun_of_an_active_generation_is_skipped(
        self, tmp_path: Path
    ) -> None:
        splitter, src, _ = self._build(tmp_path)

        assert splitter.process_file(src, force=False) == 0

    def test_a_broken_active_generation_is_rebuilt_without_force(
        self, tmp_path: Path
    ) -> None:
        splitter, src, count = self._build(tmp_path)
        chunk_dir = tmp_path / "chunk"
        generation_id = (chunk_dir / "page.active").read_text().strip()
        next(iter(chunk_dir.glob(f"page-{generation_id}-*.json"))).unlink()

        assert splitter.process_file(src, force=False) == count

    def test_forced_rebuild_of_changed_content_replaces_the_generation(
        self, tmp_path: Path
    ) -> None:
        splitter, src, _ = self._build(tmp_path)
        chunk_dir = tmp_path / "chunk"
        old = (chunk_dir / "page.active").read_text().strip()
        src.write_bytes(
            orjson.dumps(
                _make_crawl_json(
                    lang="en",
                    content=_LONG_SINGLE + " One more sentence for a new generation.",
                    url="http://example.com/page",
                )
            )
        )

        assert splitter.process_file(src, force=True) >= 1

        new = (chunk_dir / "page.active").read_text().strip()
        assert new != old
        assert not list(chunk_dir.glob(f"page-{old}-*"))


# ── TestMarkdownHeadingSizeRule (chunkrev001 REQ-001..REQ-003 / AC-1, AC-2) ─────


class TestMarkdownHeadingSizeRule:
    """Heading sections within md_snippet_max_chars are written whole even above max_chunk."""

    # Shipped state: _CRAWL_CONFIG omits md_snippet_max_chars, so the default
    # 600 applies against max_chunk 500 with md_index_enable off.

    def _write_crawl_json(self, tmp_path: Path, payload: dict) -> Path:
        stem = Path(payload["url"]).name.replace("/", "_").replace(".", "_")
        path = tmp_path / "rag-src" / f"{stem}.json"
        path.write_bytes(orjson.dumps(payload))
        return path

    def test_section_in_exempt_window_is_one_heading_chunk(
        self, tmp_path: Path
    ) -> None:
        """A 561-character section (between max_chunk 500 and 600) is one whole chunk (REQ-001)."""
        splitter = _make_io_splitter(tmp_path)
        section = "# Heading\n" + ("alpha beta gamma delta. " * 23)
        assert 500 < len(section.strip()) <= 600
        doc = _make_chunk_doc(url="http://example.com/page.md", content=section)
        chunks = splitter._build_chunk_list(doc)
        # One chunk equal to the whole section: the language fallback would have
        # split this multi-sentence paragraph into several chunks, so the fixture
        # fails if the emission test compares against max_chunk instead.
        assert len(chunks) == 1
        chunk_type, content, normalized = chunks[0]
        # The heading path tags every triple with the "text" chunk-type marker.
        assert chunk_type == "text"
        assert content == section.strip()
        assert normalized == ""

    def test_section_above_cap_is_split_and_every_chunk_fits_max_chunk(
        self, tmp_path: Path
    ) -> None:
        """A 634-character section falls back to the language chunker, capped at 500 (REQ-002)."""
        splitter = _make_io_splitter(tmp_path)
        section = "# Heading\n" + ("alpha beta gamma delta. " * 26)
        assert len(section) > 600
        doc = _make_chunk_doc(url="http://example.com/page.md", content=section)
        chunks = splitter._build_chunk_list(doc)
        assert len(chunks) >= 2
        assert all(len(content) <= 500 for _, content, _ in chunks)

    def test_written_payload_carries_heading_strategy(self, tmp_path: Path) -> None:
        """process_all writes the exempt-window section as one chunk with strategy heading."""
        splitter = _make_io_splitter(tmp_path)
        section = "# Heading\n" + ("alpha beta gamma delta. " * 23)
        payload = dict(_CRAWL_PAYLOAD_BASE)
        payload["url"] = "http://example.com/page.md"
        payload["content"] = section
        payload["code_blocks"] = []
        self._write_crawl_json(tmp_path, payload)
        total = splitter.process_all(force=True)
        assert total == 1
        chunk_dir = tmp_path / "rag-src" / "chunk"
        chunk_files = sorted(chunk_dir.glob("*.json"))
        assert len(chunk_files) == 1
        data = orjson.loads(chunk_files[0].read_bytes())
        assert data["chunking_strategy"] == "heading"
        assert data["content"] == section.strip()


# ── TestEnglishSentenceSplitRule (chunkrev004 REQ-004 / AC-3) ──────────────────


class TestEnglishSentenceSplitRule:
    """_split_sentences_en is a deliberate second rule: no overlap between pieces, oversized sentences kept whole, min_chunk applied afterwards by _chunk_english."""

    _MIN_CHUNK = 40
    _MAX_CHUNK = 500
    _OVERLAP = 50
    _P1 = "x" * 300
    _P2 = "y" * 300
    _SENTENCE = "This is a long enough sentence for min chunk checks."
    _SHORT_FIRST = "Tiny lead sentence."

    def _splitter(self) -> ChunkSplitter:
        return _make_splitter()

    def test_sentence_pieces_have_no_overlap_prefix(self) -> None:
        """Sentence-derived chunks start at the sentence boundary while a paragraph-derived chunk of the same document carries the overlap prefix (REQ-004)."""
        splitter = self._splitter()
        paragraph = " ".join([self._SENTENCE] * 10)
        assert len(paragraph) > self._MAX_CHUNK
        content = "\n\n".join([self._P1, self._P2, paragraph])
        doc = _make_chunk_doc(url="http://example.com/page", content=content)
        chunks = splitter._build_chunk_list(doc)
        # Chunk 1 is paragraph-derived: the emit+overlap branch prefixes the
        # tail of the previous buffer, so it starts with _P1's last 50 chars.
        paragraph_chunk = chunks[1][1]
        assert paragraph_chunk == self._P1[-self._OVERLAP :] + "\n" + self._P2
        # Chunks 2 and 3 come from the sentence loop: no prefix, first piece
        # starts exactly at the sentence boundary.
        pieces = [c for _, c, _ in chunks[2:]]
        assert pieces[0] == " ".join([self._SENTENCE] * 9)
        assert pieces[-1] == self._SENTENCE
        assert not pieces[0].startswith(self._P2[-self._OVERLAP :])

    def test_oversized_sentence_is_kept_whole(self) -> None:
        """A single sentence longer than max_chunk is emitted whole, exceeding max_chunk."""
        splitter = self._splitter()
        sentence = "q" * 700
        doc = _make_chunk_doc(url="http://example.com/page", content=sentence)
        chunks = splitter._build_chunk_list(doc)
        assert len(chunks) == 1
        assert chunks[0][1] == sentence

    def test_short_sentence_piece_is_dropped_by_the_post_filter(self) -> None:
        """The min_chunk rule applies after the sentence loop in _chunk_english on the stopword-stripped length and counts the drop."""
        splitter = self._splitter()
        # The short lead sentence cannot fit the next sentence inside max_chunk,
        # so the loop emits it as its own piece before the long one.
        content = self._SHORT_FIRST + " " + "z" * 481
        doc = _make_chunk_doc(url="http://example.com/page", content=content)
        chunks = splitter._build_chunk_list(doc)
        assert [c for _, c, _ in chunks] == ["z" * 481]
        assert splitter._discarded_count == 1
        assert splitter._discarded_chars == len(self._SHORT_FIRST)


# ── TestCrawlToChunkCarrier (chunkrev005 REQ-003 / AC-3) ──────────────────────


class TestCrawlToChunkCarrier:
    """The carrier conversion sets the documented placeholders; no splitter output depends on them."""

    _CONTENT = "x" * 100

    def _crawl(self, url: str) -> CrawlDocument:
        return CrawlDocument(
            url=url,
            title="Test Page",
            lang="en",
            fetched_at="2026-01-01T00:00:00Z",
            content=self._CONTENT,
            code_blocks=[],
            etag=None,
            last_modified=None,
        )

    def test_carrier_carries_documented_placeholders(self) -> None:
        """Group (a): the carrier fields match the placeholders documented in rag_04 (REQ-001)."""
        carrier = _crawl_to_chunk_document(self._crawl("http://example.com/page"))
        assert carrier.chunking_strategy == "text"
        assert carrier.chunk_index == 0
        assert carrier.source_file == ""
        assert carrier.chunk_type == ""
        assert carrier.normalized_content is None
        assert carrier.generation_id == ""

    def test_build_chunk_list_ignores_placeholder_fields(self) -> None:
        """Group (b): two carriers differing only in placeholder fields produce identical _build_chunk_list output for a text source and a .md source (REQ-003)."""
        splitter = _make_splitter()
        for url in ("http://example.com/page", "http://example.com/page.md"):
            base = _crawl_to_chunk_document(self._crawl(url))
            variant = replace(
                base,
                chunking_strategy="other",
                chunk_index=7,
                source_file="other.json",
                chunk_type="code",
                normalized_content="n",
                generation_id="abc",
            )
            assert splitter._build_chunk_list(base) == splitter._build_chunk_list(
                variant
            )

    def test_written_payload_source_and_strategy(self, tmp_path: Path) -> None:
        """Group (c): the written payload takes source_file from the source file name and chunking_strategy from its own computation, not from the carrier (REQ-003)."""
        cases = [
            ("http://example.com/page", "text"),
            ("http://example.com/page.md", "heading"),
        ]
        for url, strategy in cases:
            # One isolated rag-src root per case so the generation state cannot
            # carry over between the text and .md sources.
            stem = Path(url).name.replace("/", "_").replace(".", "_")
            root = tmp_path / stem
            root.mkdir(parents=True, exist_ok=True)
            splitter = _make_io_splitter(root)
            payload = dict(_CRAWL_PAYLOAD_BASE)
            payload["url"] = url
            payload["content"] = self._CONTENT
            payload["code_blocks"] = []
            path = root / "rag-src" / f"{stem}.json"
            path.write_bytes(orjson.dumps(payload))
            splitter.process_all(force=True)
            chunk_files = sorted((root / "rag-src" / "chunk").glob("*.json"))
            assert len(chunk_files) == 1
            data = orjson.loads(chunk_files[0].read_bytes())
            assert data["source_file"] == path.name
            assert data["chunking_strategy"] == strategy


# ── TestSkipPath (chunkrev008 REQ-004) ────────────────────────────────────────


class TestSkipPath:
    """The skip decision needs only the pointer and the generation, not the source file."""

    def _first_run(self, tmp_path: Path) -> Path:
        src = _write_prune_src(tmp_path, "page", _LONG_SINGLE)
        assert _make_prune_splitter(tmp_path).run_all().processed == 1
        return src

    def test_skip_names_stem_and_generation_without_reading_the_source(
        self, tmp_path: Path
    ) -> None:
        """Group (a): exactly one INFO skip record naming the stem and the generation id (REQ-004)."""
        src = self._first_run(tmp_path)
        generation_id = read_pointer(tmp_path / "chunk", "page")
        assert generation_id is not None
        splitter = _make_prune_splitter(tmp_path)
        mod = sys.modules[type(splitter).__module__]
        handler = _CaptureHandler()
        mod.logger.addHandler(handler)
        try:
            with patch(
                "rag.ingestion.chunk_splitter.read_crawl_json",
                side_effect=ChunkFormatError("source file became unreadable"),
            ):
                assert splitter.process_file(src, force=False) == 0
        finally:
            mod.logger.removeHandler(handler)
        info = [r for r in handler.records if r.levelno == logging.INFO]
        assert len(info) == 1
        message = info[0].getMessage()
        assert "page" in message and generation_id in message
        assert not [r for r in handler.records if r.levelno == logging.ERROR]

    def test_invalid_source_with_active_generation_is_classified_skipped(
        self, tmp_path: Path
    ) -> None:
        """Group (b): an unreadable source whose generation stays active is skipped, not failed (REQ-004)."""
        src = self._first_run(tmp_path)
        src.write_bytes(b"{ not valid json")
        result = _make_prune_splitter(tmp_path).run_all()
        assert result.skipped == 1
        assert result.processed == 0
        assert result.failed == 0
        assert result.failures == {}

    def test_invalid_source_without_active_generation_is_classified_failed(
        self, tmp_path: Path
    ) -> None:
        """An unreadable source that must be read fails the run."""
        src = _write_prune_src(tmp_path, "broken", _LONG_SINGLE)
        src.write_bytes(b"{ not valid json")
        result = _make_prune_splitter(tmp_path).run_all()
        assert result.failed == 1
        assert result.skipped == 0
        assert list(result.failures) == [src]


class TestSkipAfterIngestion:
    """Ingestion moves chunk files to registered/; the source must stay skipped."""

    def _ingested(self, tmp_path: Path) -> tuple[ChunkSplitter, Path, list[Path]]:
        chunker = _make_io_splitter(tmp_path)
        rag_src = tmp_path / "rag-src"
        src = rag_src / "source.json"
        src.write_bytes(orjson.dumps(_CRAWL_WITH_MULTI_PARAGRAPHS))
        assert chunker.process_file(src, force=False) > 0
        registered = rag_src / "registered"
        registered.mkdir(exist_ok=True)
        chunk_files = sorted((rag_src / "chunk").glob("*.json"))
        return chunker, src, [p.rename(registered / p.name) for p in chunk_files]

    def test_ingested_source_is_skipped(self, tmp_path: Path) -> None:
        chunker, src, _ = self._ingested(tmp_path)

        assert chunker.process_file(src, force=False) == 0

    def test_missing_registered_file_rechunks(self, tmp_path: Path) -> None:
        chunker, src, moved = self._ingested(tmp_path)
        moved[0].unlink()

        assert chunker.process_file(src, force=False) > 0

    def test_force_writes_the_chunks_again(self, tmp_path: Path) -> None:
        chunker, src, moved = self._ingested(tmp_path)

        assert chunker.process_file(src, force=True) == len(moved)
        chunk_dir = tmp_path / "rag-src" / "chunk"
        assert all((chunk_dir / p.name).exists() for p in moved)
