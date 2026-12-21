## Goal
- Make every agent-extracted episodic event carry a real canonical `event_time`, `created_at`, and `updated_at`, so the retention age clock, the recency scoring factor, and the `iter_events` ordering work on production rows.

## Priority
Medium

## Scope
- **In-Scope**: Stamp the three timestamps once in `_make_event` (extract-time boundary); state the `updated_at` upsert semantics in the write path docstring; add tests for the saved-row read-back, the retention age clock with an empty versus populated `event_time`, and the recency boost on an extracted event.
- **Out-of-Scope**: `resolution_state` population (owned by sibling issue memrev002); retention period, threshold, and protection tuning (settled in `amem005`); `recency_days` tuning; the retention SQL, the `recency_boost` helper, the `EpisodicEvent` defaults, the schema defaults, and the `iter_events` ordering.
- **Dependencies**: The fix restores the age-clock design of the landed `amem003` and `amem005` Plans and the `episodic_events` defaults in the schema. The sibling issue memrev002 decides what retention can ever select; this Plan is needed either way for scoring and ordering and does not wait for it.

## Background
`_make_event` in `scripts/agent/memory/extract.py` builds `EpisodicEvent` without `event_time`, `created_at`, or `updated_at`. `EpisodicEvent` defaults all three to `""` (`scripts/agent/memory/models.py`). `_build_event_params` in `scripts/agent/memory/write_ops.py` binds them explicitly in the upsert, so the schema `NOT NULL DEFAULT (strftime(...))` never fires and every production row stores empty strings. `MemoryIngestionService._persist_event_with_embedding` is the only production caller of `save_event`, and `write_ops._EPISODIC_UPSERT_SQL` is the only `INSERT INTO episodic_events` in `scripts/` and `tools/`.

## Problem
- `scripts/db/episodic_retention.py` `_PROTECTION_SQL` computes `julianday('now') - julianday(event_time)`; `julianday('')` is `NULL`, so the age clause never selects an extracted row.
- `scripts/agent/memory/scoring.py` `score` skips the recency factor for an empty `event_time`, so extracted events lose up to 0.2 of score.
- `MemoryStore.iter_events` orders by `event_time DESC, event_id DESC`; a constant empty value makes the first key degenerate.

## Reason for Change
The timestamp columns, the retention age CASE, and the recency factor are shipped and documented contracts. The extraction write path breaks all three with empty-string bindings that also defeat the schema default.

## Implementation Intent
Decide once, at the single construction boundary: `_make_event` stamps one UTC instant in the schema's canonical format (`shared.json_utils.now_iso`, which delegates to the single format owner) into all three fields. The write path keeps binding the event's fields, and the schema default stays as the defense for any other writer.

