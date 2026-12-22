#!/usr/bin/env python3
"""scripts/rag/ingestion/crawl_persister.py

CrawlPersister: owns JSON payload construction and write concern.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

import orjson

from rag.ingestion.crawler_utils import _SUPPORTED_LANGS, resolve_auto_lang, url_to_slug
from rag.ingestion.pipeline_utils import (
    ARTIFACT_TYPE_CRAWL,
    CREATED_BY_BY_TYPE,
    ENVELOPE_SCHEMA_VERSION,
    compute_crawl_generation_id,
)
from rag.utils import local_file_url

if TYPE_CHECKING:
    from rag.ingestion.pipeline_utils import CrawlJsonPayload

logger = logging.getLogger(__name__)


def _build_crawl_payload(
    url: str,
    title: str | None,
    lang: str,
    content: str,
    code_blocks: list[str],
    etag: str | None,
    last_modified: str | None,
    fetched_at: str,
) -> CrawlJsonPayload:
    """Return the crawl payload, with the artifact envelope keys it must carry."""
    return {
        "url": url,
        "title": title,
        "lang": lang,
        "fetched_at": fetched_at,
        "content": content,
        "code_blocks": code_blocks,
        "etag": etag,
        "last_modified": last_modified,
        "schema_version": ENVELOPE_SCHEMA_VERSION,
        "artifact_type": ARTIFACT_TYPE_CRAWL,
        "created_by": CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CRAWL],
        "generation_id": compute_crawl_generation_id(url, content, code_blocks),
    }


class CrawlPersister:
    """Owns JSON payload construction and write to rag-src/."""

    def __init__(self, *, rag_src_dir: str) -> None:
        self._rag_src_dir: Path = Path(rag_src_dir)

    def _write_crawl_payload(
        self,
        payload: CrawlJsonPayload,
        url: str,
        message: str,
        source_type: str,
    ) -> Path:
        """Write one crawl payload and log the record for it."""
        self._rag_src_dir.mkdir(parents=True, exist_ok=True)
        out = self.make_crawl_filepath(url)
        out.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
        logger.info(message, extra={"url": url, "source_type": source_type})
        return out

    def save(
        self,
        path: Path,
        lang: str,
    ) -> int:
        """Save a local file as a crawl result JSON in rag-src/; .py files stored as code blocks; returns 1 on success, 0 on failure."""
        # Guard: file must exist before reading
        if not path.exists():
            logger.error("Local file not found: %s", path)
            return 0
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as e:
            logger.error("Failed to read local file %s: %s", path, e)
            return 0
        # Resolve "auto" hint by CJK-ratio detection on the file content
        if lang == "auto":
            resolved_lang = resolve_auto_lang(content)
        else:
            resolved_lang = lang
        if resolved_lang not in _SUPPORTED_LANGS:
            logger.warning(
                "lang=%r not supported, skipping local file: %s", resolved_lang, path
            )
            return 0
        url = local_file_url(path)
        # File-mtime conversion for freshness detection in the ingester, not a "now" value
        stat = path.stat()
        mtime_utc = datetime.fromtimestamp(stat.st_mtime, tz=UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        sha256 = hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()
        # Python files are stored as code blocks so the code chunker applies.
        is_python = path.suffix == ".py"
        if is_python:
            payload_content = ""
            payload_code_blocks: list[str] = [content]
        else:
            payload_content = content
            payload_code_blocks = []
        payload = _build_crawl_payload(
            url=url,
            title=path.name,
            lang=resolved_lang,
            content=payload_content,
            code_blocks=payload_code_blocks,
            etag=sha256,
            last_modified=mtime_utc,
            fetched_at=mtime_utc,
        )
        self._write_crawl_payload(payload, url, "saved local file", "file")
        return 1

    def make_crawl_filepath(self, url: str) -> Path:
        """Generate a unique output path in yyyymmddhhmmss-{slug}-{hash8}.json format.

        The trailing 8-hex-char SHA-256 of the full canonical URL keeps the path
        unique per URL even when two URLs share an 80-character-or-longer common
        prefix and are saved within the same wall-clock second.
        """
        ts = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        slug = url_to_slug(url)
        hash8 = hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
        return self._rag_src_dir / f"{ts}-{slug}-{hash8}.json"

    def save_http(
        self,
        url: str,
        title: str,
        lang: str,
        content: str,
        code_blocks: list[str],
        etag: str | None = None,
        last_modified: str | None = None,
        fetched_at: str | None = None,
    ) -> Path | None:
        """Save crawl results as JSON to rag-src/yyyymmddhhmmss-{slug}.json.

        Returns the written file's Path, or None when the save is skipped
        (unsupported lang, code_blocks not a list, or empty content without
        code blocks); the skip branches compute and return no file path."""
        if lang not in _SUPPORTED_LANGS:
            logger.warning("lang=%r not supported, skipping save: %s", lang, url)
            return None
        if not isinstance(code_blocks, list):
            logger.warning("code_blocks is not a list, skipping save: %s", url)
            return None
        if not content and not code_blocks:
            logger.warning("empty content without code blocks, skipping save: %s", url)
            return None
        payload = _build_crawl_payload(
            url=url,
            title=title,
            lang=lang,
            content=content,
            code_blocks=code_blocks,
            etag=etag,
            last_modified=last_modified,
            fetched_at=fetched_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        return self._write_crawl_payload(payload, url, "saved", "http")
