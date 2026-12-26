---
title: "Agent State and Persistence - State Model and Session Persistence"
area: agent
tags:
  - agent
  - state
  - persistence
  - agentcontext
  - session
related:
  - agent_00_document-guide.md
  - agent_04_02_state-and-persistence-history-compression.md
  - agent_04_03_state-and-persistence-platform-databases.md
  - agent_02_runtime-architecture.md
  - agent_03_01_turn-processing-flow-overview.md
  - agent_09_01_data-layer-session-db.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
---

# Agent State and Persistence

- Runtime Architecture → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)
- Turn Flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
- Data Layer (Schema) → [agent_09_01_data-layer-session-db.md](agent_09_01_data-layer-session-db.md)

## Purpose

Documents the relationship between session persistence and conversation history in the database.

## Design Intent

### Session Persistence Design Intent

`AgentSession` manages the session and message tables in `session.sqlite`. A session row is created at REPL start, each turn's messages are appended, `/session load <id>` reconstructs `ctx.conv.history` from stored messages, and `/session delete <id>` removes the session together with its messages (cascade). `/session load` keeps the conversation summary of a compressed session: one canonical summary row, recognized by a shared constant, is restored after the current prompt, while every other persisted system row is still dropped.

`session_id` is mutable on restore: `/session load` reassigns the live session's `session_id` as part of its transition commit, and every message write takes the current session id, so post-restore turns are attributed to the restored session.

#### Session generation and target

The live session carries a monotonically increasing generation. It is runtime-only state (no schema column) that advances on every session id change, including a reload of the same id. An immutable session target pairs the session id with the generation. Work that must land in the session that started it, such as title generation, carries the target captured when it was created - one captured target governs every write of a title flow, the generated write and the fallback write both checked against the same value - and is refused when the live session id or generation no longer matches, so a late result cannot change the current session. Title-generation pending state is tracked per session id, so a title task of an earlier session cannot flip it for the current one. Background tasks are registered with their type, instance, session id, and generation, and their failures are grouped by type.

#### Transition and persistence snapshots

A session transition (`/session load` and `/clear new`, see [agent_07_07](agent_07_07_cli-and-commands-slash-commands-session-mcp.md) for the command semantics) works from an immutable snapshot of the live session fields: id, generation, history, and statistics. The new state is built off to the side, all fields are committed together, and the snapshot is restored when any step fails. Shutdown persistence takes one immutable snapshot (session id, generation, a copy of the history, turn id, and statistics) and uses it for both Memory extraction and diagnostics; persistence is refused when the generation changed since the capture. Memory extraction creates new entries on every run, so a session is not extracted again until persisted rows exist beyond its finalized boundary marker. The marker is stored in the session as a memory position row, so it survives a restart.

### Message Saving Rules

`save(role, content)` only saves valid roles: `user`, `assistant`, `tool`, `system`. Invalid roles or missing `session_id` are skipped with a logged warning.

Context reduction appends `system` rows holding the summary and the reduction state; stored messages are not rewritten.

### Turn Persistence Boundary

A single turn-persistence boundary makes one agent turn's session-DB persistence all-or-nothing against persistence failures and against aborts of a turn that ran no side-effecting tool. One boundary is materialized per turn and owns every `messages` write for that turn: each turn-path writer routes its writes through the boundary instead of writing the repository directly. Each write and the compensation delete run to completion before a cancellation propagates, so a finished write always counts as committed. The guarantee is not a single transaction: the user row, each tool-call row, each tool round, and the final answer commit separately, so a killed process can leave a partial turn, which load-time repair pairs. One `messages` write is outside the boundary: the memory position row, which `save_memory_position` appends. It can be written during a turn for earlier turns' rows, and compensation leaves it, because the position it records belongs to rows that compensation retains.

On any persistence failure inside the turn, the boundary compensates and surfaces a distinct error:

- **Compensation.** Only the turn's own rows are removed — those with a `message_id` greater than the turn-start marker, where the marker is the highest `message_id` present when the turn begins. Rows at or below the marker, including the marker row and every prior turn, are retained. Rows appended by a context reduction during the turn are above the marker and are removed with them. The in-memory `ctx.conv.history` and reduction state are restored to the snapshot captured at turn start.
- **Compensation status.** The outcome of compensation is reported as a status: `completed` for a clean rollback, `failed` when the compensation itself raised, and `not_needed` when no write had committed. The status is carried on the persistence error, so the caller can distinguish a clean rollback from a failed compensation; no production path sets or reads the `TurnResult` field.
- **Dedicated error type.** A database failure inside the turn is raised as the dedicated conversation-persistence error type (wrapping the underlying database error), never a raw database error. It propagates from the boundary through the orchestrator, which records a distinct persistence error kind, to the REPL, which surfaces a dedicated "turn not persisted, history rolled back" message rather than the generic error format. The public error string carries the message plus the masked exception type name only; raw database detail stays on the wrapped cause for internal logs.

