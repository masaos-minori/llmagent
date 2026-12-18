#!/usr/bin/env python3
"""scripts/rag/ingestion/embedding.py

Isolate embedding logic from ingester.py into EmbeddingService class.

EmbeddingService owns the embed URL, retry count, and HTTP client — these are
configuration concerns, not orchestration concerns. The worker count belongs to
ChunkFactory (scripts/rag/ingestion/chunk_preparation.py), the only collaborator
that receives it. The embed request shape is documented in
docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md section 4.4; the query-side
counterpart is rag.llm_client.get_embedding.
"""

import time
from collections.abc import Callable
from pathlib import Path

import httpx
from db.store_protocols import validate_embedding_blob
from shared.json_utils import parse_http_json
from shared.logger import Logger
from shared.vector_validation import first_element_violation

from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError
from rag.ingestion.pipeline_utils import read_chunk_json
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
                data = parse_http_json(resp)
                embedding = data.get("embedding")
                if not isinstance(embedding, list) or not embedding:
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
