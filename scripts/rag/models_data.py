#!/usr/bin/env python3
"""scripts/rag/models_data.py

Data DTOs for the RAG and ingestion layers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shared.types import RagHit


@dataclass(frozen=True)
class ChunkDocument:
    """Raw document ready for chunking during ingestion."""

    url: str
    title: str
    lang: str
    content: str
    chunking_strategy: str
    chunk_index: int
    source_file: str
    chunk_type: str
    fetched_at: str
    code_blocks: list[str] = field(default_factory=list)
    etag: str | None = None
    last_modified: str | None = None
    normalized_content: str | None = None
    # Generation id from the validated chunk envelope; empty for an unpersisted document.
    generation_id: str = ""


@dataclass(frozen=True)
class CrawlDocument:
    """Raw document ready for crawling during ingestion."""

    url: str
    title: str
    lang: str
    fetched_at: str
    content: str
    code_blocks: list[str] = field(default_factory=list)
    etag: str | None = None
    last_modified: str | None = None


@dataclass(frozen=True)
class PreparedChunk:
    """Chunk with a generated embedding, ready for DB insertion during ingestion."""

    doc_id: int
    chunk_index: int
    content: str
    normalized_content: str | None
    embedding_blob: bytes
    chunk_type: str
    source_file: str


@dataclass(frozen=True)
class ChunkSettings:
    """Immutable chunking settings aggregated from ``chunk_splitter.toml``.

    Constructed once in ``ChunkSplitter.__init__`` and shared with the English and
    Japanese chunk mixins so they read one collaborator instead of reading the
    scattered undeclared host attributes they previously depended on (ragcrv006,
    REQ-001). Field order mirrors the inline assignments in ``__init__``.
    """

    min_chunk: int
    max_chunk: int
    chunk_overlap: int
    md_snippet_max_chars: int
    md_index_enable: bool
    en_stopwords: frozenset[str]
    ja_stop_pos: frozenset[str]


@dataclass(frozen=True)
class TwoStageFetchResult:
    """Typed result capturing reranked hits with applied filter/dedup parameters."""

    hits: list[RagHit]
    min_score_applied: float  # rag_min_score used (0.0 = no score filter)
    max_chunks_per_doc: int  # per-doc dedup limit applied


@dataclass
class RagConfigImpl:
    """Concrete implementation of RagConfig Protocol."""

    use_mqe: bool
    top_k_search: int
    use_rerank: bool
    rag_top_k: int
    max_chunks_per_doc: int
    top_k_rerank: int
    rag_min_score: float
    use_rrf: bool
    rrf_k: int
    use_search: bool
    use_refiner: bool
    refiner_max_tokens: int
    refiner_max_chars_per_chunk: int
    refiner_timeout: float
    llm_url: str
    embed_url: str
    rag_db_path: str
    sqlite_vec_so: str
    sqlite_timeout: int
    sqlite_busy_timeout_ms: int
    mqe_prompt_template: str
    mqe_n_queries: int
    rerank_prompt_template: str
