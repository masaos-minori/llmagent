#!/usr/bin/env python3
"""scripts/rag/ingestion/content_extractor.py

ContentExtractor: owns HTML content extraction concern.
"""

from __future__ import annotations

import logging

from bs4 import BeautifulSoup

from rag.ingestion.crawler_utils import extract_text

logger = logging.getLogger(__name__)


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
