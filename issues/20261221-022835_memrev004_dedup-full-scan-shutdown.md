# Bound or batch exact-hash dedup in the shutdown finalization path

## Priority
Medium

## Summary
Exact-hash dedup walks the entire repository/branch event scope once per extracted event, synchronously, inside the awaited shutdown finalization path; the persist deadline is checked only before the call. Measured at 5000 stored rows: 246 ms per scan, 4.9 s for the 20-event per-session maximum, unbounded once started.

## Background
`scripts/agent/memory/ingestion.py` `_persist_event_with_dedup` calls `_find_exact_hash_duplicate`, which iterates `MemoryStore.iter_events(repository, branch)` — a batched full-scope walk (batch 200, one `SQLiteHelper` connection opened per batch) plus one sha256 per candidate row — once per extracted event, up to `MEMORY_MAX_EVENTS_PER_SESSION` (20). `scripts/agent/session_persister.py` `persist_session_memories` checks `_deadline_spent` before `await services.memory.on_session_stop(...)` and nothing bounds the call afterward. The walk cost scales with stored rows that retention can never reclaim while the empty-timestamp defect stands (issues/20261221-022832_memrev001_episodic-timestamps-empty.md) — the row count the walk pays for is the count the age rule cannot prune. Verified by reproduction at a synthetic 5000-row store during the review pass (production row count is open — see Unresolved Questions).

## Problem
Shutdown finalization time grows linearly with store size times per-session event cap, on the event loop's awaited shutdown path. With a large episodic store this delays shutdown and, together with the unbounded post-deadline execution, can overrun the persist deadline entirely.

## Reason for Change
The full-scope dedup window was a deliberate memc002 correctness decision, but the per-event repeated scan is an implementation cost that path never bounded; the repository already bounds other shutdown work by deadline, and this is the one finalization step that ignores it once started.

## Implementation Intent
Make one walk serve the batch: collect the scoped event hashes once per `on_session_stop` call and test each extracted event against that set, instead of a fresh full walk per event. Additionally bound the whole finalization with the existing deadline convention (check between events, or run the dedup phase with a remaining-budget guard), so a spent deadline stops further scans rather than only skipping the start.

## Target Files or Areas
- `scripts/agent/memory/ingestion.py` (`_persist_event_with_dedup`, `_find_exact_hash_duplicate`)
- `scripts/agent/memory/store.py` (`iter_events`, possibly a hash-only accessor)
- `scripts/agent/session_persister.py` (`persist_session_memories`, deadline call site)
- `tests/agent/memory/` ingestion tests

## Required Changes
- One scoped candidate scan per finalization batch (or per bounded segment) instead of one per event.
- Deadline-aware execution: spent deadline stops remaining extraction/dedup work with a logged, partial-completion summary consistent with the persister's existing partial-summary posture.
- A test asserting the candidate scan count for a multi-event batch is independent of the event count.

## Constraints
- Exact-hash semantics unchanged (the candidate window stays the full repository/branch scope, memc002).
- Memory ingestion is not moved to a worker thread by this issue; deadline bounding is the required mechanism (threading for this path would re-open the db_04 connection-per-call posture).
- Production row count is unknown (see Unresolved Questions); the fix must help at both small and large scale.

## Acceptance Criteria
- For a 20-event batch, the store is walked once (or a documented constant number of times), not 20.
- With a deadline spent mid-finalization, the remaining events are skipped with the existing partial-summary log posture.

## Testing Expectations
Targeted pytest on the ingestion tests (scan-count assertion) plus the persister deadline tests. No full-suite run.

## Documentation Impact
If shutdown/persistence documentation describes the memory finalization budget posture, align it with the bounded behavior. No new page.

## Out of Scope
The dedup key semantics (issues/20261221-022833_memrev002_dedup-ignores-event-type.md); timestamp population (issues/20261221-022832_memrev001_episodic-timestamps-empty.md); the shutdown deadline design itself (owned by the session persist path).

## Dependencies
- `plans/done/20261208-105902_memc002_memory-contract-embedding-dedup.md` (landed) — the full-scope window this issue keeps while batching its cost.
- `issues/20261221-012934_sessrev004_memory-finalized-length-heuristic.md` (open) — its re-finalization cost direction is verified cost-only and this issue bounds that cost.

## Unresolved Questions
- Production `episodic_events` row count (measurement used a synthetic 5000-row store); needed to decide whether deadline-guard granularity per-event or per-batch suffices (`Needs confirmation`, operator query).

## AI Implementation Instruction
Batch the candidate scan first (single walk, set-based comparison); add the deadline guard second. Keep memc002's scope semantics and the persister's existing summary/log posture intact.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-022835
- **Related target files**: `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/store.py`, `scripts/agent/session_persister.py`
