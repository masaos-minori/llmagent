## Goal
- A session records in `session.sqlite` how far its messages were turned into Episodic Memory, so loading it in a new process does not extract the same messages again.

## Priority
Medium

## Scope
- **In-Scope**: persisting the extraction position per session without a schema change; excluding that record from conversation reads and from turn compensation; regression tests; documentation.
- **Out-of-Scope**: deduplication rules, extraction rules, schema changes, and repair of `recurrence` values already inflated.
- **Dependencies**: The r2session001 refactor named by the Issue is in HEAD, so no ordering applies. The sibling compression Issue (ltm003) is resolved in HEAD by ADR-021 and needs no ordering.

## Background
Filed from a review at `fb87250b3`. Verified at the current HEAD:

- The marker is still the in-process dictionary `AgentSession._memory_finalized`.
- ADR-021 (commit `1350d356b`) replaced delete-and-reinsert compression: stored rows are appended only, so message ids are no longer rewritten. The Issue's "compression re-inserts rows" claim and its "same transaction as a history rewrite" change no longer apply.
- Extraction now also runs before compaction (`SessionPersister.persist_rows_before_coverage`), using the same marker.

## Problem
A new process starts with an empty marker map, so loading a session and leaving it re-extracts its whole history. Reproduced with a temporary database and the real ingestion service: three simulated process restarts raised the summed `recurrence` of two events from 2 to 4 and then 6.

## Reason for Change
`recurrence` is meant to count repeated statements; it affects ranking and retention.

## Implementation Intent
Store the position as an appended `system` row of the session, as ADR-021 already stores the summary and reduction state, and read it back together with the in-process marker.

## Requirements
- `REQ-001`: the extraction position of a session MUST be stored in `session.sqlite` and survive a process restart; a session without a stored position defaults to 0.
- `REQ-002`: the change MUST NOT alter the database schema, so existing session databases stay accepted and unchanged in shape.
- `REQ-003`: the position record MUST NOT be read as conversation: it is excluded from `fetch_messages` and `fetch_messages_after`.
- `REQ-004`: turn compensation MUST NOT delete a position record.
- `REQ-005`: the session data-layer and memory documentation MUST describe the stored position and the one-time catch-up for older sessions.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify: add the position-row prefix, a latest-position read, and exclude position rows in `fetch_messages`, `fetch_messages_after` and `delete_messages_from`. | The repository has no stored position and returns or deletes every row. | `REQ-001`, `REQ-003`, `REQ-004` / `AC-1`, `AC-3`, `AC-4` | `scripts/agent/session_message_repo.py:128` `delete_messages_from`; `:194` `fetch_messages`; `:230` `fetch_messages_after` (checked in Step 3) | `tests/agent/test_session_message_repo.py`, `tests/agent/test_memory_position.py` | Verified |
| `scripts/agent/session.py` | Modify `memory_finalized_marker` to return the larger of the in-process and stored positions, and `record_memory_finalized_marker` to append a position row when the marker advances. | The marker lives only in process memory. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/session.py:86` `memory_finalized_marker`; `:96` `record_memory_finalized_marker`; `:138` `_memory_finalized` (checked in Step 2) | `tests/agent/test_agent_session.py`, `tests/agent/test_memory_position.py` | Verified |
| `tests/agent/test_memory_position.py` | Create end-to-end tests over `AgentSession`, `SessionPersister`, the real ingestion service and a temporary session database. | No test simulates a second process. | `REQ-001`..`REQ-004` / `AC-1`..`AC-4` | `rg -n memory_finalized tests` shows only in-process and mocked cases (checked in Step 3) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify `TestMemoryFinalizedMarker` to start real sessions before recording. | It records a marker for session ids that do not exist, which now violates the foreign key. | `REQ-001` / `AC-1` | `tests/agent/test_agent_session.py` `test_marker_defaults_to_zero_and_records` failed with `FOREIGN KEY constraint failed` on a scratch prototype (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: add the exclusion and compensation cases for position rows. | The new filters need direct pins. | `REQ-003`, `REQ-004` / `AC-3`, `AC-4` | `tests/agent/test_session_message_repo.py` `TestFetchMessagesAfter` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the session-transition and restore paragraphs: the extraction position is a stored row, excluded on load. | They describe a marker without saying it is lost at exit and list only summary and state rows. | `REQ-005` / `AC-5` | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:44` `finalized boundary marker`; `:117` restore rules (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the `Extraction` bullet: the position persists across restarts; sessions without one are extracted once more. | It states only that a finalized history is not extracted again. | `REQ-005` / `AC-5` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md:64` `already finalized` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify: state that `messages` also holds the memory position rows. | The Issue requires the data-layer page to describe the stored value. | `REQ-005` / `AC-5` | `docs/23_agent/agent_09_01_data-layer-session-db.md` session-table description; no mention of a position (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session_persister.py` | Both callers read and advance the marker; unchanged. | `REQ-001` |
| `scripts/agent/reduction_state.py` | Precedent for state stored as `system` rows. | `REQ-002` |
| `scripts/agent/services/session_restore.py` | Builds the restored history from `fetch_messages`; unchanged because the repository filters the rows. | `REQ-003` |
| `scripts/db/schema_sql.py` | `messages` definition; unchanged. | `REQ-002` |
| `scripts/shared/schema_fingerprint.py` | A column or table would move the fingerprint and refuse existing files. | `REQ-002` |
| `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md` | Append-only record decision. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): after a session is extracted, a new `AgentSession` on the same database returns the stored position, and leaving the unchanged session again creates no event and leaves every `recurrence` unchanged.
- `AC-2` (`REQ-002`): the session database shape equals the canonical fingerprint before and after, and `scripts/db/schema_sql.py` is unchanged.
- `AC-3` (`REQ-003`): a loaded session contains no position row, and after compression plus a restart no event is added and `recurrence` is unchanged.
- `AC-4` (`REQ-004`): a position written during a turn that is then compensated is still present, and earlier rows are not extracted again.
- `AC-5` (`REQ-005`): the three pages describe the behaviour and the documentation gates pass.

