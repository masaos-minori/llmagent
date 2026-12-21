## Goal
- Bound the memory finalization at session stop: walk the scoped event store once per finalization batch instead of once per extracted event, and stop remaining events when the shutdown deadline is spent.

## Priority
Medium

## Scope
- **In-Scope**: A batch-scoped exact-hash index built by one `iter_events` walk per `on_session_stop` call and updated as events are saved; a per-event deadline guard that `session_persister` supplies as a callable; a completion result so a partial finalization is reported and is not recorded as finalized; tests and the one doc paragraph that states the persistence behavior.
- **Out-of-Scope**: The dedup key semantics (sibling issue memrev002, whose type-aware key this Plan indexes); timestamp population (sibling issue memrev001); the shutdown deadline design; moving ingestion to a worker thread; a hash-only store accessor; interrupting a single event once it started.
- **Dependencies**: Keeps the full-scope candidate window of the landed `memc002` Plan. The open issue sessrev004 depends on the cost bound this Plan provides. The Plan for memrev002 changes the same comparison and applies first.
  - **Depends on**: plans/20261221-094011_memrev002_dedup-ignores-event-type.md | phase 1 | it changes `_find_exact_hash_duplicate` to compare `event_type`; this Plan indexes that key.

## Background
`MemoryIngestionService.on_session_stop` in `scripts/agent/memory/ingestion.py` calls `_persist_event_with_dedup` for every extracted event, up to `MEMORY_MAX_EVENTS_PER_SESSION` (20). Each call runs `_find_exact_hash_duplicate`, which iterates `MemoryStore.iter_events(repository, branch)` (batches of 200, one `SQLiteHelper` connection per batch) and hashes every candidate. `SessionPersister.persist_session_memories` in `scripts/agent/session_persister.py` checks `_deadline_spent` once before `await services.memory.on_session_stop(...)`; nothing bounds the call afterwards, and `record_memory_finalized` runs after it returns.

## Problem
- Finalization cost grows with stored rows times extracted events (the Issue measured 246 ms per scan at 5000 rows, 4.9 s for 20 events); the issue's measurement was not re-run in this cycle.
- A deadline that expires after the call starts has no effect.

## Reason for Change
The per-event repeated scan is an implementation cost the full-scope decision never bounded, and finalization is the one shutdown step that ignores a deadline once started.

## Implementation Intent
Build one index of the scope's exact-hash keys per batch and look each event up in it, adding each saved event so intra-batch duplicates still match. Pass the persister's deadline convention into ingestion as a callable (the persister owns `_deadline_spent`; `agent.memory` imports no persister code), check it before each event, and return whether the batch completed.

