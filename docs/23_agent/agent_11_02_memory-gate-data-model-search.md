---
title: "Memory Layer — Activation Gate, Data Model, and Search"
area: agent
tags:
  - agent
  - memory
  - search
related:
  - agent_11_01_memory-overview-and-modes.md
  - agent_11_03_memory-module-reference.md
  - agent_00_document-guide.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_08_03_configuration-tools-memory.md
---
# Memory Layer — Activation Gate, Data Model, and Search

- Operations and Observability → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)
- Configuration → [agent_08_03_configuration-tools-memory.md](agent_08_03_configuration-tools-memory.md)

## Purpose

Defines the three layers of activation gates that control the timing of memory operation execution, and how each module behaves when disabled.

## Design Intent

The memory layer is controlled by three independent gates: complete bypass via a config flag, phased fallback via embedding client enablement, and a single entry point via a facade. This ensures the implementation guarantee that the memory layer remains optional.

## Responsibility Boundary

- **Memory Layer owns:** Memory operation lifecycle (injection at session start, response to user prompts, extraction at session end).
- **Memory Layer does NOT own:** LLM context generation, tool execution, or RAG document search.

## Key Constraints

- If `use_memory_layer = false` is set, the memory service is not constructed and all memory operations are completely bypassed.
- If the embedding endpoint is unavailable, `HybridRetriever.search()` falls back to FTS5 only.
- `VectorRetriever.knn_search()` raises an `OperationalError` if the `episodic_events_vec` table does not exist (exceptions propagate if embeddings are enabled while tables are uninitialized).

## Operational Notes

- `/stats` reports the embedding circuit and FTS fallback state.
- If embeddings are unavailable, the system falls back to FTS only (no manual intervention required).

## Known Limitations

None currently known.

## Data Model

### EpisodicEvent (Stored in `session.sqlite`)

An `EpisodicEvent` (`agent/memory/models.py`) carries the event type, the resolution state, the `repository` and `branch` context, the provenance session, turn, and tool-call identifiers, `content` and `summary`, the extracted `entities`, a recurrence count, an importance value, and UTC timestamps. The event types are `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, and `decision_history` (agent_11_01). The authoritative tables are `episodic_events` and `episodic_relations`; `episodic_events_fts` and `episodic_events_vec` are derived indexes (Explicit in code — `scripts/db/schema_sql.py`). The legacy `MemoryEntry` DTO and the `memories`, `memories_fts`, `memories_vec`, and `memory_links` tables belong to the retired dual model, remain until SHARED-003 is resolved, and are not part of the current data model.

> **Repository and branch filtering:** Retrieval applies two hard filters by exact comparison, `repository` and `branch`. An empty value matches only events that also carry an empty value, so an event of another repository or branch is excluded, not deprioritized. The current session's own events are excluded as well; an event with no session is kept.

Storage ownership (SQLite as source of truth, FTS/vector as derived indexes, no JSONL) is defined in [agent_09_01](agent_09_01_data-layer-session-db.md).

### MemorySnippet (Injected into LLM Context)

A `MemorySnippet` is the formatted text and the relevance score (RRF merge rank or FTS5 rank).

## Search Strategies

### FTS5 (Full-Text Search)

- **Engine:** SQLite FTS5 with BM25 ranking
- **Index:** `episodic_events_fts` over `content`, `summary`, and `entities`; the BM25 rank is rescored with resolution, recurrence, recency, and repository and branch match factors
- **Fallback:** Used when `EmbeddingClient.enabled=False`, when embeddings are not returned, or when the KNN search fails or returns nothing
- **Strengths:** Exact keyword matching, no API dependency, fast for small datasets
- **Weaknesses:** No semantic understanding

### KNN (K-Nearest Neighbors)

- **Engine:** sqlite-vec extension using L2 distance
- **Index:** Dense embedding vectors in `episodic_events_vec`
- **Requirements:** `EmbeddingClient.enabled=True` along with a valid embedding API endpoint
- **Strengths:** Semantic similarity matching, language agnostic
- **Weaknesses:** Requires embedding API calls, requires loading the `sqlite-vec` extension

### Hybrid (RRF Merge)

- **Engine:** Integrates FTS5 and KNN results using Reciprocal Rank Fusion (RRF)
- **Formula:** `rrf_score = 1.0 / (k + rank + 1)`. Where `k` is `memory_rrf_k` (value: see `MemoryConfig` in `scripts/agent/config_dataclasses.py`) and `rank` is 0-indexed
- **Result:** De-duplicated and sorted by descending RRF score
- **Strengths:** Benefits from both methods regardless of query type
- **Weaknesses:** High latency (two searches + merge). Requires embedding API

---

## Disabled Behavior

- `use_memory_layer=False` → `ctx.services.memory` is `None`, skipping all memory operations.
- `EmbeddingClient.enabled=False` → `fetch()` returns a `DISABLED` error, falling back to FTS5 search.

## Keywords

- activation gate
- disabled behavior by module
- EpisodicEvent
- MemorySnippet
- FTS5
- KNN
- hybrid RRF
- disabled behavior