## Tests
- `tests/agent/test_memory_position.py` (`REQ-001`..`REQ-004`): restart without new messages; restart with new messages extracts only the new ones; extraction before coverage, then restart; rollback after a mid-turn position; session without a position is extracted exactly once; an unreadable position row yields 0 with a warning; a failed position write keeps the in-process marker. The module declares a test-taxonomy marker.
- `tests/agent/test_session_message_repo.py` (`REQ-003`, `REQ-004`): position rows excluded from both reads; `delete_messages_from` keeps them.
- `tests/agent/test_agent_session.py` (`REQ-001`): stored and in-process marker per session.

## Documentation Impact
Update the state-model, memory-overview and session data-layer pages (`REQ-005`).

## Assumptions
- Decision D-1 (storage): an appended `system` row `[Memory position]` with the message id. Rejected: a new column or table (moves the schema fingerprint, so every existing database is refused and needs an operator step or destructive recreation); `session_diagnostics` (rows are purged by retention, which would silently restart extraction).
- Decision D-2 (default for existing databases): a session without a position is treated as 0, so it is extracted once more and then stays stable. Rejected: treating it as already extracted, which would permanently lose memory from sessions that ended without extraction. The one-time `recurrence` increment is recoverable ranking noise; lost events are not.
- Decision D-3: compensation keeps position rows. A position written mid-turn covers only rows at or below the turn-start marker, so it stays valid after the rollback.
- Decision D-4: the events and the position are not written in one transaction. A crash between them repeats one extraction, which exact-hash dedup turns into a `recurrence` increment, never a duplicate event.
- Overlap judgment: the sess006 retention Plan ages a session by its newest message. A position row is written after new rows were extracted (or once for an older session), so it can only retain a session longer. Compatible: either order.
- Overlap judgment: the sess005 index Plan also targets the session data-layer page and speeds the position lookup. Compatible: either order.
- Overlap judgment: the sess002 title Plan also targets `scripts/agent/session.py` and the state-model page, in title methods and the title section. Compatible: either order.
- Overlap judgment: the ctxasm001 context-assembly and cmdrm001 command-removal Plans share the repository, session, test and documentation rows. Compatible: their code is in HEAD, and this Plan builds on it.- Adversarial verification (2026-12-25): no counter-evidence. Position rows are excluded from `fetch_messages_after`, so the already-finalized check still holds; other readers of `messages` only count rows.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify | High: every session read and the compensation delete | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Medium: marker read and write now touch the database | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_memory_position.py` | Create | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |

## Design
Path B: more than 3 files and a change to persisted data (a new row kind).

- Row format: `role = 'system'`, content `[Memory position]` followed by a newline and the message id. The latest row wins.
- `AgentSession` keeps its two-method contract, so `SessionPersister` and its callers are unchanged. The in-process dictionary stays as the fallback when the write fails.
- A row is appended only when the new marker is greater than the stored one, so an unchanged session writes nothing and a session with no messages gets no row.
- The repository excludes the rows in SQL, so restore, export, orphan tool-call repair and the reduction counts never see them. `/session list` already counts non-system rows only.

Verification (scratch copy of the repository with a prototype of both changes):
- Three simulated restarts: `recurrence` stays at its first value.
- The agent, integration and db test packages: the one attributable failure is `test_marker_defaults_to_zero_and_records`. Failures in the lifecycle command-validator and integration tests are attributed to the scratch location, and three in `test_tool_runner.py` are pre-existing (recorded by the sess001 Plan).

Persisted-schema checklist: no DDL changes, so items 1-6 do not apply. Item 7: no existing value changes meaning; absence of a row is the only old state (D-2).

Consumer scan: `memory_finalized_marker`, `record_memory_finalized_marker` and `fetch_messages_after` are called only by `scripts/agent/session_persister.py` (reference row); `delete_messages_from` only by the turn boundary (unchanged contract). Module sizes are well under the 32768 B gate.

## Implementation steps
1. **Phase 1: Repository and session**
   - [ ] Add the position read and the row filters in `scripts/agent/session_message_repo.py` (`REQ-001`, `REQ-003`, `REQ-004`).
   - [ ] Extend the marker methods in `scripts/agent/session.py` (`REQ-001`, `REQ-002`).
2. **Phase 2: Tests**
   - [ ] Create `tests/agent/test_memory_position.py` and update `tests/agent/test_agent_session.py` and `tests/agent/test_session_message_repo.py` (`REQ-001`..`REQ-004`).
3. **Phase 3: Documentation**
   - [ ] Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md` and `docs/23_agent/agent_09_01_data-layer-session-db.md` (`REQ-005`).
