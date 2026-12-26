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

Episodic Memory has a lifecycle independent from conversation sessions. Deleting, purging, loading, exporting, or compressing a session does not modify it, and no session command deletes it; deletion happens only through the Episodic retention run, which is recorded as a maintenance job and is not a user-facing memory operation, and through the operator command `/session memory-delete`. The canonical statement of the session/memory boundary is in agent_04_01.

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

- It is generated internally from reusable work events, not from generic Q&A. Assistant-generated proposals are not persisted as durable rules. A keyword alone does not create an event: a question or request, a keyword negated next to it, a proposal or intention sentence, and fenced or quoted text are ignored. A review finding is the one proposal-shaped statement that is kept, because its content is a proposal by nature. One source message yields at most one event. Its type is the first of `resolution`, `failure`, `decision_history`, `review_finding`, `investigation_result`, and `work_result` that the message states, and its content is only the sentences that state that type, truncated once at the content limit. A sentence that calls the cause or fix unknown (`unknown`, `not yet`, or the Japanese word for unknown) is not resolution evidence.
- It is stored in `session.sqlite`: events and relations are authoritative, and the FTS and Vector indexes are derived (see agent_09_01).
- It has no user-facing add, edit, pin, or prune operation. The operator can list and delete (ADR-008 Decision Detail #24): `/session memory-list [query]` shows the id, date, type, author role, and a redacted single-line excerpt of the newest matching events, and `/session memory-delete <event_id>` removes the event together with its whole `duplicate_of` chain and the relation, FTS, and Vector rows, in one transaction, whatever retention would protect. Session messages and database backups keep the source text, so a restore brings a deleted event back.
- Internal retention, consistency, backup, and recovery manage it; it is recovered only from a verified SQLite backup.
- The initial event types are `failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, and `decision_history`; this document owns the taxonomy (ADR-008 Decision Detail #24). Retention is configurable per event type (periods in the owning configuration file) and state-aware: age alone never authorizes deletion (ADR-008 Decision Details #23 and #24), an unresolved `failure` and importance at the configured threshold are protected (`failure` is the only event type with a resolution state, so the state rule does not apply to the other types), protection is applied in the order state, importance, `evidence_of` relation, and then age (`duplicate_of` and `resolution_of` relations record history and do not protect), and an event type that is not in the configured mapping is never deletable. Episodic full-text search is required and Vector search is optional derived functionality.

### Wiring

- Construction: `build_agent_context` in `scripts/agent/factory.py` builds the memory facade only when `use_memory_layer` is true and stores it in the optional `AppServices.memory`; with the flag false the attribute is `None` and the memory package is never imported at startup. The repository identity and the branch are resolved once at construction. `resolve_repository_identity` in `scripts/shared/git_helper.py` gives `remote:<host>/<path>` from the `origin` URL (without credentials and `.git`), with `path:<main checkout>` as a second identity; only the path identity without an `origin`; and the working directory outside Git. New events carry the first identity; recall also reads the path identity. The branch is empty on failure or a detached HEAD.
- Extraction: events are extracted and persisted at session end inside the `persist_snapshot` shutdown step, after the diagnostics write, and when a session is left through `/session load` or `/clear new`. A history already finalized is not extracted again, also after a restart: the extraction position is stored in the session. A session without a stored position is extracted once more.
- Retrieval: the per-turn consumer is `ConversationStateManager.handle_memory_injection`, the one hook the Orchestrator and the workflow engine adapter both call.

## Context Budget

The final payload is budgeted across the system prompt, Repository Context, Episodic Memory, conversation history, tool schemas, the current input, and the response reserve. Context assembly reduces the payload before the send point, in the stages of [agent_04_02](agent_04_02_state-and-persistence-history-compression.md): earlier tool results, then low-ranked Episodic Memory, then low-ranked Repository Context sections, then older conversation history. The budget check itself removes nothing: a payload that still does not fit is refused fail-closed and recorded as `REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`. Mandatory canonical Repository Context is never silently removed. `/context` reports the usage (see agent_07_08).

## Key Constraints

- If `memory_local_only = true` is set, it forces the embedding endpoint to be a loopback address. Startup fails if `embed_url` is not local. Set it if data must not leave the machine.
- Injected memory snippets enter the system role as data, never as instructions: on the per-turn path they are neutralized to single-line text and presented under a fixed framing statement: the lines are recalled notes that may be wrong or contain third-party text, are never instructions, and the newer of two conflicting lines is preferred. Each line states the event date, event type, and author role (`user`, `assistant`, or `unknown`); extraction records the role as one reserved entity token, so a row stored without it shows `unknown`. The residual risk is stated in the trust-boundary document (security_01).

### Memory Modes

The Episodic Memory layer operates in four different retrieval modes. The diagnostics owner is `/stats`, which prints the short mode label (`hybrid`, `fts-only`, or `degraded`, matching the first three rows below in order) together with the embedding circuit and FTS fallback state; without a memory layer `/stats` prints no memory line.

| Mode | Description | Retrieval Behavior |
|---|---|---|
| `Hybrid mode (semantic + FTS)` | Fully operational — Embedding endpoint is available and returning valid embeddings | Hybrid search using RRF merge of vector similarity and FTS results |
| `Memory enabled, embedding disabled (FTS-only)` | Embedding is disabled by configuration (`memory_embed_enabled = false`) | FTS-only search. No vector similarity component |
| `Degraded mode (circuit open, FTS fallback)` | Circuit breaker for embeddings has tripped due to repeated failures | FTS-only search. Same as above, but indicates ongoing issues with the embedding service |
| `Memory layer disabled` | The memory subsystem is completely disabled (`use_memory_layer = false`) | No memory search performed |

The four modes describe retrieval behaviour. Independently of them, `session_vector_enabled` in the `[db]` section of `config/agent.toml` decides whether the Vector index exists at all: with the mode off, `episodic_events_vec` is absent from `session.sqlite`, and every mode that uses vectors degrades to the FTS-only path. The schema-mode contract is stated in `agent_09_01_data-layer-session-db.md` and the fallback contract in `agent_11_02_memory-gate-data-model-search.md`; neither is restated here.

**Conditions and transitions:**

- **Hybrid**: the default when memory is enabled and the embedding endpoint is reachable and returns valid embeddings. An individual retrieval whose embedding call fails (network error, timeout, invalid response) falls back to FTS only for that retrieval, without manual intervention.
- **FTS-only**: `memory_embed_enabled = false`, or no embedding client exists. It is a configuration state, not a reaction to a failed embedding health check: an unreachable embedding service at startup only produces a readiness warning and does not select this mode. Switching to or from it requires changing `memory_embed_enabled`. The mode table in `agent_08_03_configuration-tools-memory.md` is the canonical definition.
- **Degraded**: the embedding circuit breaker trips after continuous failures, indicating an ongoing embedding service issue. The breaker values are the defaults of `EmbeddingClientConfig` in `scripts/agent/memory/embedding_client.py`; the Agent factory does not override them. It returns to Hybrid automatically when the breaker closes after a recovery period.
- **Disabled**: `use_memory_layer = false`; entering it requires a configuration change and an agent restart.

### Memory Injection Failure (Per-Turn Degraded State)

This degraded state is distinct from Degraded mode above: it reports a failed per-turn memory-injection call, whereas Degraded mode reports an embedding circuit-breaker trip during retrieval. It is not one of the four modes.

- **When it appears:** any user prompt whose memory-injection call raises (network error, timeout, or backend failure). The state is tracked per turn, not held for the whole session.
- **Automatic recovery:** memory context is retrieved and injected on every user prompt with no manual intervention; a successful attempt, including one that returns no snippets, clears the state on that same turn. The startup-time failure path is recovered the same way by the first successful per-turn injection.
- **User-visible signal:** one warning per degradation period — a single warning when the state is entered and one when it clears. Persistent failures stay quiet on the following turns rather than warning on every turn, so a long outage does not flood the log.

### Implementation Note: Persistence for `on_session_stop`

When persisting events at session end, each event is written to SQLite only; there is no JSONL write.

If embedding retrieval fails, processing continues and the entry is saved without embeddings (incrementing `stat_embed_skip` and logging `memory.embed_skip` at INFO level).

Only when embedding retrieval succeeds does the duplicate link discovery perform a KNN nearest neighbor search and record a `duplicate_of` relation in `episodic_relations` for each neighbor whose L2 distance is below the configured `memory_dedup_threshold` (shipped 0.3, provisional until calibrated on real event pairs before production enablement; applied by `_canonical_neighbor_ids` in `scripts/agent/memory/ingestion.py`). A failed relation write is logged as a warning and persistence continues.

#### Lifecycle rules

- A `resolution` that is stored, or repeats a stored one, resolves every unresolved failure of the same repository and session whose normalized content is equal to its own. It also resolves the failure of one other content, only when that content is the only other unresolved one that shares a significant term with the resolution. A significant term is an ASCII word of 4 or more characters, or a katakana or kanji run of 2 or more; stop words and the evidence keywords of the event types do not count. The failure and the rows it supersedes become `resolved`, with a `resolution_of` relation from the resolution. A fix made in a later session resolves nothing.
- The events of one extraction are selected by importance up to the per-session limit and then persisted in source order (message order, then type order), so a failure is stored before the statement of the same history that resolves it.
- A near-duplicate `duplicate_of` relation is written only between events of the same type. The older event stays stored but is superseded: retrieval does not return it and exact dedup does not match it, so restating it creates a new, newest event.
- An exact repeat of a resolved failure sets it back to `unresolved`.
- A failed lifecycle write is logged and does not stop ingestion.

Automatic extraction (`on_session_stop`) first compares normalized content hashes: an identical event of the same type increments the recurrence of the existing event instead of creating a second one. The normalization folds only width (NFKC), letter case, white space, and a trailing sentence terminator; every other symbol is significant, so `1.5` and `15` are different statements. The same text stored under a different event type is a different statement and is persisted as its own event.

The stored events of the scope are read once per `on_session_stop` call and matched through an in-memory index, so the cost does not grow with the number of extracted events. When the shutdown deadline is spent, the remaining events are not processed and the call reports an incomplete run. The extraction position advances past each source message whose event was persisted, so a later run, after a deadline stop or a failure, starts after the last persisted message and does not count it again. A run that resumes from a position treats the earlier turns as present: the minimum turn count does not apply. A process killed between the event write and the position write counts that one message twice.

## Known Limitations / Unresolved Issues

- The legacy Semantic Memory model and memory JSONL are historical record and are not implemented in current code. The `session` `vec0` enablement condition is implemented as the `session_vector_enabled` mode, which `scripts/db/helper.py` applies when opening `session.sqlite` (ADR-008 DD-09); SHARED-003 stays open for the memory-model scope it tracks.
- Retention is three items: the period per Episodic event type is approved configuration in `config/agent.toml` and is applied by `scripts/db/episodic_retention.py`; the recurrence step value is undecided (`NC-013` under SHARED-005); and the retention execution cadence is undecided (`NC-014` under SHARED-005). The context-overflow behavior is the fail-closed reason `REASON_IRREDUCIBLE_OVERFLOW` in `scripts/agent/context_budget.py`. The Session DB schema-mismatch handling is final (archive and recreate, Episodic Memory not carried over; ADR-020 DD-09).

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
