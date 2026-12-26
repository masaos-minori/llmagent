---
title: "Memory Layer Reference — Generated Class/Function Index"
area: agent
class: Reference
tags:
  - agent
  - memory
  - api-reference
  - generated
related:
  - agent_11_01_memory-overview-and-modes.md
  - agent_11_02_memory-gate-data-model-search.md
  - agent_11_03_memory-module-reference.md
---

# Memory Layer Reference — Generated Class/Function Index

## Purpose

Generated index of every public top-level class/function under
`scripts/agent/memory/*.py` (`tools/generate_reference_table.py --type memory`).
Companion to the hand-curated Memory Layer chapter documents
(`agent_11_01` through `agent_11_03`); kept as a separate generated file so none
of those hand-curated documents needs to embed a mechanically-derived class/function
listing. Do not hand-edit between the guard comments — run the generator.

## Keywords

- agent
- memory
- api-reference
- generated

## Module Class/Function Reference (auto-generated)

<!-- AUTO-GENERATED: generate_reference_table.py memory-class-function-reference -->
Generated from `registry/manifests/memory_api.yaml` (`scripts/agent/memory/*.py` top-level public classes and functions). Do not hand-edit between the guard comments; run `python tools/generate_reference_table.py --manifests` to refresh.

| File | Class/Function | Signature | Summary |
|---|---|---|---|
| `scripts/agent/memory/embedding_client.py` | `EmbeddingErrorKind` | `class EmbeddingErrorKind` | Enumeration of embedding failure reasons. |
|  | `EmbeddingResult` | `class EmbeddingResult` | Result of an embedding generation attempt. |
|  | `EmbeddingClientConfig` | `class EmbeddingClientConfig` | Configuration for the embedding client connection. |
|  | `EmbeddingClientStatus` | `class EmbeddingClientStatus` | Runtime health status of the embedding client. |
|  | `EmbeddingClient` | `class EmbeddingClient` | Async HTTP client for embedding generation. |
| `scripts/agent/memory/enums.py` | `EventType` | `class EventType` | Canonical episodic event types. |
|  | `ResolutionState` | `class ResolutionState` | Canonical episodic resolution states. |
|  | `RelationType` | `class RelationType` | Canonical episodic relation types. |
|  | `DedupPolicy` | `class DedupPolicy` | Configuration for deduplication behavior. |
| `scripts/agent/memory/exceptions.py` | `MemorySchemaError` | `class MemorySchemaError` | Raised when a memory row or field fails schema validation. |
|  | `MemoryStorageError` | `class MemoryStorageError` | Raised when a DB write operation fails. |
|  | `InjectionValidationError` | `class InjectionValidationError` | Raised when injection inputs fail validation (e.g. empty query). |
| `scripts/agent/memory/extract.py` | `ExtractionPolicy` | `class ExtractionPolicy` | Configurable thresholds for memory extraction. |
|  | `extract_memories` | `def extract_memories(history, session_id, turn_id, repo, branch, max_content_chars, policy) -> list[EpisodicEvent]` | Return the events of `extract_indexed_memories` without their message indexes. |
|  | `extract_indexed_memories` | `def extract_indexed_memories(history, session_id, turn_id, repo, branch, max_content_chars, policy, *, resumed) -> list[tuple[int, EpisodicEvent]]` | Extract canonical episodic events, each with the index of its source message. |
| `scripts/agent/memory/fts_text.py` | `index_text` | `def index_text(text) -> str` | Return the form of *text* that is written to the full-text index. |
|  | `query_terms` | `def query_terms(text) -> list[str]` | Return the search terms of *text*: content words only, without stop words. |
| `scripts/agent/memory/ingestion.py` | `MemoryIngestionService` | `class MemoryIngestionService` | Extracts, deduplicates, and persists canonical events from session history. |
| `scripts/agent/memory/injection.py` | `InjectionPolicy` | `class InjectionPolicy` | Controls how many canonical events are injected per turn. |
|  | `MemoryInjectionService` | `class MemoryInjectionService` | Injects relevant memory snippets into the LLM context per lifecycle hook. |
| `scripts/agent/memory/mapper.py` | `row_to_event` | `def row_to_event(row) -> EpisodicEvent` | Convert a canonical episodic_events sqlite3.Row or dict to EpisodicEvent. |
|  | `superseded_condition` | `def superseded_condition(alias) -> str` | SQL condition that is true for a row a newer row of the same type duplicates. |
| `scripts/agent/memory/models.py` | `EpisodicEvent` | `class EpisodicEvent` | One canonical Episodic event row as a frozen DTO. |
|  | `EpisodicHit` | `class EpisodicHit` | One ranked canonical retrieval result: the event DTO and its score. |
|  | `HistoryMessage` | `class HistoryMessage` | Memory-local representation of one conversation message. |
|  | `MemorySnippet` | `class MemorySnippet` | One memory snippet ready for LLM context injection. |
| `scripts/agent/memory/operator_ops.py` | `MemoryListEntry` | `class MemoryListEntry` | One event as the operator sees it: provenance and a redacted one-line excerpt. |
|  | `MemoryListing` | `class MemoryListing` | The newest matching events, at most `LIST_LIMIT`, and the total match count. |
|  | `list_events` | `def list_events(db_config, query) -> MemoryListing` | Return the newest events whose content or summary contains *query*. |
|  | `delete_event_chain` | `def delete_event_chain(db_config, event_id) -> tuple[str, ...]` | Delete *event_id* and its duplicate chain in one transaction. |
| `scripts/agent/memory/retriever.py` | `build_fts_query` | `def build_fts_query(text) -> str` | Build FTS5 MATCH query with token quoting to escape reserved terms. |
|  | `rrf_merge` | `def rrf_merge(hit_lists, k) -> list[EpisodicHit]` | Reciprocal Rank Fusion: merge multiple ranked hit lists by rank position. |
|  | `FtsRetriever` | `class FtsRetriever` | FTS5 BM25 search with relevance / recency / resolution / recurrence rescoring. |
|  | `VectorRetriever` | `class VectorRetriever` | KNN search on episodic_events_vec using the sqlite-vec extension. |
|  | `HybridRetriever` | `class HybridRetriever` | FTS5 + optional KNN hybrid search with RRF merge. |
| `scripts/agent/memory/scoring.py` | `recency_boost` | `def recency_boost(created_at, recency_days) -> float` | Return 0.0–_RECENCY_MAX_BOOST based on age in days (newer = higher). |
|  | `score` | `def score(bm25_rank, hit, repo, recency_days, branch, query) -> float` | Combined score for one canonical event; higher is better. |
|  | `event_factors` | `def event_factors(hit, repo, recency_days, branch, query) -> float` | Bounded boost (0.0 to 0.05) from the event's factors. |
| `scripts/agent/memory/services.py` | `MemoryCounters` | `class MemoryCounters` | Live operator-facing view of the layer: mode, circuit state, and degradation counts. |
|  | `MemoryServices` | `class MemoryServices` | Facade over memory sub-services; injected into AppServices.memory. |
| `scripts/agent/memory/snippet_filter.py` | `FilteredSnippet` | `class FilteredSnippet` | Result of PII filtering on a snippet. |
|  | `TruncatedSnippet` | `class TruncatedSnippet` | Result of length enforcement on a snippet. |
|  | `filter_pii` | `def filter_pii(text) -> FilteredSnippet` | Redact secrets and personal data from *text*. |
|  | `truncate_snippet` | `def truncate_snippet(text, max_length) -> TruncatedSnippet` | Truncate *text* to *max_length* characters with an indicator suffix. |
|  | `author_role` | `def author_role(entities) -> str` | Return the author role recorded in *entities*, or ``unknown``. |
|  | `label_as_past_observation` | `def label_as_past_observation(text, *, date, event_type, role, state) -> str` | Return *text* prefixed with the past-observation label and its provenance. |
|  | `neutralize_snippet_text` | `def neutralize_snippet_text(text) -> str` | Return *text* as a single line that cannot forge the memory block header. |
|  | `build_memory_block` | `def build_memory_block(snippets) -> str` | Return the memory block for *snippets*, or an empty string for none. |
| `scripts/agent/memory/statement_filter.py` | `significant_terms` | `def significant_terms(text, ignored) -> frozenset[str]` | Return the words of *text* that can tell one problem from another. |
|  | `authored_text` | `def authored_text(text) -> str` | Return *text* without fenced blocks and quoted lines. |
|  | `asserting_sentences` | `def asserting_sentences(text, keywords, *, proposal_counts, excluded) -> list[str]` | Return the sentences of *text* that state one of *keywords*, in order. |
| `scripts/agent/memory/store.py` | `MemoryStore` | `class MemoryStore` | Canonical event read accessors on the store's connection. |
| `scripts/agent/memory/write_ops.py` | `save_event` | `def save_event(event, embedding, embed_dim, *, db_config, capacity) -> None` | Insert or replace one canonical event and sync its required FTS entry. |
|  | `EpisodicFtsRebuildResult` | `class EpisodicFtsRebuildResult` | Result of a memory FTS rebuild. |
|  | `rebuild_fts_index` | `def rebuild_fts_index(db_config, *, stop) -> EpisodicFtsRebuildResult` | Rebuild `episodic_events_fts` from `episodic_events` in one write transaction. |
|  | `write_relation` | `def write_relation(source_event_id, target_event_id, relation_type, *, db_config) -> None` | Record one canonical relation between two events. |
|  | `increment_recurrence` | `def increment_recurrence(event_id, *, db_config) -> None` | Increment the recurrence counter of one canonical event. |
|  | `superseded_event_ids` | `def superseded_event_ids(*, db_config) -> set[str]` | Return the ids of the events a newer event of the same type duplicates. |
|  | `open_failures` | `def open_failures(repository, session_id, *, db_config) -> list[tuple[str, str]]` | Return (event_id, content) of the session's unresolved, current failures. |
|  | `resolve_failures` | `def resolve_failures(resolution_id, failure_ids, *, db_config) -> None` | Mark failures resolved and record the `resolution_of` relations, atomically. |
|  | `reopen_failure` | `def reopen_failure(event_id, *, db_config) -> None` | Set a resolved failure back to unresolved, because it happened again. |
<!-- END AUTO-GENERATED -->
