## Goal
- Make exact-hash dedup type-aware, so a multi-evidence message persists one row per classified `event_type`, and make an extracted `resolution`-typed event store `resolution_state = resolved`.

## Priority
Medium

## Scope
- **In-Scope**: Route A of the Issue: `_find_exact_hash_duplicate` also requires an equal `event_type`; the decision and the `recurrence` semantics are recorded in the ingestion docstrings; `_make_event` sets `resolution_state` from the event type; tests for both; the dedup wording in the three memory docs that state the condition.
- **Out-of-Scope**: Route B (merging evidence groups in `extract.py`); the dedup scan cost (sibling issue memrev004); near-duplicate and similarity relations beyond exact hash; migration of existing rows; the full-scope candidate window through `iter_events`; `_normalized_hash`; thresholds and scoring weights; event timestamps (sibling issue memrev001).
- **Dependencies**: Owner decisions recorded for this Plan: route A, and only the `resolution` type is stored `resolved`. The Plan for memrev001 changes the same `EpisodicEvent(...)` call in `_make_event` and applies first. The open issue sessrev004 assumes the dedup key this Plan records.
  - **Depends on**: plans/20261221-093719_memrev001_episodic-timestamps-empty.md | phase 1 | both Plans change the `EpisodicEvent(...)` call in `_make_event`; the timestamp change lands first.

## Background
`MemoryIngestionService._find_exact_hash_duplicate` in `scripts/agent/memory/ingestion.py` compares only `_normalized_hash(candidate.content) == key`. `extract.py` emits one event per matching evidence group, and every group of one message carries the same content, so the events of one message share one hash. The first event of the message is saved and each later one increments the first row's `recurrence` and is dropped. `extract.py` also never passes `resolution_state`, so a `resolution`-typed row is stored `unresolved`.

## Problem
- Distinct statements about one exchange (for example `failure` and `resolution`) collapse into one row whose `event_type` is whichever group ran first; `event_type` selects the retention period CASE and the query-intent resolution boost.
- `recurrence` merges counts across semantically different statements.
- A `resolution`-typed event contradicts its own stored `resolution_state`.

## Reason for Change
The dedup scope decision of `memc002` chose full-scope exact hashing but never reconciled the key with the multi-evidence extraction design; the collapse is data loss at the canonical store boundary.

## Implementation Intent
Keep the extraction shape (route A). Dedup compares the normalized content hash and the `event_type`, so each type-classified statement dedups inside its own class and `recurrence` keeps meaning "the same statement of the same type repeated". Derive `resolution_state` for an extracted event from its type at the single construction point.