## Requirements
- `REQ-001`: An event built by `_make_event` carries a non-empty `event_time`, `created_at`, and `updated_at`, all equal and in the format `YYYY-MM-DDTHH:MM:SSZ` produced by `now_iso`.
- `REQ-002`: The write path states its `updated_at` semantics: the upsert refreshes `updated_at` and preserves `event_time` and `created_at`.
- `REQ-003`: A saved extracted event reads back a parseable, non-empty `event_time`, and `julianday(event_time)` is not `NULL`.
- `REQ-004`: Retention age eligibility depends on a populated `event_time`: a resolved low-importance row past its period is selected by `select_deletable_events` only when `event_time` is populated.
- `REQ-005`: The recency boost applies to an event produced by extraction (it scores higher than the same event with an empty `event_time`).
- `REQ-006`: The retention SQL, `recency_boost`, the `EpisodicEvent` defaults, the schema defaults, and the `iter_events` ordering stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify `_make_event` to pass one `now_iso()` value as `event_time`, `created_at`, and `updated_at`. | `_make_event` builds `EpisodicEvent` without the three timestamp fields. | REQ-001, REQ-006; AC-1 | `scripts/agent/memory/extract.py` `_make_event` (line 219, `return EpisodicEvent(` without timestamps); `scripts/agent/memory/models.py` lines 64-66 default `""` (checked in Step 2) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Modify the `_build_event_params` and `save_event` docstrings to state the `updated_at` upsert semantics. | The upsert refreshes only `updated_at` and the docstrings do not say so. | REQ-002, REQ-006; AC-2 | `scripts/agent/memory/write_ops.py` `_EPISODIC_UPSERT_SQL` lines 28-43 (`updated_at=excluded.updated_at` only) and `_build_event_params` line 89 (checked in Step 2) | `tests/agent/memory/test_memory_vec_session.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify to assert extracted events carry equal canonical timestamps and that the recency boost applies to one. | No test pins the timestamps of an extracted event. | REQ-001, REQ-005; AC-1, AC-5 | `tests/agent/memory/test_memory_extract.py` `TestExtractMemories` (line 24); `scripts/agent/memory/scoring.py` `score` line 90 `recency_boost(...) if event.event_time else 0.0` (checked in Step 2) | itself | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify to add a real-database round trip: an extracted event saved by `save_event` reads back a non-empty `event_time` with non-`NULL` `julianday`. | The only real-database write-path module (`write_ops.save_event` into `episodic_events`) has no timestamp assertion. | REQ-003; AC-3 | `tests/agent/memory/test_memory_vec_session.py` lines 62-64 and 89 (`write_ops.save_event` with a real `DbConfig`); churn 6 commits in 30 days (checked in Step 3) | itself | Verified |
| `tests/db/test_episodic_retention.py` | Modify to add a case: a resolved row past its period with `event_time = ''` is not selected, and the same row with a populated `event_time` is. | No test shows the age clause depends on a populated `event_time`. | REQ-004; AC-4 | `scripts/db/episodic_retention.py` `_PROTECTION_SQL` line 37 `julianday(event_time)`; `tests/db/test_episodic_retention.py` `TestEligibilityByEventTypePeriod` line 207 and `_insert_event` line 141 (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/models.py` | `EpisodicEvent` defaults the three timestamps to `""`; it stays unchanged. | REQ-001, REQ-006 |
| `scripts/agent/memory/scoring.py` | `score` guards an empty `event_time`; the recency helper keeps its contract. | REQ-005, REQ-006 |
| `scripts/agent/memory/ingestion.py` | `_persist_event_with_embedding` is the only production caller of `save_event`. | REQ-003 |
| `scripts/agent/memory/store.py` | `iter_events` documents `event_time DESC, event_id DESC`. | REQ-006 |
| `scripts/db/episodic_retention.py` | The age clause that consumes `event_time`; it stays unchanged. | REQ-004, REQ-006 |
| `scripts/db/schema_sql.py` | `episodic_events` defaults at lines 127-129 stay as the defense for other writers. | REQ-006 |
| `scripts/shared/json_utils.py` | `now_iso` is the single owner of the timestamp format. | REQ-001 |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Line 50 describes the `event_time` ordering; its wording stays accurate. | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-006): `extract_memories` returns events whose three timestamps are non-empty, equal, and match `YYYY-MM-DDTHH:MM:SSZ`.
- AC-2 (REQ-002): The `write_ops.py` docstrings state that the upsert refreshes `updated_at` and preserves `event_time` and `created_at`.
- AC-3 (REQ-003): A saved extracted event reads back `event_time != ''` and `julianday(event_time)` is not `NULL`.
- AC-4 (REQ-004): The retention test selects the populated row and not the empty-`event_time` row.
- AC-5 (REQ-005): An extracted event scores higher through `score` than the same event with `event_time=""`.
- AC-6 (REQ-006): Existing memory and retention tests stay green.