A session whose compensation failed is marked degraded. While it stays degraded the next turn is refused at the turn entry, and the REPL reports the refusal instead of dispatching a turn; a session transition starts a fresh, non-degraded session because it advances the generation. While the session is degraded the REPL accepts exactly `/session load <id>` and `/clear new` and refuses every other line, including `/compact` and normal turns. A successful transition, including loading the same id, leaves the new session non-degraded; a failed transition rolls the identity back and the previous session stays degraded. The criteria that clear the state without a transition are not defined yet — clearing is a separate follow-up work item.

**Other aborts.** When an exception other than a persistence failure escapes a turn, cancellation included, a turn that ran no side-effecting tool is rolled back. A turn that ran one keeps its rows and history, because they are the only record of the effect; an unanswered tool call left in live history is paired in memory. A persistence failure still compensates the whole turn, because its rows cannot be trusted to be complete.

This boundary is a failure-triggered path, distinct from the save rules above; it does not change their semantics. Rows retained by compensation remain subject to context reduction.

### Single Writer per Session

One process at a time works on a session. The process holds an exclusive advisory lock (`flock`) per current session, on an empty file under `<session_db_path>.lock.d/` (`scripts/shared/session_lock.py`). The kernel releases the lock when the process ends, so a crash leaves nothing to clean up.

- Starting, `/session load`, and `/clear new` hold the lock of the current session. A target in use by another process is refused and the current session and its lock stay unchanged; a transition that rolls back releases the lock it took.
- `/session delete` and the retention purge leave a session in use in place.
- A write to a session whose row no longer exists reports that condition, says to start a new session with `/clear new`, and marks the session degraded.

Limits: the lock is per session, so processes on different sessions run side by side. It works on a single host with a local filesystem; it gives no protection across hosts that share a database over a network filesystem, or against tools that write the database without taking the lock. Lock files are never removed.

### DiagnosticStore Separation Design

Diagnostic data (LLM transport errors, guard hints, session runtime summaries) is persisted in the `session_diagnostics` table via `DiagnosticStore`. It is separate from the `messages` table. Regarding the partial completion model for persistence, refer to [agent_03 Partial-Completion Model](agent_03_03_turn-processing-flow-workflow-engine.md).

**Current Implementation Behavior:** `DiagnosticStore` writes only to the `session_diagnostics` table, which is the sole persistence for diagnostic data.

### Session Title Generation Fallback Logic

In the first counted user turn, a title is generated only for a session without one: `NULL`, empty, or the program's `(New Session)` placeholder. A stored or user-entered title is never replaced, including one set while generation is in flight, because the automatic write is a single conditional update. If the stored title cannot be read, generation is skipped with a WARNING.

If generation fails, the following fallbacks apply:

| Failure case | Fallback title | Log |
|---|---|---|
| LLM request error, or empty/invalid response | `first_input`, truncated with `"..."` when over the title length limit | WARNING |
| `first_input` is empty | `"(New Session)"` | WARNING |
| Fallback title DB write failure | Title is not persisted | ERROR |

All failure cases are non-blocking, and the session continues normally. When the fallback title was persisted, an audit record is appended: a `privileged_action` event with `error_code` `provider_error`, the `generation`, and the `session_id`. The exception class appears only in the log line. Neither the audit record nor the logs carry the title text or the raw failure reason, and the fallback title is written only while the session and generation that started the task are still current and the session still has no title. Title pending for that session is reset in a `finally` block regardless of the result. The prompt input sent to the title LLM is capped by a fixed bound owned by the session title service; the cap limits only what the model sees, not the stored or displayed title.

## Responsibility Boundary

### Session Persistence

`AgentSession` owns the `sessions` and `messages` tables (see Design Intent). Schema details: [agent_09_01_data-layer-session-db.md](agent_09_01_data-layer-session-db.md).

### Load-Time Orphan Repair

A turn that was interrupted between the assistant tool-call row and its tool results (a killed process, or a cancel that landed before the tool round started) leaves an assistant row carrying `tool_calls` with no matching `role="tool"` rows in `messages`. `/session load` repairs such an interrupted round in memory before the restored history is installed, so a resumed session never starts with dangling tool calls.

```text
messages (session.sqlite)
        v
assistant row with tool_calls, no matching tool rows?
        v  yes
synthesize the missing tool rows (interrupted-marker content, message whitelist conformant)
        v
replace_history(paired)   # memory-only; DB row count unchanged
```

- **Paired after load.** An assistant row whose `tool_calls` ids are unanswered by the following tool-row run is repaired at load; the restored history ends with that assistant row followed by synthesized tool rows whose `tool_call_id` values match.
- **Synthesis.** Missing tool rows are synthesized in `tool_calls` order, carrying the original `tool_call_id` and an identifiable interrupted-marker content that conforms to the message whitelist. A WARNING names the repaired session. Canonical implementation: `scripts/agent/services/session_restore.py`.
- **Memory-only and idempotent.** No row is written to `messages` at load, so the row count is unchanged and a second load reproduces identical history. Synthesized rows never reach the database.
- **Unreadable calls.** A stored `tool_calls` value that is not a list of objects with an `id` and a function name is treated like broken JSON: the assistant row is restored without its calls, and a WARNING names the message.
- **Unpaired tool rows.** A tool row that the preceding assistant call does not declare is left out of the restored history before the repair above. `/session load` reports the number left out; the stored rows are unchanged. Rows left out inside the prefix that a saved summary covers are counted as hidden instead of covered, so no other row is duplicated or dropped.
- **Health warnings.** `/session health` and `/session recover` report the number of invalid `tool_calls` values and unpaired tool rows as warnings. These counts do not change the consistency verdict that recovery verification uses.

