"""tests/rag/ingestion/test_page_content.py

Characterization tests for the two classes that crawlrev011 merges into
`page_content.py`: `ContentExtractor` (title fallback, the `<pre>` length filter, and the
extract order) and `LanguageResolver` (the `resolve_lang` return shapes). The classes are
constructed directly, not through the facade, so each behavior is named by a test. No
network and no production paths. The single-owner test is added after document 06.
"""

from __future__ import annotations

import pytest
from rag.ingestion.crawler_utils import resolve_auto_lang
from rag.ingestion.page_content import ContentExtractor, LanguageResolver

pytestmark = pytest.mark.characterization

# Fixed min_chunk so the `<pre>` bound is the value the tests name.
_MIN_CHUNK = 40

# Japanese fixture over 100 characters, so the CJK-ratio branch is deterministic.
_JAPANESE_FIXTURE = (
    "日本語のテキストです。これはテストのために作成された文章です。"
    "一百文字以上あって、CJK判定が安定するように設計されています。"
    "日本語の文字が含まれているので、言語検出は明確に日本語と判断します。"
    "この文章は確実に一百文字を超えていて、検出が安定しています。"
)
# Short text: below the detection length, so the guard decides the answer.
_SHORT_TEXT = "短い日本語"


class TestContentExtractor:
    def test_title_falls_back_to_the_last_url_segment(self) -> None:
        """HTML without a `<title>` yields the last URL segment, not the whole URL."""
        extractor = ContentExtractor(_MIN_CHUNK)
        title, _, _ = extractor.extract_content(
            "<html><body><p>body</p></body></html>", "http://example.com/docs/page"
        )
        assert title == "page"

    def test_pre_blocks_are_filtered_at_the_min_chunk_bound(self) -> None:
        """A 39-character block is dropped; one of exactly 40 is returned."""
        extractor = ContentExtractor(_MIN_CHUNK)
        _, _, code_blocks = extractor.extract_content(
            f"<html><body><pre>{'x' * 39}</pre><pre>{'y' * 40}</pre></body></html>",
            "http://example.com/docs/page",
        )
        assert code_blocks == ["y" * 40]

    def test_body_text_excludes_the_code_blocks(self) -> None:
        """The `<pre>` decompose must run before text extraction, so code text is absent."""
        extractor = ContentExtractor(_MIN_CHUNK)
        # The block is long enough to pass the min_chunk filter, so its presence in the
        # returned text is what the order decides.
        code = "marker-code-" + "x" * 40
        _, text, code_blocks = extractor.extract_content(
            f"<html><body><pre>{code}</pre><p>marker-text</p></body></html>",
            "http://example.com/docs/page",
        )
        assert code_blocks == [code]
        assert code not in text
        assert "marker-text" in text


class TestLanguageResolver:
    def test_auto_short_text_yields_english(self) -> None:
        """Short text is below the detection length, so the auto hint yields 'en'."""
        assert LanguageResolver().resolve_lang(_SHORT_TEXT, "auto") == "en"

    def test_auto_long_japanese_text_yields_japanese(self) -> None:
        """A long text with a CJK ratio above the threshold yields 'ja'."""
        assert LanguageResolver().resolve_lang(_JAPANESE_FIXTURE, "auto") == "ja"

    def test_non_auto_hint_is_returned_unchanged_for_short_text(self) -> None:
        """A given hint is kept when the text is too short to detect."""
        assert LanguageResolver().resolve_lang(_SHORT_TEXT, "ja") == "ja"

    def test_single_owner_reproduces_the_auto_answers(self) -> None:
        """resolve_auto_lang is the single owner both call sites read.

        The resolver's auto branch and the persister's auto branch both call it, so
        the short-text answer here is the value the persister path yields. The answer
        depends on detect_lang's length guard: removing the guard makes the short text
        resolve to 'ja' and this test fails.
        """
        resolver = LanguageResolver()
        assert resolve_auto_lang(_SHORT_TEXT) == resolver.resolve_lang(
            _SHORT_TEXT, "auto"
        )
        assert resolve_auto_lang(_JAPANESE_FIXTURE) == resolver.resolve_lang(
            _JAPANESE_FIXTURE, "auto"
        )
        assert resolve_auto_lang(_SHORT_TEXT) == "en"
