---
title: "Agent State and Persistence - History Compression"
area: agent
tags:
  - agent
  - state-persistence
  - history-compression
related:
  - agent_00_document-guide.md
  - agent_04_01_state-and-persistence-state-model.md
  - agent_04_03_state-and-persistence-platform-databases.md
  - agent_02_runtime-architecture.md
  - agent_03_01_turn-processing-flow-overview.md
  - agent_09_01_data-layer-session-db.md
---
# Agent State and Persistence - History Compression

Turn flow → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)
Turn flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)
Data layer (schema) → [agent_09_01_data-layer-session-db.md](agent_09_01_data-layer-session-db.md)

## Purpose

Document how the conversation is reduced to fit the LLM input budget while the stored record stays complete
([ADR-021](../10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md)).

## Design Intent

### One Assembly Function

`assemble_context()` (`scripts/agent/context_assembly.py`) builds the messages for every LLM call from the
conversation record, the reduction state and the turn's inputs. Apart from calling the tokenizer it has no side
effect: the record is never edited, and the new reduction state is returned to the caller
(`scripts/agent/context_payload.py`), which stores it.

Payload order:

1. tool definitions (sent beside the messages)
2. system messages
3. the conversation summary
4. earlier turns
5. reference material: memory entries, repository context sections, turn hints
6. the current user input
7. tool rounds of the current turn
8. control entries

### Trigger and Target

The variable budget is the input limit minus the protected content. Reduction starts when the variable content
exceeds `context_high_watermark` of that budget and stops when it is at or below `context_low_watermark` (values:
`config/agent.toml`). The input limit is the context window minus the response reserve and the safety margin. All
counts come from the `/tokenize` endpoint.

### Reduction Stages

Each stage runs only while the payload is still above the low watermark:

1. Replace tool results of earlier turns with a one-line placeholder naming the tool, its arguments and the size.
2. Drop memory entries, lowest ranked first.
3. Drop repository context sections, lowest ranked first.
4. Summarize the oldest turns.
5. Drop the oldest turns without a summary. This happens only when no summary can be produced, or when the payload
   would otherwise exceed the input limit.
6. Replace older tool results of the current turn with placeholders.

A payload that is still over the input limit is refused by the context budget check.

### Protected Content

No stage changes the system messages, the current user input, the latest tool round, or control entries. The newest
turn units that fit within `context_protected_tokens` are not summarized, replaced or dropped; a single turn larger
than that value is not protected. A turn unit starts at a `user` message and holds every `assistant` and `tool`
message until the next one, so a tool call and its result stay together. Selection stops at a unit holding a
`pinned` message. No production path sets `pinned`.

### Reduction State and Persistence

A reduction is monotonic within a session. The state (`scripts/agent/reduction_state.py`) holds the number of rows
the summary covers, the summary, and the ids of the replaced tool results. It is stored by appending `system` rows
through the turn's persistence boundary: the summary row (`[Conversation summary]`) and a state row
(`[Reduction state]`). The latest row of each kind wins. No stored message is deleted or rewritten, so `/session load`
rebuilds the same payload, and a failed turn's compensation removes the rows it appended. `/session list` does not
count `system` rows. A state row that cannot be read is ignored with a warning.

`/clear` empties the in-memory history and records how many stored rows it hid, so a later load applies the covered
count correctly.

### Summary

There is one summary. A new one is produced from the previous summary and the rows leaving the payload, with the
headings: goal, decisions, constraints, changed files, open items, failures. The transcript given to the summarizer
keeps tool names and arguments and truncates each message. Before rows are covered, Episodic Memory is extracted
from them (`SessionPersister.persist_rows_before_coverage`); a failed extraction is logged and does not stop the
reduction.

When the summary call fails, the state keeps its previous summary and stage 5 drops turns.

## Responsibility Boundary

### Memory Boundary

Reduction changes what is sent to the LLM only. It does not modify or delete Episodic Memory or stored messages.

### Token Counting

Reduction decisions use exact `/tokenize` counts. When the tokenizer cannot be reached, the payload is built
without further reduction and the context budget check, which needs the same tokenizer, refuses the call. The
`/context` view shows the last assembly's token count per section and the items removed per stage; neither holds
message content. A warning is logged when the server's reported prompt token count differs from the assembled count
by more than the safety margin.

### Data Classification

| Data type | Scope | Storage | When persisted | Cleared by |
|---|---|---|---|---|
| `ctx.conv.history` | Session | In-memory | Per message (asynchronously, before LLM call); a `/session load` or `/clear new` transition finalizes the previous session first, then replaces the history (from the saved rows for a load) | `/clear` (in-memory conversation history only; the saved `messages` rows remain and return on `/session load`) or end of session |
| `ctx.conv.reduction` | Session | In-memory, stored as `system` rows | When a reduction changes it | `/clear` or a session transition (rebuilt from the stored rows on load) |
| `ctx.conv.*` flags | Session | In-memory | — (not persisted) | Session restart |
| `ctx.turn.current_turn_id` | Turn | In-memory | — (not persisted) | End of each turn |
| `ctx.stats.*` | Session | In-memory | — (reported via `/stats`) | `/clear` or a session transition (`/session load`, `/clear new`) |
| `sessions` table | Persistent | SQLite | Upon session creation; title generated asynchronously during the first turn | `/session delete` |
| `messages` table | Persistent | SQLite | Every call to `AgentSession.save()` | `/session delete`; never by `/clear` |
| Episodic Memory (`session.sqlite`) | Persistent | SQLite only | During Episodic Memory generation (asynchronously) | Internal retention only (not cleared by `/session delete`; state-aware, per event type, period values undecided, SHARED-005) |

## Operational Notes

- `/compact` summarizes every earlier turn older than the protected tail now. It refuses a degraded session, reports
  `Compression failed` when no summary can be produced or the write fails (the state and the stored rows are left as
  they were), and reports that there is nothing to compact when no turn qualifies.
- `stat_compress_count` (summaries produced) and `stat_fallback_truncate_count` (assemblies that dropped turns) are
  counters of the `HistoryManager` instance, accessed through `ctx.services.hist_mgr`.
- `/session export` operates against `ctx.conv.history`, which keeps every message.

## Known Limitations

- Content that `/clear` hid before any summary covered it is not included in a later summary.
- Whether the deployed LLM server reports prompt token usage for streamed responses has not been verified against a
  live server, so the difference warning may never fire there.

## Keywords

- context assembly
- reduction stages
- conversation summary
- data classification
