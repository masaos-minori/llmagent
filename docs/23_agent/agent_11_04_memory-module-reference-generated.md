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
| `scripts/agent/memory/config_path.py` | `resolve_memory_jsonl_dir` | `def resolve_memory_jsonl_dir() -> str` | Return the flat ``memory_jsonl_dir`` path using the builder default. |
| `scripts/agent/memory/count_ops.py` | `count_pinned` | `def count_pinned(db) -> int` | Return the number of currently pinned memories on the caller's connection. |
|  | `count_by_type` | `def count_by_type(*, db_config) -> dict[str, int]` | Return {memory_type: count} for all rows in memories. Diagnostic use only. |
|  | `count_by_source_type` | `def count_by_source_type(*, db_config) -> dict[str, int]` | Return {source_type: count} for all rows in memories. Diagnostic use only. |
|  | `count_vec` | `def count_vec(*, db_config) -> int` | Return total entry count in memories_vec. Raises sqlite3.OperationalError if unavailable. |
|  | `count_entries` | `def count_entries(*, db_config) -> int` | Return total entry count across all types. Raises sqlite3.OperationalError on DB error. |
|  | `count_prunable` | `def count_prunable(days, *, db_config) -> int` | Return count of entries older than `days` days. Raises sqlite3.OperationalError on DB error. |
| `scripts/agent/memory/embedding_client.py` | `EmbeddingClientConfig` | `class EmbeddingClientConfig` | Configuration for the embedding client connection. |
|  | `EmbeddingClientStatus` | `class EmbeddingClientStatus` | Runtime health status of the embedding client. |
|  | `EmbeddingClient` | `class EmbeddingClient` | Async HTTP client for embedding generation. |
| `scripts/agent/memory/enums.py` | `MemoryType` | `class MemoryType` | Types of persistent memory supported by the agent. |
|  | `RetrievalMode` | `class RetrievalMode` | Modes for retrieving memory entries. |
|  | `EventType` | `class EventType` | Canonical episodic event types. |
|  | `ResolutionState` | `class ResolutionState` | Canonical episodic resolution states. |
|  | `RelationType` | `class RelationType` | Canonical episodic relation types. |
|  | `ExtractionDecision` | `class ExtractionDecision` | Decisions made during memory extraction. |
|  | `DedupAction` | `class DedupAction` | Actions taken when a near-duplicate is detected. |
|  | `DedupPolicy` | `class DedupPolicy` | Configuration for deduplication behavior. |
| `scripts/agent/memory/exceptions.py` | `MemorySchemaError` | `class MemorySchemaError` | Raised when a memory row or field fails schema validation. |
|  | `UnknownMemoryTypeError` | `class UnknownMemoryTypeError` | Raised when an unrecognized memory_type value is encountered. |
|  | `MemoryStorageError` | `class MemoryStorageError` | Raised when a DB write operation fails. |
|  | `JsonlFormatError` | `class JsonlFormatError` | Raised when a JSONL line cannot be parsed or fails schema validation. |
|  | `MemoryConsistencyError` | `class MemoryConsistencyError` | Raised when memories / memories_fts / memories_vec counts are inconsistent. |
|  | `EmbeddingTransportError` | `class EmbeddingTransportError` | Raised when an HTTP-level error prevents embedding retrieval. |
|  | `EmbeddingProtocolError` | `class EmbeddingProtocolError` | Raised when the embedding service response violates the expected schema. |
|  | `ExtractionError` | `class ExtractionError` | Raised when memory extraction from conversation history fails. |
|  | `InjectionValidationError` | `class InjectionValidationError` | Raised when injection inputs fail validation (e.g. empty query). |
| `scripts/agent/memory/extract.py` | `ExtractionPolicy` | `class ExtractionPolicy` | Configurable thresholds for memory extraction. |
|  | `extract_memories` | `def extract_memories(history, session_id, turn_id, project, repo, branch, max_content_chars, policy, tool_call_id) -> list[EpisodicEvent]` | Extract canonical episodic events from a conversation history list. |
| `scripts/agent/memory/fts_query.py` | `build_fts_query` | `def build_fts_query(text) -> str` | Build FTS5 MATCH query with token quoting to escape reserved terms. |
| `scripts/agent/memory/import_ops.py` | `import_from_jsonl` | `def import_from_jsonl(jsonl_store, *, dry_run, embed_dim, backup, allow_loss, db_config, db, stop) -> MemoryImportResult` | Import entries from a JSONL archive into SQLite memories/FTS/vec tables. |
| `scripts/agent/memory/ingestion.py` | `MemoryIngestionService` | `class MemoryIngestionService` | Extracts, deduplicates, and persists memory entries from session history. |
| `scripts/agent/memory/injection.py` | `TrimResult` | `class TrimResult` | What one Episodic Memory reduction stage decided: the kept set and one aggregate count. |
|  | `trim_to_budget` | `def trim_to_budget(snippets, allowance, *, exact_count) -> TrimResult` | Trim the lowest-scoring snippets until the measured total fits *allowance*. |
|  | `InjectionPolicy` | `class InjectionPolicy` | Controls how many semantic/episodic memories are injected per turn. |
|  | `MemoryInjectionService` | `class MemoryInjectionService` | Injects relevant memory snippets into the LLM context per lifecycle hook. |
| `scripts/agent/memory/jsonl_store.py` | `JsonlMemoryStore` | `class JsonlMemoryStore` | Append-only JSONL store.  Thread-unsafe — use from a single asyncio event loop. |
| `scripts/agent/memory/mapper.py` | `row_to_entry` | `def row_to_entry(row) -> MemoryEntry` | Convert a sqlite3.Row or dict to MemoryEntry. |
|  | `row_to_event` | `def row_to_event(row) -> EpisodicEvent` | Convert a canonical episodic_events sqlite3.Row or dict to EpisodicEvent. |
| `scripts/agent/memory/models.py` | `EpisodicEvent` | `class EpisodicEvent` | One canonical Episodic event row as a frozen DTO. |
|  | `EpisodicHit` | `class EpisodicHit` | One ranked canonical retrieval result: the event DTO and its score. |
|  | `HistoryMessage` | `class HistoryMessage` | Memory-local representation of one conversation message. |
|  | `JsonlRecord` | `class JsonlRecord` | One deserialized record from the JSONL memory store. |
|  | `ConsistencyReport` | `class ConsistencyReport` | Row counts across memories / memories_fts / memories_vec tables. |
|  | `MemoryMaintenanceResult` | `class MemoryMaintenanceResult` | Outcome of one Memory maintenance run through a `MemoryStore` accessor. |
|  | `MemoryImportResult` | `class MemoryImportResult` | Outcome of one JSONL replay: the archive counts and the verified post-import state. |
|  | `MemorySnippet` | `class MemorySnippet` | One memory snippet ready for LLM context injection. |
| `scripts/agent/memory/pin_ops.py` | `pin` | `def pin(memory_id, *, db_config, db, stop, max_pinned) -> MemoryMaintenanceResult` | Set pinned=1 for memory_id and return the measured outcome. |
|  | `unpin` | `def unpin(memory_id, *, db_config, db, stop) -> MemoryMaintenanceResult` | Set pinned=0 for memory_id and return the measured outcome. |
| `scripts/agent/memory/rebuild_ops.py` | `rebuild_fts` | `def rebuild_fts(db, *, db_config, stop) -> MemoryMaintenanceResult` | Rebuild memories_fts from the memories table inside one transaction. |
|  | `rebuild_vec` | `def rebuild_vec(db, *, db_config, stop) -> MemoryMaintenanceResult` | Remove memories_vec rows that have no matching memories row, inside one transaction. |
|  | `reindex` | `def reindex(index_type, *, db_config, db, stop) -> MemoryMaintenanceResult` | Rebuild a single memory index ('fts' or 'vec'); return the measured outcome. |
| `scripts/agent/memory/retriever.py` | `FtsRetriever` | `class FtsRetriever` | FTS5 BM25 search with relevance / recency / resolution / recurrence rescoring. |
|  | `VectorRetriever` | `class VectorRetriever` | KNN search on episodic_events_vec using the sqlite-vec extension. |
|  | `HybridRetriever` | `class HybridRetriever` | FTS5 + optional KNN hybrid search with RRF merge. |
| `scripts/agent/memory/rrf.py` | `rrf_merge` | `def rrf_merge(hit_lists, k) -> list[EpisodicHit]` | Reciprocal Rank Fusion: merge multiple ranked hit lists by rank position. |
| `scripts/agent/memory/scoring.py` | `recency_boost` | `def recency_boost(created_at, recency_days) -> float` | Return 0.0–_RECENCY_MAX_BOOST based on age in days (newer = higher). |
|  | `context_boost` | `def context_boost(entry, project, repo, branch) -> float` | Return a context match boost based on branch, project, or repo match. |
|  | `score` | `def score(bm25_rank, hit, project, repo, recency_days, branch, query) -> float` | Combined score for one canonical event; higher is better. |
| `scripts/agent/memory/services.py` | `MemoryServices` | `class MemoryServices` | Facade over memory sub-services; injected into AppServices.memory. |
| `scripts/agent/memory/snippet_filter.py` | `FilteredSnippet` | `class FilteredSnippet` | Result of PII filtering on a snippet. |
|  | `TruncatedSnippet` | `class TruncatedSnippet` | Result of length enforcement on a snippet. |
|  | `filter_pii` | `def filter_pii(text) -> FilteredSnippet` | Redact PII from *text* using regex-based patterns. |
|  | `truncate_snippet` | `def truncate_snippet(text, max_length) -> TruncatedSnippet` | Truncate *text* to *max_length* characters with an indicator suffix. |
|  | `label_as_past_observation` | `def label_as_past_observation(text) -> str` | Return *text* with the past-observation label applied as its prefix. |
|  | `neutralize_snippet_text` | `def neutralize_snippet_text(text) -> str` | Return *text* as a single line that cannot forge the memory block header. |
|  | `build_memory_block` | `def build_memory_block(snippets) -> str` | Return the memory block for *snippets*, or an empty string for none. |
| `scripts/agent/memory/store.py` | `MemoryStore` | `class MemoryStore` | CRUD operations for memories, memories_fts, and memories_vec tables. |
| `scripts/agent/memory/types.py` | `SourceType` | `class SourceType` | Taxonomy of memory source types. |
|  | `EmbeddingErrorKind` | `class EmbeddingErrorKind` | Enumeration of embedding failure reasons. |
|  | `MemoryEntry` | `class MemoryEntry` | One persistent memory unit stored in JSONL and indexed in SQLite. |
|  | `MemoryQuery` | `class MemoryQuery` | Search parameters for memory retrieval. |
|  | `MemoryHit` | `class MemoryHit` | One ranked result from memory retrieval. |
|  | `EmbeddingResult` | `class EmbeddingResult` | Result of an embedding generation attempt. |
| `scripts/agent/memory/write_ops.py` | `add` | `def add(entry, embedding, embed_dim, *, db_config, db, capacity) -> None` | Insert a new MemoryEntry; sets created_at/updated_at if empty. |
|  | `upsert` | `def upsert(entry, embedding, embed_dim, *, db_config, db, capacity) -> None` | Insert or replace a MemoryEntry; updates updated_at. |
|  | `save_event` | `def save_event(event, embedding, embed_dim, *, db_config, db, capacity) -> None` | Insert or replace one canonical event and sync its required FTS entry. |
|  | `write_relation` | `def write_relation(source_event_id, target_event_id, relation_type, *, db_config, db) -> None` | Record one canonical relation between two events. |
|  | `increment_recurrence` | `def increment_recurrence(event_id, *, db_config, db) -> None` | Increment the recurrence counter of one canonical event. |
|  | `delete` | `def delete(memory_id, *, db_config, db, stop) -> MemoryMaintenanceResult` | Delete one entry by memory_id and return the measured outcome. |
<!-- END AUTO-GENERATED -->
