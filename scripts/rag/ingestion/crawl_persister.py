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

if TYPE_CHECKING:
    from rag.ingestion.pipeline_utils import CrawlJsonPayload

logger = logging.getLogger(__name__)

# Import here to avoid circular imports
from rag.ingestion.crawler_utils import (
    _SUPPORTED_LANGS,  # noqa: E402 — local import for circular dependency avoidance
    detect_lang,  # noqa: E402 — local import for circular dependency avoidance
    url_to_slug,  # noqa: E402 — local import for circular dependency avoidance
)


def _crawl_envelope(url: str, content: str, code_blocks: list[str]) -> dict[str, str]:
    """Return the artifact envelope of a crawl payload, with its generation id."""
    # Local import: pipeline_utils is imported lazily in this module (see above).
    from rag.ingestion.pipeline_utils import (
        ARTIFACT_TYPE_CRAWL,
        CREATED_BY_BY_TYPE,
        ENVELOPE_SCHEMA_VERSION,
        compute_crawl_generation_id,
    )

    return {
        "schema_version": ENVELOPE_SCHEMA_VERSION,
        "artifact_type": ARTIFACT_TYPE_CRAWL,
        "created_by": CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CRAWL],
        "generation_id": compute_crawl_generation_id(url, content, code_blocks),
    }


class CrawlPersister:
    """Owns JSON payload construction and write to rag-src/."""

    def __init__(self, config: dict) -> None:
        self._rag_src_dir: Path = Path(config.get("rag_src_dir", "rag-src"))
        # Re-import here to avoid circular imports
        from rag.ingestion.pipeline_utils import CrawlJsonPayload

        self.CrawlJsonPayload = CrawlJsonPayload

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
            resolved_lang = detect_lang(content) or "en"
        else:
            resolved_lang = lang
        if resolved_lang not in _SUPPORTED_LANGS:
            logger.warning(
                "lang=%r not supported, skipping local file: %s", resolved_lang, path
            )
            return 0
        url = f"file://{path.resolve()}"
        # Compute mtime and SHA-256 for freshness detection in ingester
        stat = path.stat()
        mtime_utc = datetime.fromtimestamp(stat.st_mtime, tz=UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        sha256 = hashlib.sha256(content.encode("utf-8", errors="ignore")).hexdigest()
        # Python files are stored as code blocks so the code chunker applies.
        is_python = path.suffix == ".py"
        env = _crawl_envelope(
            url, "" if is_python else content, [content] if is_python else []
        )
        payload: CrawlJsonPayload = {
            "url": url,
            "title": path.name,
            "lang": resolved_lang,
            "fetched_at": mtime_utc,
            "content": "" if is_python else content,
            "code_blocks": [content] if is_python else [],
            "etag": sha256,
            "last_modified": mtime_utc,
            "schema_version": env["schema_version"],
            "artifact_type": env["artifact_type"],
            "created_by": env["created_by"],
            "generation_id": env["generation_id"],
        }
        self._rag_src_dir.mkdir(parents=True, exist_ok=True)
        out = self.make_crawl_filepath(url)
        out.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
        logger.info(
            "saved local file",
            extra={"url": url, "source_type": "file"},
        )
        return 1

    def make_crawl_filepath(self, url: str) -> Path:
        """Generate a unique output path in yyyymmddhhmmss-{slug}-{hash8}.json format.

        The trailing 8-hex-char SHA-256 of the full canonical URL keeps the path
        unique per URL even when two URLs share an 80-character-or-longer common
        prefix and are saved within the same wall-clock second.
        """
        ts = datetime.now().strftime("%Y%m%d%H%M%S")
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
        self._rag_src_dir.mkdir(parents=True, exist_ok=True)
        path = self.make_crawl_filepath(url)
        env = _crawl_envelope(url, content, code_blocks)
        payload: CrawlJsonPayload = {
            "url": url,
            "title": title,
            "lang": lang,
            "fetched_at": fetched_at
            or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "content": content,
            "code_blocks": code_blocks,
            "etag": etag,
            "last_modified": last_modified,
            "schema_version": env["schema_version"],
            "artifact_type": env["artifact_type"],
            "created_by": env["created_by"],
            "generation_id": env["generation_id"],
        }
        path.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
        logger.info(
            "saved",
            extra={"url": url, "source_type": "http"},
        )
        return path
