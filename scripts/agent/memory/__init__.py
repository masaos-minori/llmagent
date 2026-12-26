"""scripts/agent/memory/__init__.py — Persistent memory layer.

Sub-modules:
  embedding_client  : HTTP embedding client with retry/circuit-breaker
  enums             : Domain enums (DedupPolicy, etc.)
  exceptions        : Domain exceptions
  extract           : Rule-based extraction from conversation history
  fts_text          : Japanese-aware text segmentation for the full-text index
  ingestion         : MemoryIngestionService (extract, dedup, persist)
  injection         : MemoryInjectionService (inject snippets into context)
  mapper            : SQLite row conversion + shared utils
  models            : Frozen DTOs (HistoryMessage, MemorySnippet, etc.)
  operator_ops      : operator list and delete of Episodic events
  retriever         : FTS5/KNN/Hybrid search
  scoring           : canonical event scoring functions for FTS5 search results
  services          : MemoryServices facade
  snippet_filter    : filtering policies for memory snippets before injection
  statement_filter  : decides whether authored text states a fact
  store             : read accessors for the canonical episodic tables
  write_ops         : canonical event write path
"""