4. **Phase 4: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision. No database step is needed.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_memory_position.py` | Integration (temporary database) | `uv run pytest tests/agent/test_memory_position.py` | pass; the restart case fails before the change | Not run: file does not exist; restart behaviour reproduced by script |
| `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py` | Unit | `uv run pytest tests/agent/test_agent_session.py tests/agent/test_session_message_repo.py tests/agent/test_session_persister.py` | pass | 165 passed |
| `scripts/agent/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: message counts that include `system` rows grow by one per extraction. → **Mitigation**: session listing already excludes `system` rows; the data-layer page states the new rows.
- **Risk**: a suffix shorter than the extractor's minimum turn count now stays skipped across restarts, as it already is within one process. → **Mitigation**: suffixes end at completed turns, which hold at least a user and an assistant row.
- **Risk**: an older session refreshes its last-activity time at its one-time catch-up. → **Mitigation**: it only delays retention; recorded in the overlap judgment.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repository and session | In Progress | — | — |  |
| 2 | Tests | In Progress | — | — |  |
| 3 | Documentation | In Progress | — | — |  |
| 4 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123223_01_scripts_agent_session_message_repo.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123223_02_scripts_agent_session.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123223_03_tests_agent_test_memory_position.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123223_06_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123223_07_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123223_08_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211822_ltm010_memory-extraction-position-persistence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-094242
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/agent/session_message_repo.py`, `scripts/agent/session.py`, `tests/agent/test_memory_position.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/session_message_repo.py` | 1 | AC-1, AC-3, AC-4 | `tests/agent/test_session_message_repo.py`, `tests/agent/test_memory_position.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `scripts/agent/session_message_repo.py` | 1 | AC-1, AC-3, AC-4 | `tests/agent/test_session_message_repo.py`, `tests/agent/test_memory_position.py` | Derived from confirmed evidence |
| REQ-004 | Acceptance Criteria | `scripts/agent/session_message_repo.py` | 1 | AC-1, AC-3, AC-4 | `tests/agent/test_session_message_repo.py`, `tests/agent/test_memory_position.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py`, `tests/agent/test_memory_position.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/session.py` | 1 | AC-1, AC-2 | `tests/agent/test_agent_session.py`, `tests/agent/test_memory_position.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/test_memory_position.py` | 2 | AC-1, AC-4 | `tests/agent/test_memory_position.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria | `tests/agent/test_memory_position.py` | 2 | AC-1, AC-4 | `tests/agent/test_memory_position.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/test_agent_session.py` | 2 | AC-1 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `tests/agent/test_session_message_repo.py` | 2 | AC-3, AC-4 | `tests/agent/test_session_message_repo.py` | Derived from confirmed evidence |
| REQ-004 | Acceptance Criteria | `tests/agent/test_session_message_repo.py` | 2 | AC-3, AC-4 | `tests/agent/test_session_message_repo.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-5 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123223 -->
