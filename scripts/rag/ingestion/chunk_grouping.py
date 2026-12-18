#!/usr/bin/env python3
"""scripts/rag/ingestion/chunk_grouping.py

Isolate URL-based chunk aggregation from ingester.py into ChunkGroupingStrategy class.

ChunkGroupingStrategy owns the logic for grouping chunk files by their
(url, generation signature) — this is a pure data transformation concern.
Files from different crawl generations of the same URL never share a group,
and every file the grouping skips is reported to the caller as a rejected
(path, reason) pair.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from shared.logger import Logger

from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError
from rag.ingestion.pipeline_utils import read_chunk_json
from rag.models_data import ChunkDocument
from rag.utils import is_local_file_url, validate_url

logger = Logger(__name__, "/opt/llm/logs/ingest.log")


@dataclass(frozen=True)
class ChunkGeneration:
    """Generation signature of one chunk file: the url, 7 payload fields, and the id.

    Equal signatures mean the files come from the same generation, so they may be
    ingested as one document group. `chunk_type` is deliberately not part of the
    signature: text and code chunks of one generation belong to one group. The field
    set matches exactly what `ingest_url_group` compares as its group check.
    """

    url: str
    title: str
    lang: str
    fetched_at: str
    etag: str | None
    last_modified: str | None
    source_file: str
    chunking_strategy: str
    generation_id: str

    @classmethod
    def from_document(cls, data: ChunkDocument) -> "ChunkGeneration":
        """Build the signature from the fields read_chunk_json already validated."""
        return cls(
            url=data.url,
            title=data.title,
            lang=data.lang,
            fetched_at=data.fetched_at,
            etag=data.etag,
            last_modified=data.last_modified,
            source_file=data.source_file,
            chunking_strategy=data.chunking_strategy,
            generation_id=data.generation_id,
        )


class ChunkGroupingStrategy:
    """Group chunk files by (url, generation signature) and report rejected files."""

    def __init__(
        self, read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json
    ) -> None:
        """Store the chunk reader; the default reproduces the module-level parse."""
        self._read_chunk = read_chunk

    def group(
        self, chunk_files: list[Path]
    ) -> tuple[
        dict[ChunkGeneration, list[Path]], list[tuple[Path, IngestionFailureReason]]
    ]:
        """Group chunk files by generation signature; return (groups, rejected).

        Rejected entries are (path, reason): `parse_failed` for unreadable or
        malformed payloads, `validation_failed` for urls that fail validation.
        Every rejected file also produces a per-file WARNING. Routing is left
        to the caller; this method moves nothing. Chunk-index contiguity is not
        owned here: `validate_generation` checks it writer-side and
        `RagIngester.ingest_url_group` enforces it ingestion-side.
        """
        groups: dict[ChunkGeneration, list[Path]] = defaultdict(list)
        rejected: list[tuple[Path, IngestionFailureReason]] = []
        for path in chunk_files:
            try:
                data = self._read_chunk(path)
            except ChunkFormatError as e:
                logger.warning(
                    "chunk rejected (parse_failed): %s: %s",
                    path.name,
                    e,
                    extra={"source_type": "file", "stage_name": "ingester"},
                )
                rejected.append((path, IngestionFailureReason.PARSE_FAILED))
                continue
            url = data.url
            # Accept file:// URLs from local file ingestion in addition to http/https
            if not validate_url(url) and not is_local_file_url(url):
                logger.warning(
                    "invalid url %r in %s, skipping",
                    url,
                    path.name,
                    extra={"source_type": "file", "stage_name": "ingester"},
                )
                rejected.append((path, IngestionFailureReason.VALIDATION_FAILED))
                continue
            groups[ChunkGeneration.from_document(data)].append(path)
        return dict(groups), rejected
