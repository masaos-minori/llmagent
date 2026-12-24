---
title: "Memory Layer — Repository Context and Episodic Memory"
area: agent
tags:
  - agent
  - memory
  - overview
related:
  - agent_11_02_memory-gate-data-model-search.md
  - agent_11_03_memory-module-reference.md
  - agent_00_document-guide.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_08_03_configuration-tools-memory.md
---
# Memory Layer — Repository Context and Episodic Memory

- Operations and Observability → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)
- Configuration → [agent_08_03_configuration-tools-memory.md](agent_08_03_configuration-tools-memory.md)

## Purpose

To allow understanding of the responsibilities and public API scope of modules under `scripts/agent/memory/` without reading the source code.

## Design Intent

The Agent has two separate context mechanisms (ADR-008 Decision Detail #24). Repository Context is read-only context loaded from explicitly configured repository files. Episodic Memory is the Agent's only persistent long-term memory. They are separate because their sources, lifecycles, and recovery differ: Repository Context follows its source files, while Episodic Memory follows the Session DB.

The Episodic Memory layer is **optional**. Since RAG already provides search capabilities, it is limited to a complementary role. It falls back to FTS5 even if the embedding endpoint is unavailable, ensuring sessions are not interrupted.

### Independence from Conversation Sessions

Episodic Memory has a lifecycle independent from conversation sessions. Deleting, purging, loading, exporting, undoing, or compressing a session does not modify it, and no command gives users a way to delete it; deletion happens only through the Episodic retention run, which is recorded as a maintenance job and is not a user-facing memory operation. Its retention and consistency are managed internally (retention is configurable per event type and state-aware, and age alone never authorizes deletion (ADR-008 Decision Details #23 and #24); the periods are configured per event type in the owning configuration file, and unresolved state and importance at the configured threshold are protected before the age rule). The canonical statement of the session/memory boundary is in agent_04_01.

## Responsibility Boundary

- **Episodic Memory Layer owns:** Cross-session restoration of reusable work context.
- **Repository Context owns:** Read-only context taken from configured repository files for the active turn.
- **Neither owns:** RAG document search, LLM context generation, or tool execution.

## Repository Context

Repository Context is read-only context taken from explicitly configured repository files. The source files stay authoritative.

- It is not persisted: it is not stored in SQLite or JSONL, it is not part of the Session DB backup, and it has no persistent FTS or Vector index.
- When enabled, the first turn that needs it builds the initial snapshot, and `/reload` rebuilds it atomically (all sources load into a candidate snapshot; a validation failure rejects the complete reload and keeps the active snapshot; the next turn reads the new snapshot).
- Selected sections are injected only for the active turn.
- The exact token counts the fill stage decides on are measured by the caller, one tokenizer request per candidate section per turn with the retained 3.0 s default request timeout. The candidate count is uncapped when `repository_context_max_files = 0`, so the operator bounds the per-turn cost through the configured source list.
- An unconfigured `tokenize_url`, an unavailable shared HTTP client, or a tokenizer that raises leaves the stage with no exact count to decide on, so it fills nothing and records `exact-count-unavailable` in the same `stage:count` shape as `no-match` and `budget`, and no block is injected. The length estimate is display-only and is never used for this decision.
- The source list, the per-source `authority`, and the limits are set by the `repository_context_*` keys of `config/agent.toml`; the section is disabled by default.

## Episodic Memory

Episodic Memory is the Agent's only persistent long-term memory.

- It is generated internally from reusable work events, not from generic Q&A. Assistant-generated proposals are not persisted as durable rules.
- It is stored in `session.sqlite`: events and relations are authoritative, and the FTS and Vector indexes are derived (see agent_09_01).
- It has no user-facing add, list, search, pin, delete, prune, or rebuild operation.
- Internal retention, consistency, backup, and recovery manage it; it is recovered only from a verified SQLite backup.
- The initial event types are `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, and `decision_history`; this document owns the taxonomy (ADR-008 Decision Detail #24). Retention is configurable per event type and state-aware: age alone never authorizes deletion, protection is applied in the order state, importance, relation, and then age, and an event type that is not in the configured mapping is never deletable. Episodic full-text search is required and Vector search is optional derived functionality.

### Wiring

- Construction: `build_agent_context` in `scripts/agent/factory.py` builds the memory facade only when `use_memory_layer` is true and stores it in the optional `AppServices.memory`; with the flag false the attribute is `None` and the memory package is never imported at startup. The repository scope stays empty and the branch is resolved once at construction (an empty branch, the global scope, on failure or a detached HEAD).
- Extraction: events are extracted and persisted at session end inside the `persist_snapshot` shutdown step, after the diagnostics write, and when a session is left through `/session load` or `/clear new`. A history already finalized is not extracted again.
- Retrieval: the per-turn consumer is `ConversationStateManager.handle_memory_injection`, the one hook the Orchestrator and the workflow engine adapter both call.

## Context Budget

The final payload is budgeted across the system prompt, Repository Context, Episodic Memory, conversation history, tool schemas, the current input, and the response reserve. The budget evaluation classifies content in this reduction order: low-ranked Episodic Memory, then low-ranked Repository Context sections, then older conversation history, and the diagnostics report that classification. The turn path removes nothing at the send point: a payload that would need a reduction is refused fail-closed and recorded as `REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`. Mandatory canonical Repository Context is never silently removed. `/context` reports the usage (see agent_07_08).

## Key Constraints

- If `memory_local_only = true` is set, it forces the embedding endpoint to be a loopback address. Startup fails if `embed_url` is not local.
- Injected memory snippets enter the system role as data, never as instructions: on the per-turn path they are neutralized to single-line text and presented under a fixed framing statement that marks them as recalled notes. The residual risk is stated in the trust-boundary document (security_01).

### Memory Modes

The Episodic Memory layer operates in four different retrieval modes. The diagnostics owner is `/stats`, which prints the short mode label (`hybrid`, `fts-only`, or `degraded`, matching the first three rows below in order) together with the embedding circuit and FTS fallback state; without a memory layer `/stats` prints no memory line.

| Mode | Description | Retrieval Behavior |
|---|---|---|
| `Hybrid mode (semantic + FTS)` | Fully operational — Embedding endpoint is available and returning valid embeddings | Hybrid search using RRF merge of vector similarity and FTS results |
| `Memory enabled, embedding disabled (FTS-only)` | Embedding is disabled by configuration (`memory_embed_enabled = false`) | FTS-only search. No vector similarity component |
| `Degraded mode (circuit open, FTS fallback)` | Circuit breaker for embeddings has tripped due to repeated failures | FTS-only search. Same as above, but indicates ongoing issues with the embedding service |
| `Memory layer disabled` | The memory subsystem is completely disabled (`use_memory_layer = false`) | No memory search performed |

The four modes describe retrieval behaviour. Independently of them, `session_vector_enabled` in the `[db]` section of `config/agent.toml` decides whether the Vector index exists at all: with the mode off, `episodic_events_vec` is absent from `session.sqlite`, and every mode that uses vectors degrades to the FTS-only path. The schema-mode contract is stated in `agent_09_01_data-layer-session-db.md` and the fallback contract in `agent_11_02_memory-gate-data-model-search.md`; neither is restated here.

**Conditions for each mode:**

- **Hybrid mode**: Default when memory is enabled, the embedding endpoint is reachable, and returns valid embeddings.
- **FTS-only**: When `memory_embed_enabled = false` (or no embedding client exists), only FTS is used. This is a configuration state, not a reaction to a failed embedding health check: an unreachable embedding service at startup only produces a readiness warning and does not select this mode. The mode table in `agent_08_03_configuration-tools-memory.md` is the canonical definition. Separately, an individual retrieval whose embedding call fails (network error, timeout, invalid response) falls back to FTS only for that retrieval; this happens automatically without manual intervention.
- **Degraded mode**: When the embedding circuit breaker trips due to continuous failures. The circuit breaker values are the defaults of `EmbeddingClientConfig` in `scripts/agent/memory/embedding_client.py`; the Agent factory does not override them. Degraded mode uses the same FTS fallback as above but indicates an ongoing issue with the embedding service.
- **Disabled**: When `use_memory_layer = false` is set in `config/agent.toml`. No memory search is performed regardless of embedding availability.

**Transitions between modes:**

- Hybrid → FTS-only: Requires configuration change (`memory_embed_enabled`). Individual retrievals fall back to FTS automatically on embedding failure.
- FTS-only → Hybrid: Requires configuration change (`memory_embed_enabled`).
- Degraded → Hybrid: Automatic transition when the circuit breaker closes after a recovery period.
- Any → Disabled: Requires configuration change and agent restart.

### Memory Injection Failure (Per-Turn Degraded State)

This degraded state is distinct from Degraded mode above: it reports a failed per-turn memory-injection call, whereas Degraded mode reports an embedding circuit-breaker trip during retrieval. It is not one of the four modes.

- **When it appears:** any user prompt whose memory-injection call raises (network error, timeout, or backend failure). The state is tracked per turn, not held for the whole session.
- **Automatic recovery:** memory context is retrieved and injected on every user prompt with no manual intervention; a successful attempt, including one that returns no snippets, clears the state on that same turn. The startup-time failure path is recovered the same way by the first successful per-turn injection.
- **User-visible signal:** one warning per degradation period — a single warning when the state is entered and one when it clears. Persistent failures stay quiet on the following turns rather than warning on every turn, so a long outage does not flood the log.

### Implementation Note: Persistence for `on_session_stop`

When persisting events at session end, each event is written to SQLite only; there is no JSONL write.

If embedding retrieval fails, processing continues and the entry is saved without embeddings (incrementing `stat_embed_skip` and logging `memory.embed_skip` at INFO level).

Only when embedding retrieval succeeds does the duplicate link discovery perform a KNN nearest neighbor search and record a `duplicate_of` relation in `episodic_relations` for each neighbor whose L2 distance is below the configured `memory_dedup_threshold` (shipped 0.3, provisional until calibrated on real event pairs before production enablement; applied by `_canonical_neighbor_ids` in `scripts/agent/memory/ingestion.py`). A failed relation write is logged as a warning and persistence continues.

Automatic extraction (`on_session_stop`) first compares normalized content hashes: an identical event of the same type increments the recurrence of the existing event instead of creating a second one. The same text stored under a different event type is a different statement and is persisted as its own event.

The stored events of the scope are read once per `on_session_stop` call and matched through an in-memory index, so the cost does not grow with the number of extracted events. When the shutdown deadline is spent, the remaining events are not processed, the call reports an incomplete run, and the session is not recorded as finalized, so a later stop can complete it.

## Operational Notes

- Set `memory_local_only = true` if data must not leave the machine.
- `/stats` reports the embedding circuit and FTS fallback state; the mode names above follow from the configuration and the circuit state.

## Known Limitations / Unresolved Issues

- The legacy Semantic Memory model and memory JSONL are historical record and are not implemented in current code. The `session` `vec0` enablement condition is implemented as the `session_vector_enabled` mode, which `scripts/db/helper.py` applies when opening `session.sqlite` (ADR-008 DD-09); SHARED-003 stays open for the memory-model scope it tracks.
- Retention is three items: the period per Episodic event type is approved configuration in `config/agent.toml` and is applied by `scripts/db/episodic_retention.py`; the recurrence step value is undecided (`NC-013` under SHARED-005); and the retention execution cadence is undecided (`NC-014` under SHARED-005). The context-overflow behavior is the fail-closed reason `REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`. The Session DB schema-mismatch handling is final (archive and recreate, Episodic Memory not carried over; ADR-008 Decision Detail #22).

## Keywords

- repository context
- episodic memory
- memory layer
- memory modes
- optional memory layer
- FTS5 fallback
- embedding endpoint
- deduplication
- on_session_stop
- ctx.services.memory
