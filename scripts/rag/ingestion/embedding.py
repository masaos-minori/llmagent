#!/usr/bin/env python3
"""scripts/rag/ingestion/embedding.py

Isolate embedding concerns from ingester.py into EmbeddingService and
ChunkFactory. EmbeddingService owns the embed URL, retry count, and HTTP
client — these are configuration concerns, not orchestration concerns. The
worker count belongs to ChunkFactory, the only collaborator that receives
it. ChunkFactory prepares already-written chunk files for insertion by
embedding them in parallel; the files it consumes are written by
chunk_splitter.py. The embed request shape is documented in
docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md section 4.4; the
query-side counterpart is rag.llm_client.get_embedding.
"""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
from db.store_protocols import validate_embedding_blob
from shared.json_utils import parse_http_json_value
from shared.logger import Logger
from shared.vector_validation import embedding_from_payload, first_element_violation

from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError
from rag.ingestion.pipeline_utils import FailedEntry, map_failure_class, read_chunk_json
from rag.models_data import ChunkDocument, PreparedChunk
from rag.utils import floats_to_blob

logger = Logger(__name__, "/opt/llm/logs/ingest.log")


class EmbeddingService:
    """Generate embeddings for chunk files via external API."""

    def __init__(
        self,
        embed_url: str,
        retry_count: int,
        http_client: httpx.Client,
        read_chunk: Callable[[Path], ChunkDocument] = read_chunk_json,
    ) -> None:
        """Initialize with embedding configuration and HTTP client.

        ``read_chunk`` defaults to the strict module reader; the ingestion run
        injects the shared ChunkReadCache instead.
        """
        self._embed_url = embed_url
        self._retry_count = retry_count
        self._client = http_client
        self._read_chunk = read_chunk

    def get_embedding(self, text: str) -> list[float] | None:
        """Return embedding vector for text; text must be non-empty.

        Returns None only when all ``retry_count`` attempts failed.
        """
        for attempt in range(self._retry_count):
            try:
                resp = self._client.post(
                    self._embed_url,
                    json={"content": text},
                )
                resp.raise_for_status()
                embedding = embedding_from_payload(parse_http_json_value(resp))
                if embedding is None:
                    raise ValueError("missing or empty 'embedding' field in response")
                # Element rules only: the length is checked after this call by
                # validate_embedding_blob (the same shared contract), which keeps a
                # wrong-size vector a deterministic validation failure, not a retry.
                violation = first_element_violation(embedding)
                if violation is not None:
                    raise ValueError(
                        f"invalid embedding element at index {violation.index}: "
                        f"{violation.value_repr} "
                        "(must be finite and within float32 range)"
                    )
                return embedding
            except (
                httpx.RequestError,
                httpx.HTTPStatusError,
                ValueError,
            ) as e:
                logger.warning(
                    "embedding attempt %s/%s: %s",
                    attempt + 1,
                    self._retry_count,
                    e,
                )
                if attempt < self._retry_count - 1:
                    time.sleep(min(2**attempt, 10))
        return None

    def embed_and_store(
        self, doc_id: int, path: Path
    ) -> PreparedChunk | IngestionFailureReason:
        """Embed one chunk without DB access; returns PreparedChunk or failure reason."""
        try:
            data = self._read_chunk(path)
        except ChunkFormatError:
            return IngestionFailureReason.PARSE_FAILED
        content: str = data.content
        normalized_content: str | None = data.normalized_content or None
        idx = data.chunk_index
        chunk_type: str = data.chunk_type
        source_file: str = data.source_file
        if not content.strip():
            logger.warning(
                "chunk content empty for %s: %r",
                path.name,
                content[:60],
                extra={
                    "doc_id": doc_id,
                    "url": data.url,
                    "source_type": "file",
                    "stage_name": "ingester",
                },
            )
            return IngestionFailureReason.VALIDATION_FAILED
        # Embed original content; E5 understands raw Japanese.
        # normalized_content is for FTS only and not used for embedding.
        embedding = self.get_embedding(content)
        if embedding is None:
            chunk_url = data.url
            logger.warning(
                "embedding failed for %s: %r",
                path.name,
                content[:60],
                extra={
                    "doc_id": doc_id,
                    "url": chunk_url,
                    "source_type": "file",
                    "stage_name": "ingester",
                },
            )
            return IngestionFailureReason.EMBEDDING_FAILED
        embedding_blob = floats_to_blob(embedding)
        try:
            validate_embedding_blob(embedding_blob)
        except ValueError as e:
            logger.warning(
                "embedding size rejected for %s: %s",
                path.name,
                e,
                extra={
                    "doc_id": doc_id,
                    "url": data.url,
                    "source_type": "file",
                    "stage_name": "ingester",
                },
            )
            return IngestionFailureReason.VALIDATION_FAILED
        return PreparedChunk(
            doc_id=doc_id,
            chunk_index=idx,
            content=content,
            normalized_content=normalized_content,
            embedding_blob=embedding_blob,
            chunk_type=chunk_type,
            source_file=source_file,
        )


class ChunkFactory:
    """Prepare chunks for insertion by embedding them in parallel."""

    def __init__(
        self,
        embed_service: EmbeddingService,
        workers: int,
    ) -> None:
        """Initialize with EmbeddingService and worker count."""
        self._embed_service = embed_service
        self._workers = workers

    def prepare(
        self, doc_id: int, chunk_files: list[Path]
    ) -> tuple[list[PreparedChunk], list[Path], list[FailedEntry], int]:
        """Embed chunk files in parallel; returns (prepared_chunks, prepared_paths, failed_entries, embed_failed_count).

        Each failed entry is a 3-part FailedEntry: path, typed reason value, and
        the exception text as detail (None when no exception carries it).
        """
        prepared_chunks: list[PreparedChunk] = []
        prepared_paths: list[Path] = []
        failed_paths: list[FailedEntry] = []
        embed_failed = 0
        with ThreadPoolExecutor(max_workers=self._workers) as executor:
            futures = {
                executor.submit(self._embed_service.embed_and_store, doc_id, path): path
                for path in chunk_files
            }
            for future in as_completed(futures):
                path = futures[future]
                try:
                    result = future.result()
                    if isinstance(result, PreparedChunk):
                        prepared_chunks.append(result)
                        prepared_paths.append(path)
                    else:
                        if result is IngestionFailureReason.EMBEDDING_FAILED:
                            embed_failed += 1
                        failed_paths.append((path, result.value, None))
                except (
                    httpx.HTTPStatusError,
                    httpx.RequestError,
                    OSError,
                    ValueError,
                    TypeError,
                ) as e:
                    self._log_ingest_failure(doc_id, path, e)
                    failed_paths.append((path, map_failure_class(e).value, str(e)))
        return prepared_chunks, prepared_paths, failed_paths, embed_failed

    def _log_ingest_failure(self, doc_id: int, path: Path, error: Exception) -> None:
        """Log an ingest failure with context."""
        logger.warning(
            "ingest failure %s: %s",
            path.name,
            error,
            extra={
                "doc_id": doc_id,
                "source_type": "file",
                "stage_name": "ingester",
            },
        )