Load-time repair is a distinct, failure-triggered path; it does not change the semantics of the save rules above.

A turn that ends with `context_budget_exceeded` is rolled back, including its user message, so that the refused
content is not re-sent by later turns. A turn that ran a side-effecting tool is kept, because its rows are the
record of that effect (`Orchestrator._execute_turn()`).

### Restored Rows on Load

`/session load` rebuilds `ctx.conv.history` from stored messages as
[current system prompt, ...non-system rows], and the reduction state is rebuilt from the stored rows:

- **Current system prompt.** The live prompt replaces any persisted prompt row.
- **Reduction state.** The latest summary row and the latest state row become the session's reduction state, not
  history entries, so context assembly applies the same reduction as before the load
  ([agent_04_02](agent_04_02_state-and-persistence-history-compression.md)).
- **Memory position rows.** The stored extraction position is bookkeeping: it is excluded from the loaded conversation and from turn compensation.
- **Non-system rows.** Every user, assistant, and tool row is restored.
- **Other persisted system rows are dropped.** Only the owner-assigned current
  prompt is trusted; any other persisted system row cannot become an instruction
  (untrusted restore). This is the behavior the Plan preserves.

Ephemeral system rows (`_ephemeral` / `_memory_injected`) are not persisted, so they
are never restored; see [agent_04_02](agent_04_02_state-and-persistence-history-compression.md).

### Relationship Between Conversation History and Database

```text
ctx.conv.history (in-memory list)
    ↕ synchronized per turn
AgentSession (session.sqlite: sessions + messages)
```

- During a session, `history` is the source of truth.
- The database is a persistent backup.
- `session load <id>` subcommand reconstructs `ctx.conv.history` from the database.
- `sessions.undo_floor_message_id` is retained in the schema and no code reads or writes it.

### Session and Memory Responsibility Boundary

A session is responsible for restoring a conversation. Long-term memory is
responsible for reusing knowledge across sessions.

- `sessions` and `messages` preserve conversation history for `/session load`.
- The Episodic Memory events and relations in `session.sqlite`, with their derived
  FTS and Vector indexes, preserve reusable knowledge extracted from conversations
  (see [agent_09_01](agent_09_01_data-layer-session-db.md)).
- Deleting or purging a session deletes its conversation history but does not
  delete memories extracted from that session.
- The provenance `session_id` of an Episodic event is metadata, not an ownership
  relationship. It may refer to a session that has already been deleted and has no
  foreign-key constraint to `sessions`.
- Context reduction, `/session load`, `/session delete`, and
  `/session purge` do not modify Episodic Memory.
- Episodic Memory is generated and managed internally; no command gives users add, edit, or prune operations. The operator can list and delete events with `/session memory-list` and `/session memory-delete` (ADR-008).
- `/session export` exports conversation history only. Episodic Memory is backed up and
  recovered only with the Session DB (see agent_09_01), and Repository Context is reloaded
  from the configured files.

Lifetimes differ: `ctx.conv.history` is session-scoped and is restored from `messages`. The memory injection message is a temporary system context for one turn; it is never persisted to `messages`, is not restored by `/session load`, and is removed when the turn ends. Deduplication between restored history and injected memory belongs to memory injection, which requests the exclusion of memories whose provenance `session_id` equals the current session, and the retriever applies it in SQL before the result limit; the session side has no deduplication duty.

## Key Constraints

### Separation of State Scopes

Session scope and turn scope are clearly separated. Turn scope values are reset at the end of each turn, while session scope values are maintained throughout the REPL lifetime. Session-lifecycle state operations (counter reset, correlation refresh) live in the state layer (`agent.session_lifecycle`) and are called by services; the command layer only formats. The per-session counter set is declared once by `RuntimeStats.reset_session()` in `scripts/agent/context.py`: a new per-session counter field must be reset there.

### Verified History Changes

All history changes must go through verified methods. Raw list operations are prohibited.

### Single Boundary for RepositoryGateway

All write operations must go through `RepositoryGateway`. Direct calls that bypass this assumption do not undergo authorization checks.

## Operational Notes

- `replace_history()` is used as defense-in-depth during session restoration: rows that carry reserved ephemeral keys (corrupted or tampered DB rows) are sanitized or discarded.
- The authorization prompt for `RepositoryGateway` relies on the batch-level gate enforcement.

## Known Limitations

- Rare corrupted or tampered DB rows can introduce reserved ephemeral keys during session restoration; `replace_history()` sanitizes or discards them (see Operational Notes).

## Keywords

- AgentContext state model
- ConversationState
- TurnState
- WorkflowState
- RuntimeStats
- session persistence