## Requirements
- `REQ-001`: `_find_exact_hash_duplicate` returns a candidate only when the normalized content hash and `event_type` both match.
- `REQ-002`: Two events with identical content and different types (a `failure` and a `resolution`) both persist; two events of the same type and normalized content still increment `recurrence`.
- `REQ-003`: The ingestion docstrings record the route A decision and the `recurrence` semantics (identical statement of the same type repeated).
- `REQ-004`: `_make_event` stores `resolution_state = resolved` for `EventType.RESOLUTION` and `unresolved` for every other extracted type.
- `REQ-005`: The three memory docs that state the dedup condition (overview, data-model and search, module reference) state the type-aware behavior.
- `REQ-006`: `_normalized_hash`, the candidate window through `iter_events`, existing rows, and the near-duplicate path stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify `_make_event` to set `resolution_state` from `event_type`. | `_make_event` never passes `resolution_state`, so every extracted row defaults to `unresolved`. | REQ-004, REQ-006; AC-4 | `scripts/agent/memory/extract.py` `_make_event` line 219 `return EpisodicEvent(` without `resolution_state`; `scripts/agent/memory/enums.py` `ResolutionState` (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify `_find_exact_hash_duplicate` to require an equal `event_type`, and update it and `_persist_event_with_dedup` docstrings. | The comparison at `_normalized_hash(candidate.content) == key` has no type term. | REQ-001, REQ-003, REQ-006; AC-1, AC-3 | `scripts/agent/memory/ingestion.py` `_find_exact_hash_duplicate` lines 162-176 and `_persist_event_with_dedup` lines 122-139 (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify to assert the stored state of a `resolution` event is `resolved` and that other types stay `unresolved`. | No test pins the `resolution_state` of an extracted event. | REQ-004; AC-4 | `tests/agent/memory/test_memory_extract.py` `test_extracts_resolution_event` line 46 asserts only the type (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify to add the type-aware dedup cases: different types with identical content both persist, same type still increments `recurrence`. | Existing dedup tests build every event with the default `EventType.FAILURE`, so none distinguishes the type. | REQ-001, REQ-002; AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py` `TestCanonicalPipeline` line 513 and its `_make_event(event_type=...)` helper line 45 (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the automatic-extraction sentence to say an identical event of the same type increments the recurrence. | Line 119 says only that "an identical event" increments the recurrence. | REQ-005; AC-5 | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` line 119 (`rg` over `docs/` for the dedup condition found three statements) (checked in Step 2) | N/A: documentation row | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify the write-path dedup paragraph to say the compared key is the normalized content hash and the event type. | Line 57 says exact dedup compares only "the normalized content hash". | REQ-005; AC-5 | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` line 57 (checked in Step 2) | N/A: documentation row | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the automatic-extraction dedup bullet to say the match requires the same event type. | The bullet at line 62 says "identical normalized content" only. | REQ-005; AC-5 | `docs/23_agent/agent_11_03_memory-module-reference.md` line 62; `docs/00_index.md` lists the file under the memory layer task (checked in Step 2) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/enums.py` | `EventType` and `ResolutionState` members used by the two changes. | REQ-001, REQ-004 |
| `scripts/agent/memory/models.py` | `EpisodicEvent.event_type` and `resolution_state` field types. | REQ-001, REQ-004 |
| `scripts/agent/memory/store.py` | `iter_events` supplies the candidate window and stays unchanged. | REQ-006 |
| `scripts/agent/memory/write_ops.py` | `increment_recurrence` and `save_event` are the two outcomes of the dedup decision. | REQ-002 |
| `scripts/db/episodic_retention.py` | `resolution_state` and `event_type` drive the retention predicate; it stays unchanged. | REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `_find_exact_hash_duplicate` ignores a candidate of another `event_type` and returns the first candidate of the same type and hash.
- AC-2 (REQ-002): `_persist_event_with_dedup` saves a `resolution` event whose content equals an existing `failure` row and does not call `increment_recurrence`; the same-type case still increments and does not save.
- AC-3 (REQ-003): The two ingestion docstrings state that dedup keys on normalized content and event type.
- AC-4 (REQ-004): `extract_memories` returns the `resolution` event with `ResolutionState.RESOLVED` and the other types with `UNRESOLVED`.
- AC-5 (REQ-005): Each of the three dedup statements names the event-type condition.
- AC-6 (REQ-006): Existing ingestion, extraction, and memory-layer tests stay green.

## Tests
- `REQ-001`, `REQ-002`: in `tests/agent/memory/test_memory_layer.py`, add a different-type case (both persist) and a same-type case (increment), and extend `test_first_matching_candidate_wins_and_self_never_matches` with a different-type candidate that must be skipped.
- `REQ-004`: in `tests/agent/memory/test_memory_extract.py`, assert the state of the `resolution` event and of one other type, and of a multi-evidence message that yields both.
- Targeted pytest on the two modules; no full-suite run.

## Documentation Impact
Three docs state the dedup condition and are updated for REQ-005: `docs/23_agent/agent_11_01_memory-overview-and-modes.md` (line 119), `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` (line 57), and `docs/23_agent/agent_11_03_memory-module-reference.md` (line 62; the memory layer row of `docs/00_index.md`). The `ResolutionState` vocabulary is described only in the generated reference, which lists the enum without semantics, so no further doc changes (checked in Step 2).

## Assumptions
- The owner chose route A and the narrow state rule (`resolution` only): recorded for this Plan in the Issue-cycle decision; `investigation_result` is not asserted resolved because the extractor never infers a conclusion.
- The key is the pair (normalized content hash, `event_type`); `resolution_state` is derived from the type at extraction, so it adds nothing to the key.
- Compatible overlap: the memrev001 Plan edits the same `_make_event` return statement on different lines (timestamps versus state), and the Depends-on bullet orders the two.
- With `resolution` rows stored `resolved`, the memrev001 Unknown about retention reclaiming extracted rows is answered for that type; its scoring and ordering effects are independent.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a type-blind key was ever an explicit design choice. | No prior issue or Plan states it. | Moot after the owner decision for route A; recorded in the docstring. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify | Low: one private constructor | 5 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium: dedup decides persist versus recurrence | 8 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low: test only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low: test only | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low: documentation | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (7 rows). `lint-imports` shows 10 contracts kept; the change adds no import: `ingestion.py` already imports `EpisodicEvent` and `extract.py` already imports `EventType` (add `ResolutionState` from `agent.memory.enums`, same package).
- Dependency graph: `_find_exact_hash_duplicate` has one production caller (`_persist_event_with_dedup`) and tests in `test_memory_layer.py`; `_make_event` has one caller (`_try_extract_from_message`). `tools/scan_change_consumers.py` is not required: no persisted schema, public API, or shared constant changes, and no symbol is removed or renamed.
- Alternative rejected: route B (one event per message) changes the extraction shape and needs a type precedence rule; the owner chose A.
- Alternative rejected for the key: `(hash, event_type, resolution_state)`; the state is a function of the type at extraction, and a later `verified` upgrade of an existing row must not defeat dedup.
- Existing rows are not rewritten; the change is forward-only. A pre-existing collapsed row stays a single row.
- Predictable fallout: `ingestion.py` and `extract.py` are far below the 32768 B gate; no covered instruction file, pinned count, tool inventory, or generated block changes; the generated reference lists symbols by name and a docstring edit does not change its rows.
- Historical churn (30 days): `test_memory_layer.py` 11, `ingestion.py` 8, `extract.py` 5, `test_memory_extract.py` 1.
- diff-cover baseline: not run; the tree is clean against `master`, so `diff-cover` has no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Set `resolution_state` from the event type in `_make_event` (`REQ-004`; `scripts/agent/memory/extract.py`).
   - [ ] Add the `event_type` term to `_find_exact_hash_duplicate` and record the decision in both docstrings (`REQ-001`, `REQ-003`; `scripts/agent/memory/ingestion.py`).
2. **Phase 2: Tests**
   - [ ] Add the resolution-state assertions (`REQ-004`; `tests/agent/memory/test_memory_extract.py`).
   - [ ] Add the type-aware dedup cases (`REQ-001`, `REQ-002`; `tests/agent/memory/test_memory_layer.py`).
3. **Phase 3: Documentation, deployment, and verification**
   - [ ] Update the three dedup statements (`REQ-005`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`).
   - [ ] Run the two test modules and `uv run python tools/run_validation_gates.py` (`REQ-006`; `scripts/agent/memory/ingestion.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-004`; `scripts/agent/memory/extract.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/ingestion.py` | Unit | `uv run pytest tests/agent/memory/test_memory_layer.py` | Type-aware dedup cases pass; existing cases pass. |
| `scripts/agent/memory/extract.py` | Unit | `uv run pytest tests/agent/memory/test_memory_extract.py` | State assertions pass. |
| The three memory docs | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs checkers pass. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: Rows saved before the fix are already collapsed and stay so. → **Mitigation**: Out of scope by the Issue; forward behavior only, and a migration would be its own owner decision.
- **Risk**: Same-content events of different types now persist, so one message can create several rows and the per-session event limit is consumed faster. → **Mitigation**: The extractor already emitted these events and the limit counts extracted events, not stored rows (`ExtractionPolicy`), so the limit is unchanged.
- **Risk**: Storing `resolution` events as `resolved` makes them eligible for retention once past their period. → **Mitigation**: This is the documented retention design (`amem005`); the owner confirmed the state rule.
- **Risk**: The shared `_make_event` edit conflicts textually with the memrev001 Plan. → **Mitigation**: The `Depends on` bullet orders the Plans; Step 8b judges the overlap.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: resolution state in `_make_event`, type-aware key in `_find_exact_hash_duplicate` | Completed | — | 20261221-105900 |  |
| 2 | Tests: resolution-state assertions and type-aware dedup cases | Completed | — | 20261221-105900 |  |
| 3 | Documentation, deployment, and verification | Completed | — | 20261221-105900 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-101300_01_scripts_agent_memory_extract.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-101300_02_scripts_agent_memory_ingestion.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-101300_05_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-101300_06_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261221-101300_07_docs_23_agent_agent_11_03_memory-module-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022833_memrev002_dedup-ignores-event-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-094011
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_layer.py`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-004 | Required Changes 4; Acceptance Criteria 2 | `scripts/agent/memory/extract.py` | 1, 3 | AC-4 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-006 | Constraints; Out of Scope | `scripts/agent/memory/extract.py` | 1, 3 | AC-4 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-001 | Implementation Intent route A; Required Changes (route A) | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 1 (decision record) | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-006 | Constraints; Out of Scope | `scripts/agent/memory/ingestion.py` | 1, 3 | AC-1, AC-3 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-004 | Required Changes 4; Acceptance Criteria 2 | `tests/agent/memory/test_memory_extract.py` | 2 | AC-4 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-001 | Implementation Intent route A; Required Changes (route A) | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (route A test); Acceptance Criteria 1 | `tests/agent/memory/test_memory_layer.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-5 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 3 | AC-5 | N/A | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-101300 -->