## Requirements
- `REQ-001`: One `on_session_stop` call walks `iter_events` at most once for the scope, whatever the number of extracted events (zero walks when no event is extracted).
- `REQ-002`: Dedup results are unchanged: the first candidate in `iter_events` order whose key matches wins, an event never matches itself, and an event saved earlier in the same batch is a candidate for later events of the batch.
- `REQ-003`: `on_session_stop` accepts an optional `deadline_spent` callable, checks it before each event, stops the remaining events when it returns true, logs the stop with the processed and total counts, and returns `False`; it returns `True` when every event was processed.
- `REQ-004`: `persist_session_memories` passes the callable built from its `deadline`, records the finalized mark only when the call returned completion, and reports a partial finalization with the same warning posture as the existing deadline skip.
- `REQ-005`: The facade `MemoryServices.on_session_stop` forwards the callable and returns the completion result.
- `REQ-006`: The docs state the single scan and the deadline-bounded finalization.
- `REQ-007`: The candidate window stays the whole repository and branch scope, and the dedup key semantics, the near-duplicate path, and the embedding step are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/ingestion.py` | Modify `on_session_stop`, `_persist_event_with_dedup`, and `_find_exact_hash_duplicate` to use a batch index, add saved events to it, check the deadline callable per event, and return completion. | `_find_exact_hash_duplicate` walks `iter_events` for every event and `on_session_stop` has no deadline. | REQ-001, REQ-002, REQ-003, REQ-007; AC-1, AC-2, AC-3 | `scripts/agent/memory/ingestion.py` `on_session_stop` line 89, the per-event loop at lines 108-109, `_find_exact_hash_duplicate` lines 162-176 (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/services.py` | Modify the `MemoryServices.on_session_stop` facade to forward the callable and return the result. | The facade drops any extra argument and returns `None`. | REQ-005; AC-5 | `scripts/agent/memory/services.py` `on_session_stop` lines 93-100 (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/session_persister.py` | Modify `persist_session_memories` to pass `lambda: _deadline_spent(deadline)`, record the finalized mark only on completion, and warn on a partial run. | The deadline is checked only before the call and the finalized mark is recorded unconditionally after it. | REQ-004; AC-4 | `scripts/agent/session_persister.py` `persist_session_memories` lines 295-347 and `_deadline_spent` line 118 (checked in Step 2) | `tests/agent/test_session_persister.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify to add the scan-count, intra-batch, first-match, and deadline cases and the facade forwarding case. | Existing dedup tests call `_persist_event_with_dedup` per event and assert one `iter_events` call each; none covers a multi-event batch. | REQ-001, REQ-002, REQ-003, REQ-005; AC-1, AC-2, AC-3, AC-5 | `tests/agent/memory/test_memory_layer.py` `TestOnSessionStop` line 196, `TestCanonicalPipeline` line 513 (`iter_events.assert_called_once_with("repo", "main")`), `TestMemoryServicesFacade` line 769 (checked in Step 2) | itself | Verified |
| `tests/agent/test_session_persister.py` | Modify to add the partial-completion case and the callable-forwarding case. | The memories tests only mock `on_session_stop` with a bare `AsyncMock` and never a partial result. | REQ-004; AC-4 | `tests/agent/test_session_persister.py` memories tests from line 610 (`ctx.services.memory.on_session_stop = AsyncMock()` at line 12 of that block) (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the "Implementation Note: Persistence for `on_session_stop`" section to state the single scan and the deadline stop. | The section describes per-event persistence and dedup but no scan or deadline behavior. | REQ-006; AC-6 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` lines 111-119 (checked in Step 2) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/store.py` | `iter_events` is the one walk; it stays unchanged. | REQ-001, REQ-007 |
| `scripts/agent/memory/write_ops.py` | `save_event` and `increment_recurrence` are the two outcomes of the lookup. | REQ-002 |
| `scripts/agent/session.py` | `record_memory_finalized` is the mark recorded only on completion. | REQ-004 |
| `scripts/shared/memory_defaults.py` | `MEMORY_MAX_EVENTS_PER_SESSION` is 20, the per-batch bound. | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): For a batch of 20 extracted events, `iter_events` is called once; for no events, zero times.
- AC-2 (REQ-002, REQ-007): The first matching candidate wins, the event itself is skipped, and a later event of the batch whose key equals an earlier saved event increments that event's recurrence instead of being saved.
- AC-3 (REQ-003): With a callable that turns true after k events, exactly k events are processed, the stop is logged with the counts, and the call returns `False`; with no callable it returns `True`.
- AC-4 (REQ-004): A `False` result leaves `record_memory_finalized` uncalled and writes the warning; a `True` result records it; the callable reflects the `deadline` argument.
- AC-5 (REQ-005): The facade forwards the callable and returns the ingestion result.
- AC-6 (REQ-006): The persistence note states one walk per finalization and the deadline stop.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`: in `tests/agent/memory/test_memory_layer.py`, with the `iter_events` double, run `on_session_stop` for several extracted events and assert the call count, the intra-batch match, the first-match order, and the deadline stop and return values; keep the existing single-event tests green.
- `REQ-004`: in `tests/agent/test_session_persister.py`, make the `on_session_stop` double return `False` and `True` and assert the finalized mark and the warning.
- Targeted pytest on the two modules; no full-suite run.

## Documentation Impact
Update `docs/23_agent/agent_11_01_memory-overview-and-modes.md` (the persistence note, lines 111-119) for REQ-006; it is reached through the memory rows of `docs/00_index.md`. `docs/23_agent/agent_12_reference-api.md` line 212 lists `on_session_stop(session_id, history)` at summary level and already omits `turn_id`, so it stays unchanged (checked in Step 2).

## Assumptions
- A partial finalization is not recorded as finalized, because `persist_session_memories` documents that "the finalized record is written only after success" and `_already_finalized` skips a finalized history; a later stop can then complete it.
- The deadline guard is checked per event (the finest granularity that needs no new thread), which also covers a coarser per-batch need; one event already started is not interrupted.
- The index is keyed by the memrev002 key `(event_type, normalized hash)`; a Plan implemented before memrev002 would key by the hash alone, which is why the Depends-on bullet orders them.
- Compatible overlap (Step 8b): other Frozen Plans touching `ingestion.py`, its tests, and the persistence-note doc are the memrev002 Plan, ordered by the Depends-on bullet.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The production `episodic_events` row count; it decides whether the one remaining walk is itself too slow for a shutdown budget. | Only a synthetic 5000-row measurement exists. | Operator query on the production session database after implementation; if the single walk is too slow, a follow-up issue adds a deadline check between walk batches. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/ingestion.py` | Modify | Medium: dedup path of every extracted event | 8 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/services.py` | Modify | Low: facade pass-through | 5 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Medium: shutdown path and finalized mark | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_persister.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (6 rows). `lint-imports` shows 10 contracts kept. `agent.memory.ingestion` receives the deadline as a `Callable[[], bool]`, so it does not import `agent.session_persister`; two copies of `_deadline_spent` already exist (`scripts/agent/session_persister.py` line 118, `scripts/agent/wal_checkpoint_manager.py` line 73) and this Plan adds no third.
- Dependency graph: `on_session_stop` has one production caller (`persist_session_memories`) through the `MemoryServices` facade; tests also call `services.memory.on_session_stop` with doubles (`tests/agent/test_session_persister.py`, `tests/agent/test_repl.py`, `tests/agent/test_repl_error_handling.py`, `tests/agent/test_capacity_monitor.py`, `tests/integration/test_capacity_policy_invariant.py`). The new keyword is optional and the return value is new, so a double that returns a bare mock keeps a truthy result and the finalized mark is still recorded; a test that asserts the mark with a falsy double does not exist in the files inspected (checked in Step 3). The consumer scan is not required: no persisted schema, shared constant, or removed symbol is involved.
- Index shape: a dict from `(event_type, normalized hash)` to the first matching `EpisodicEvent` in `iter_events` order, built with `setdefault`, which preserves the current first-match result; a saved event is added with `setdefault` so an older candidate keeps precedence. `_find_exact_hash_duplicate(event)` keeps its one-argument form and builds a single-use index when none is passed, so the existing tests that call it directly stay valid.
- Alternative rejected: a hash-only store accessor; the index needs the event id and type, and the walk is already one pass.
- Alternative rejected: a worker thread; the Issue's Constraints exclude it.
- Predictable fallout: `ingestion.py` is far below the 32768 B gate (`session_persister.py` is not near it); no covered instruction file, pinned count, tool inventory, or generated block changes.
- Historical churn (30 days): `session_persister.py` 14, `test_memory_layer.py` 11, `test_session_persister.py` 11, `ingestion.py` 8, `services.py` 5.
- diff-cover baseline: not run; the tree is clean against `master`, so there are no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Add the batch index, the per-event deadline check, the saved-event update, and the completion result (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-007`; `scripts/agent/memory/ingestion.py`).
   - [ ] Forward the callable and return the result in the facade (`REQ-005`; `scripts/agent/memory/services.py`).
   - [ ] Pass the callable, gate the finalized mark on completion, and warn on a partial run (`REQ-004`; `scripts/agent/session_persister.py`).
