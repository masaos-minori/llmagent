#!/usr/bin/env python3
"""scripts/rag/ingestion/page_content.py — page content extraction and language resolution.

ContentExtractor and LanguageResolver, merged from the two single-class wrapper modules.
"""

from __future__ import annotations

from bs4 import BeautifulSoup

from rag.ingestion.crawler_utils import detect_lang, extract_text
from rag.utils import MIN_TEXT_LENGTH_FOR_DETECTION


class ContentExtractor:
    """Owns HTML content extraction: title, body text, code blocks."""

    def __init__(self, min_chunk: int = 0) -> None:
        self._min_chunk = min_chunk

    def extract_content(self, html: str, url: str) -> tuple[str, str, list[str]]:
        """Return (title, body text, code blocks) extracted from HTML."""
        soup = BeautifulSoup(html, "lxml")
        title = soup.title.get_text(strip=True) if soup.title else url.split("/")[-1]
        code_blocks = self.extract_code_blocks(soup)
        text = extract_text(soup)
        return title, text, code_blocks

    def extract_code_blocks(self, soup: BeautifulSoup) -> list[str]:
        """Extract <pre> text blocks and remove them from the DOM."""
        code_blocks: list[str] = []
        for pre in soup.find_all("pre"):
            code = pre.get_text()
            stripped = code.strip()
            if len(stripped) >= self._min_chunk:
                code_blocks.append(stripped)
            pre.decompose()
        return code_blocks


class LanguageResolver:
    """Owns CJK-ratio-based language detection."""

    def resolve_lang(self, text: str, hint_lang: str) -> str:
        """Determine page language; 'auto' uses CJK-ratio detection with 'en' fallback for short/inconclusive texts; returns a _SUPPORTED_LANGS value."""
        if len(text) < MIN_TEXT_LENGTH_FOR_DETECTION:
            return "en" if hint_lang == "auto" else hint_lang
        detected = detect_lang(text)
        if hint_lang == "auto":
            return detected or "en"
        return detected if detected is not None else hint_lang