## Tests
- `REQ-001`, `REQ-005`: in `tests/agent/memory/test_memory_extract.py`, extract one event, assert the timestamp shape and equality, and compare `score` against a `dataclasses.replace(event, event_time="")` copy.
- `REQ-003`: in `tests/agent/memory/test_memory_vec_session.py`, save an extracted event through `write_ops.save_event` and read the row back with `SELECT event_time, julianday(event_time)`.
- `REQ-004`: in `tests/db/test_episodic_retention.py`, insert two resolved rows past the period, one with `event_time = ''`, and assert `select_deletable_events` returns only the populated one.
- Targeted pytest on the three modules; no full-suite run (the issue's Testing Expectations).

## Documentation Impact
N/A: `docs/23_agent/agent_11_03_memory-module-reference.md` line 50 states only the `event_time` ordering, and no `docs/` file states that the timestamps are populated or that recency scoring is live, so no wording becomes inaccurate (checked in Step 2; `rg -l event_time docs` lists that one file). REQ-002 is a source docstring.

## Assumptions
- Extract-time stamping is the chosen boundary because `_make_event` is the single construction point of extracted events and `models.py` defaults are shared by tests and the row mapper.
- One `now_iso()` instant for all three fields is acceptable: for a newly extracted event the three times are the same moment.
- The sibling issue memrev002 changes `resolution_state` and possibly `_make_event`'s arguments; the two Plans are compatible and touch different lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether retention is intended to reclaim agent-extracted rows at all, since the state-protection predicate excludes `unresolved` rows. | Owner decision tied to the `resolution_state` default question. | Resolved by the memrev002 Plan; this Plan's scoring and ordering effects hold either way. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/extract.py` | Modify | Low: one private constructor, one caller | 5 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | Low: docstring only | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low: test only | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_episodic_retention.py` | Modify | Low: test only | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (5 rows). Architecture: `lint-imports` reports 10 contracts kept; `agent.memory.extract` already imports `shared.memory_defaults`, and `agent.memory.write_ops` already imports `shared.json_utils.now_iso`, so the new `now_iso` import in `extract.py` adds no new layer edge.
- Dependency graph: `_make_event` is private to `extract.py` and called only there (`rg _make_event scripts`); `extract_memories` is consumed by `ingestion.py`. `tools/scan_change_consumers.py --seed _make_event` found only test modules that import other names from `extract.py` (`test_memory_extract.py`, `test_memory_layer.py`), both executed by testmon; not affected beyond the listed test row.
- Historical: churn in 30 days is `write_ops.py` 7, `test_memory_vec_session.py` 6, `extract.py` 5, `test_episodic_retention.py` 3, `test_memory_extract.py` 1.
- Operational: no schema change, no MCP server, no DB lock concern; the schema DDL is untouched, so `rules/persisted-schema-change.md` does not apply.
- Predictable fallout: `extract.py` is 12248 B and `write_ops.py` 8844 B against the 32768 B gate, not affected; no covered instruction file, pinned count, tool inventory, or generated block changes; no test compares an extracted `EpisodicEvent` by equality (`tests/agent/memory/test_mapper.py` builds its own).
- Alternative rejected: omitting the three columns in `_EPISODIC_UPSERT_SQL` so the schema default fires would change the SQL and the parameter tuple, and `event_time` would then differ from the in-memory event the caller holds.
- `updated_at` semantics: on conflict the upsert sets `updated_at=excluded.updated_at` only, so a re-save refreshes it and keeps the original `event_time` and `created_at`; the exact-hash duplicate path (`increment_recurrence`) updates `recurrence` only and does not touch `updated_at` (outside this Plan).
- diff-cover baseline: not run. The working tree is clean against `master`, so `diff-cover` has no changed lines to report; the 90% changed-line threshold of `rules/toolchain.md` section 7 applies to the implementation.

## Implementation steps
1. **Phase 1: Core change**
   - [ ] Stamp the three timestamps with one `now_iso()` call in `_make_event` (`REQ-001`; `scripts/agent/memory/extract.py`).
   - [ ] State the `updated_at` upsert semantics in the docstrings (`REQ-002`; `scripts/agent/memory/write_ops.py`).
2. **Phase 2: Tests**
   - [ ] Add the timestamp-shape and recency-boost assertions (`REQ-001`, `REQ-005`; `tests/agent/memory/test_memory_extract.py`).
   - [ ] Add the real-database round trip (`REQ-003`; `tests/agent/memory/test_memory_vec_session.py`).
   - [ ] Add the empty-versus-populated age-clock case (`REQ-004`; `tests/db/test_episodic_retention.py`).
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted pytest modules and `uv run python tools/run_validation_gates.py` (`REQ-006`; `scripts/agent/memory/extract.py`, `scripts/agent/memory/write_ops.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/memory/extract.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/extract.py` | Unit | `uv run pytest tests/agent/memory/test_memory_extract.py` | Timestamp and recency assertions pass. |
| `scripts/agent/memory/write_ops.py` | Integration (real SQLite) | `uv run pytest tests/agent/memory/test_memory_vec_session.py` | Saved row reads back a populated `event_time`. |
| `scripts/db/episodic_retention.py` | Integration (in-memory SQLite) | `uv run pytest tests/db/test_episodic_retention.py` | Only the populated row is selected. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: An existing test builds extracted events and asserts equality with timestamp-less events. → **Mitigation**: Step 3's search found none; the targeted pytest run in Phase 3 would show it.
- **Risk**: Existing production rows keep empty timestamps, so the fix does not repair them. → **Mitigation**: Out of scope; the issue asks for new rows only, and the schema default still covers other writers; a backfill would be a separate issue.
- **Risk**: The vec-session tests skip when the sqlite-vec extension is absent, so REQ-003 could pass vacuously on a host without it. → **Mitigation**: Run the module on a host that has `/opt/llm/sqlite-vec/vec0.so` and confirm it is not reported as skipped.
- **Risk**: Sibling Plan memrev002 edits the same `_make_event` neighbourhood. → **Mitigation**: Step 8b overlap judgment; the two edits are on different lines (arguments versus the timestamp fields).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core change: stamp timestamps in `_make_event`, document `updated_at` semantics | Completed | — | 20261221-105030 |  |
| 2 | Tests: extract assertions, real-database round trip, retention age clock | Completed | — | 20261221-105030 |  |
| 3 | Deployment and verification: targeted pytest, validation gates, deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-100702_01_scripts_agent_memory_extract.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-100702_02_scripts_agent_memory_write_ops.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-100702_05_tests_db_test_episodic_retention.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-022832_memrev001_episodic-timestamps-empty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-093719
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/memory/extract.py`, `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/db/test_episodic_retention.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1; Summary | `scripts/agent/memory/extract.py` | 1, 3 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-006 | Constraints; AI Implementation Instruction | `scripts/agent/memory/extract.py` | 1, 3 | AC-1 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-002 | Constraints (updated_at semantics) | `scripts/agent/memory/write_ops.py` | 1, 3 | AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-006 | Constraints; AI Implementation Instruction | `scripts/agent/memory/write_ops.py` | 1, 3 | AC-2 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-001 | Required Changes 1; Summary | `tests/agent/memory/test_memory_extract.py` | 2 | AC-1, AC-5 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes 3 | `tests/agent/memory/test_memory_extract.py` | 2 | AC-1, AC-5 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes 2; Acceptance Criteria 1 | `tests/agent/memory/test_memory_vec_session.py` | 2 | AC-3 | `tests/agent/memory/test_memory_vec_session.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes 2 (retention age assertion) | `tests/db/test_episodic_retention.py` | 2 | AC-4 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-100702 -->
