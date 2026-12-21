# Record the memory-finalization boundary per session generation instead of history length

## Priority
Low

## Summary
`AgentSession._memory_finalized` maps a session id to a message count for the process lifetime, and `SessionPersister._already_finalized` skips finalization whenever the current history is not longer than that count. Re-entering a finalized session id (which `switch_session` explicitly permits) re-finalizes the already-finalized prefix, and a shorter compressed history can skip finalization of genuinely new turns.

## Background
`scripts/agent/session.py` stores `self._memory_finalized: dict[int, int]` (`session_id -> n_messages`) with `record_memory_finalized`/`memory_finalized_count`; `switch_session` documents that "the same session id" can be loaded again and advances a separate task-generation counter that does not cover this map. `scripts/agent/session_persister.py` `_already_finalized` returns True when `len(snap.history) <= finalized`, and `SessionTransitionService` finalizes old sessions on load/clear without any generation-keyed finalization record. `tests/agent/test_session_persister.py` locks the "grown history is finalized again" case but not the re-entry or compressed-shorter cases.

## Problem
Two failure directions: (a) reloading a finalized session and adding turns re-runs LLM memory extraction over the whole history, duplicating work on the already-finalized prefix (and near-duplicate memory entries if re-extraction output is not hash-identical); (b) if the reloaded history was later compressed to at or below the recorded count, a later finalize can be skipped entirely, silently losing memory extraction for the new turns.

## Reason for Change
Session load/switch is a normal operation, the guard is the documented duplicate-entry protection for memory finalization, and its current key (length) is not a safe proxy for "these turns are already finalized". The severity is contained only by the memory layer's own hash dedup, which this pass could not verify end-to-end.

## Implementation Intent
Replace the length value with a finalization boundary that survives compression and growth: record the finalized high-water mark as a `message_id` (or content-stable marker) per (session id, generation), and gate finalization on "turns beyond the recorded boundary exist" rather than on raw length. Record the generation semantics next to `switch_session`'s existing generation counter so both use one concept.

## Target Files or Areas
- `scripts/agent/session.py` (`_memory_finalized`, `record_memory_finalized`, `switch_session`)
- `scripts/agent/session_persister.py` (`_already_finalized`, finalization call path)
- `scripts/agent/services/session_transition.py` (finalize-old-session path)
- `tests/agent/test_session_persister.py`

## Required Changes
- Finalization record keyed to survive compression and re-entry (boundary marker, not length).
- Tests for both directions: re-entry after load finalizes only the new suffix; compressed-shorter history does not skip new-turn finalization.

## Constraints
- Do not change the memory ingestion dedup pipeline itself (`scripts/agent/memory/`) — this issue only decides what "already finalized" means at the session boundary.
- Snapshot capture (`capture_snapshot`) continues to carry whatever the new record reads; no per-snapshot state.
- Process-lifetime scope of the map (cleared on process exit) unchanged.

## Acceptance Criteria
- A test re-enters a finalized session id, adds a turn, and asserts finalization processes only the new suffix.
- A test compresses below the old length and asserts the new turns are still finalized at session stop.
- Existing persister tests stay green.

## Testing Expectations
Targeted pytest on `tests/agent/test_session_persister.py` and the session-transition service tests. No full-suite run.

## Documentation Impact
If the state-model or memory documentation describes the "already finalized" guard, align its wording with the boundary-marker semantics. No new documentation page.

## Out of Scope
Memory extraction/dedup internals; cross-process finalization state (the map stays in-process); UNK-02's warn-only finalization failure decision in `session_transition.py`.

## Dependencies
- `scripts/agent/services/session_transition.py` UNK-03 note (retired persist step) — context for why the duplicate guard lives here now.

## Unresolved Questions
- Resolved by the memory pass (2026-12-21): re-running `MemoryIngestionService.on_session_stop` over the same history created no new rows and only incremented `recurrence` (verified at HEAD), so direction (a) reduces to cost-only. The cost is bounded by `issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md`; direction (b) (compressed-shorter skip) stands unfixed by dedup.
- Whether the finalization boundary should persist to the DB so a process restart also benefits (`Needs confirmation`, owner decision; the issue assumes process-lifetime scope).

## AI Implementation Instruction
Design the boundary marker first (message_id high-water mark is the leading option) and confirm `fetch_messages`/undo-floor infrastructure can express it before editing. Keep the marker update atomic with successful finalization.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-012934
- **Related target files**: `scripts/agent/session.py`, `scripts/agent/session_persister.py`, `scripts/agent/services/session_transition.py`, `tests/agent/test_session_persister.py`
