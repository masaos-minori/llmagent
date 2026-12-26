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
- `HybridRetriever.search()` degrades to the FTS-only path for that retrieval when no embedding is supplied, when the vector schema mode is off (`session_vector_enabled`), or when the Vector lookup fails because the capability itself is absent (the `episodic_events_vec` table or the `vec0` extension).
- An `OperationalError` that does not name a missing vector capability is a query-integrity failure: it propagates out of `HybridRetriever.search()` and out of a direct `VectorRetriever.knn_search()` call instead of silently returning fewer hits.
- A retrieval score is an ordering value for one retrieval: the hybrid score is the RRF merge rank, the FTS-only score is the FTS5 BM25 relevance raised by the retrieval factors. Scores are comparable only within results of the same mode, and neither is a semantic distance nor a probability.

## Operational Notes

- `/stats` reports the embedding circuit and FTS fallback state.
- If embeddings are unavailable, the system falls back to FTS only (no manual intervention required).

## Known Limitations

None currently known.

## Data Model

### EpisodicEvent (Stored in `session.sqlite`)

An `EpisodicEvent` (`agent/memory/models.py`) carries the event type, the resolution state, the `repository` and `branch` context, the provenance session, turn, and tool-call identifiers, `content` and `summary`, the extracted `entities`, a recurrence count, an importance value, and UTC timestamps. The event types are `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, and `decision_history` (agent_11_01). The authoritative tables are `episodic_events` and `episodic_relations`; `episodic_events_fts` is a derived index present in both schema modes, and `episodic_events_vec` is a derived index only in the vector-enabled mode (Explicit in code — `scripts/db/schema_sql.py`; table inventory: [agent_09_01](agent_09_01_data-layer-session-db.md)). The `MemoryEntry` DTO and the `memories`, `memories_fts`, `memories_vec`, and `memory_links` tables belong to the retired dual model: historical record tracked under SHARED-003, not declared in the current schema.

> **Repository scope and branch ranking:** Retrieval filters on the repository only: the current identity, its path identity, and, while `memory_recall_unscoped` is true, rows with an empty repository. Rows of another repository are never returned, whatever their branch. The branch never filters; in text search a same-branch row of the same repository ranks above an otherwise equal one. The current session's own events are excluded as well; an event with no session is kept. A superseded event (the target of a `duplicate_of` relation from an event of the same type, see [agent_11_01](agent_11_01_memory-overview-and-modes.md)) is not returned.

On write, exact dedup compares the normalized content hash and the event type of the new event against every stored event of the same primary repository identity, across branches, read through the store's ordered full-scope accessor (`iter_events` in `scripts/agent/memory/store.py`) rather than a capped event list, so a capped page cannot hide a duplicate. The near-duplicate `duplicate_of` relation is bounded by the configured `memory_dedup_threshold` L2 distance, described on [agent_11_01](agent_11_01_memory-overview-and-modes.md).

Storage ownership (SQLite as source of truth, FTS/vector as derived indexes, no JSONL) is defined in [agent_09_01](agent_09_01_data-layer-session-db.md).

### MemorySnippet (Injected into LLM Context)

A `MemorySnippet` carries the formatted text and its score, and no other field. The label of a recalled `failure` also states `unresolved` or `resolved`. There is no automatic contradiction detection: two recalled lines that disagree are told apart only by the date in the label, and the block framing asks the model to prefer the newer one. The score is the ordering value of the mode that produced the hit (Key Constraints).

## Search Strategies

### FTS5 (Full-Text Search)

- **Engine:** SQLite FTS5 with BM25 ranking
- **Index:** `episodic_events_fts` indexes `content`, `summary`, and `entities`; `event_id` is unindexed
- **Query terms:** A retrieval builds its terms scoped to `content` and `summary` only; a term matching only the `entities` column does not match
- **Rescoring:** The BM25 relevance is multiplied by one plus the event factors: resolution, recurrence, recency, and repository and branch match (the branch factor applies only inside the same repository). All factors together add at most 5 percent, so they reorder only near-equal matches
- **Relevance floor:** The query joins its terms with `OR`, so hits whose BM25 relevance is below 0.2 of the best hit of the same query are dropped; a lone hit is kept
- **Fallback:** The FTS-only path (Key Constraints) needs no embedding API and no `vec0` load
- **Japanese text:** the index and the query share one segmentation (`scripts/agent/memory/fts_text.py`): each Japanese run is replaced by Sudachi normalized forms (split mode C plus the differing mode A parts), and `episodic_events` keeps the original text. Queries keep only content words. A two-character term is found when Sudachi yields it as a word; a query with no content word returns no lexical hit. A segmentation failure falls back to the raw text with a warning. Segmentation was chosen over the `trigram` tokenizer, which changes the table definition and misses two-character words.
- **Rebuild:** `/session memory-rebuild-fts` rebuilds the index from `episodic_events` in one transaction. Run it once for rows stored before segmentation; until then those rows match only non-Japanese words and exact whole runs.

### KNN (K-Nearest Neighbors)

- **Engine:** sqlite-vec extension using L2/Euclidean distance (explicit `distance_metric=L2` in the `vec0` DDL)
- **Index:** Dense embedding vectors in `episodic_events_vec`, vector-enabled mode only
- **Requirements:** `EmbeddingClient.enabled=True` along with a valid embedding API endpoint; the hit score is the negated L2 distance and the embeddings are not normalized, so ranking is magnitude-sensitive
- **Errors:** A 4xx response other than 408 and 429 means the service refused that input: it is not retried and does not count toward the circuit breaker. 408, 429, 5xx, and transport errors are retried and counted. The recall query is cut to `memory_embed_query_max_chars` after secret masking
- **Scope and bound:** the repository and current-session filters are applied before the neighbour search, as a pre-filter on the vector query, so nearer out-of-scope vectors do not reduce the result; the neighbour count `k` is capped at 4096, the `vec0` maximum, and a larger request is truncated with a warning

### Hybrid (RRF Merge)

- **Engine:** Integrates FTS5 and KNN results using Reciprocal Rank Fusion (RRF)
- **Formula:** `rrf_score = 1.0 / (k + rank + 1)`. Where `k` is `memory_rrf_k` (value: see `MemoryConfig` in `scripts/agent/config_dataclasses.py`) and `rank` is 0-indexed
- **Distance floor:** vector hits farther than `memory_vector_max_distance` are dropped before the merge (`0` keeps all). Dropping every vector hit is not counted as a text-only fallback
- **Stop words:** the text query keeps content words only (English function words and light Japanese words are removed); a query without content words returns no text hit. The index text is unchanged
- **Result:** De-duplicated; each RRF score is multiplied by one plus the event factors (resolution, recurrence, recency, repository and branch) and sorted in descending order. The boost has the same 5 percent maximum as in the FTS-only path; the relevance floor applies to the text candidates before fusion. Degrades to the FTS-only path per the Key Constraints when the Vector capability is absent

---

## Disabled Behavior

- `use_memory_layer=False` → `ctx.services.memory` is `None`, skipping all memory operations.
- `EmbeddingClient.enabled=False` → `fetch()` immediately returns `EmbeddingResult(success=False, error_kind=DISABLED)` without making an HTTP call, and search falls back to FTS5.

## Keywords

- activation gate
- disabled behavior by module
- EpisodicEvent
- MemorySnippet
- FTS5
- KNN
- hybrid RRF
- disabled behavior
