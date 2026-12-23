---
title: "Memory Layer — Module Reference"
area: agent
tags:
  - agent
  - memory
  - module-reference
  - types
  - store
  - retrieval-injection
  - extraction-facade
  - write-ops
  - scoring
  - rrf
related:
  - agent_00_document-guide.md
  - agent_11_01_memory-overview-and-modes.md
  - agent_11_02_memory-gate-data-model-search.md
  - agent_11_04_memory-module-reference-generated.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_08_03_configuration-tools-memory.md
---

# Memory Layer — Module Reference

- Operations and Observability → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)
- Configuration → [agent_08_03_configuration-tools-memory.md](agent_08_03_configuration-tools-memory.md)

## Purpose

Defines the responsibility boundaries of the Episodic Memory Layer's modules: core types and the SQLite store; search (FTS5 + KNN + hybrid) and lifecycle injection; rule-based extraction, the HTTP embedding client and the facade; scoring, RRF merging and the FTS5 query builder. The JSONL, import, rebuild and pin operations are historical record under SHARED-003 (see Retired by ADR-008). The module and signature inventory is the generated reference [agent_11_04](agent_11_04_memory-module-reference-generated.md); this page states responsibilities and contracts only.

## Design Intent

Since the Episodic Memory Layer is optional, all public APIs are designed to be safely guarded when `ctx.services.memory is None`. Core types are defined as immutable DTOs stored in SQLite.

## Responsibility Boundary

- **Episodic Memory Layer owns:** Persistence, search, and injection of Episodic Memory entries.
- **Episodic Memory Layer does NOT own:** LLM context generation, tool execution, or RAG document search.

## Key Constraints

### Common

- Gate behavior (`use_memory_layer = false` bypass) and the cause-aware vector fallback contract (`HybridRetriever.search` degradation, `VectorRetriever.knn_search` propagation, missing `episodic_events_vec`) are defined in [agent_11_02](agent_11_02_memory-gate-data-model-search.md).

### Core and Store

- The `MemoryStore` read accessor `iter_events` in `scripts/agent/memory/store.py` walks every canonical event of the scope in ordered batches (`event_time` descending, then `event_id` descending) under exact `repository` and `branch` filters (a filter value that is not `None` must match the row exactly) and carries no cap. Ranking belongs to retrieval.
- `embed_dim` is owned by `MemoryStore`: a constructor argument exposed as a read-only accessor (`scripts/agent/memory/store.py`). The dimension is a fixed code-level constant from `scripts/shared/vector_validation.py::get_embedding_dims()`, not a config field; the caller supplies it at construction, and the write path falls back to the same constant when it is unset. `_build_memory_services` in `scripts/agent/factory.py` constructs `MemoryStore(embed_dim=get_embedding_dims(), ...)`, and ingestion passes the value to `save_event` as the expected embedding length.

### Retrieval and Injection

- `HybridRetriever.search()` runs the FTS-only path or the RRF merge per the cause-aware contract on [agent_11_02](agent_11_02_memory-gate-data-model-search.md); the mode used by a retrieval is observable on the retriever instance.
- Default `InjectionPolicy`: `max_episodic` (episodic memories per turn) and `max_snippet_length` (characters per snippet); configured values apply where `_build_memory_services` in `scripts/agent/factory.py` constructs the layer, and the defaults are defined once in `scripts/shared/memory_defaults.py`. The semantic injection count key was removed with the retired dual model (SHARED-003); `memory_min_importance` was removed with it (see [agent_08_03](agent_08_03_configuration-tools-memory.md)).
- `knn_search` uses L2/Euclidean distance metric (explicit `distance_metric=L2` in vec0 DDL).

### Extraction and Facade

- When `EmbeddingClient.enabled=False`, `fetch()` returns `EmbeddingResult(success=False, error_kind=DISABLED)` immediately without making an HTTP call.
- Automatic extraction (`on_session_stop`) increments the recurrence of the existing event when a new event has identical normalized content and the same event type, instead of creating a second event. A near-duplicate neighbor found through embeddings is recorded as a `duplicate_of` relation when its L2 distance is below the configured `memory_dedup_threshold` (shipped 0.3, provisional until calibrated).

### Ops and Scoring

- A failed write of a `duplicate_of` relation to `episodic_relations` is logged as a warning and persistence continues.

## Operational Notes

### Core and Store

- There is no session-scoped memory deletion: Episodic Memory is independent of the source session and is retained internally (state-aware per event type; the period per event type is approved configuration in `config/agent.toml`, SHARED-005; the recurrence step value and the execution cadence are undecided, `NC-013` and `NC-014`).
- Retrieval for injection excludes memories whose provenance `session_id` equals the current session, because that session's restored history is already in context. Injection passes the session id to the retriever, which applies the exclusion in SQL before the result limit, so excluded rows never consume the cap.
- Chunk splitting occurs for content exceeding `memory_max_content_chars`. This is a limit per chunk, not on total content volume.

### Retrieval and Injection

- **Repository and Branch Filters:** Retrieval applies hard filters by exact comparison of `repository` and `branch`; an empty value matches only events that also carry an empty value.
- If `get_repo_info()` fails or HEAD is detached, the branch defaults to `""`, which then matches only events recorded with an empty branch.
- Duplicate detection during ingestion applies the same repository and branch filters, so a comparison stays inside the current repository and branch.
- Snippets are subject to PII filtering and length limits (integrated with `snippet_filter.py`).

### Extraction and Facade

- `/stats` prints the memory mode (`hybrid`, `fts-only`, `degraded`; no memory line is printed without a layer), the embedding circuit and FTS fallback state, and the embed-skip count, all read live through `MemoryServices.get_counters()`; the embed-skip count is also logged in the `on_session_stop()` summary.

## Retired by ADR-008

The JSONL store, JSONL import, rebuild operations, and pin operations belong to the retired dual
memory model and the JSONL archive. They are historical record tracked under SHARED-003, are not
present in `scripts/agent/memory/`, and are not supported API. The manual-write operations
(`save_event` in `write_ops.py`) are not retired: they are the live write path, called by
session-end extraction from `scripts/agent/memory/ingestion.py`.

## Known Limitations

- If a single source message is split into multiple chunks, each appears as an independent hit during search (fragmentation).

## Keywords

- agent
- memory
- module-reference
- types
- store
- retrieval-injection
- extraction-facade
- write-ops
- scoring
- rrf
