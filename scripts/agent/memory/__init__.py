"""scripts/agent/memory/__init__.py — Persistent memory layer.

Sub-modules:
  embedding_client  : HTTP embedding client with retry/circuit-breaker
  enums             : Domain enums (DedupPolicy, etc.)
  exceptions        : Domain exceptions
  extract           : Rule-based extraction from conversation history
  ingestion         : MemoryIngestionService (extract, dedup, persist)
  injection         : MemoryInjectionService (inject snippets into context)
  mapper            : SQLite row conversion + shared utils
  models            : Frozen DTOs (HistoryMessage, MemorySnippet, etc.)
  retrieval_helpers : FTS query builder and rank fusion for retrieval
  retriever         : FTS5/KNN/Hybrid search
  scoring           : canonical event scoring functions for FTS5 search results
  services          : MemoryServices facade
  snippet_filter    : filtering policies for memory snippets before injection
  store             : read accessors for the canonical episodic tables
  types             : Runtime types (EmbeddingResult, EmbeddingErrorKind)
  write_ops         : canonical event write path
"""