2. **Phase 2: Tests**
   - [ ] Add the scan-count, intra-batch, first-match, deadline, and facade cases (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; `tests/agent/memory/test_memory_layer.py`).
   - [ ] Add the partial-completion and callable cases (`REQ-004`; `tests/agent/test_session_persister.py`).
3. **Phase 3: Documentation, deployment, and verification**
   - [ ] State the single scan and the deadline stop in the persistence note (`REQ-006`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`).
   - [ ] Run the two test modules and `uv run python tools/run_validation_gates.py` (`REQ-007`; `scripts/agent/memory/ingestion.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-004`; `scripts/agent/session_persister.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/ingestion.py` and `services.py` | Unit | `uv run pytest tests/agent/memory/test_memory_layer.py` | Scan-count and deadline cases pass; existing cases pass. |
| `scripts/agent/session_persister.py` | Unit | `uv run pytest tests/agent/test_session_persister.py` | Partial and complete cases pass; existing cases pass. |
| The persistence note | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs checkers pass. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: A snapshot index misses a row another writer inserts during the batch. → **Mitigation**: The agent writes one session's finalization at a time through this path, the previous per-event walk had the same race window per event, and a missed duplicate costs one extra row, as it did before.
- **Risk**: A partial run that is not recorded as finalized is re-run at the next stop, and the already saved events then match by hash and gain one recurrence each. → **Mitigation**: Accepted: the alternative loses the unprocessed events; the re-finalization cost direction is the scope of the open sessrev004 issue.
- **Risk**: The single remaining walk is not interruptible. → **Mitigation**: It is one pass instead of up to 20; UNK-01 records the follow-up if production size makes it too slow.
- **Risk**: Test doubles that return a falsy value for `on_session_stop` would now skip the finalized mark. → **Mitigation**: Step 3 found only `AsyncMock()` doubles (truthy results); the targeted pytest run would show any other.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: batch index, deadline guard, completion result, facade, persister | Completed | — | 20261221-155349 |  |
| 2 | Tests: ingestion and persister cases | Completed | — | 20261221-155349 |  |
| 3 | Documentation, deployment, and verification | Completed | — | 20261221-155349 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-101805_01_scripts_agent_memory_ingestion.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-101805_02_scripts_agent_memory_services.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-101805_03_scripts_agent_session_persister.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-101805_04_tests_agent_memory_test_memory_layer.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-101805_06_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-094458
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/services.py`, `scripts/agent/session_persister.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/test_session_persister.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (exact-hash semantics unchanged); Implementation Intent | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes 2; Acceptance Criteria 2 | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-007 | Constraints; Out of Scope | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-2, AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-005 | Required Changes 2 (call path through the facade) | `scripts/agent/memory/services.py` | 1 | AC-5 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes 2 (partial-summary posture); persister docstring | `scripts/agent/session_persister.py` | 1, 3 | AC-4 | `tests/agent/test_session_persister.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes 1; Acceptance Criteria 1 | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2, AC-3, AC-5 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (exact-hash semantics unchanged); Implementation Intent | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2, AC-3, AC-5 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes 2; Acceptance Criteria 2 | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2, AC-3, AC-5 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes 2 (call path through the facade) | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2, AC-3, AC-5 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes 2 (partial-summary posture); persister docstring | `tests/agent/test_session_persister.py` | 2 | AC-4 | `tests/agent/test_session_persister.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-6 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-101805 -->
