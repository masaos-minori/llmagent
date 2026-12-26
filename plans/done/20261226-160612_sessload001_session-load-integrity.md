## Goal
- Load a session with damaged tool-call rows into a valid history, tell the operator what was left out, and report the damage in consistency checks.

## Priority
Medium

## Scope
- **In-Scope**: Validation of stored `tool_calls`, exclusion of unpaired tool rows at load with a count, the matching reduction-state adjustment, and warning-level consistency findings.
- **Out-of-Scope**: Rewriting or deleting stored rows; new database constraints; changing the consistency pass/fail predicate.
- **Dependencies**: Depends on the turn and lock Plans, which change the same repository, command, and document files.
  - **Depends on**: plans/20261226-160316_sessturn001_interrupted-turn-records.md | phase all | both edit the load-repair document section
  - **Depends on**: plans/20261226-160408_sessproc001_session-single-writer.md | phase all | both change the message repository and session command modules

## Background
Load-time repair covers only unanswered calls.

## Problem
- Confirmed (reproduced on a temporary database): `_parse_row` in `scripts/agent/session_message_repo.py` drops an unreadable `tool_calls`, and `restore_session` keeps the tool row without its call. That the model server rejects such a history is inferred.
- Confirmed (reproduced): `tool_calls` that is valid JSON of the wrong shape (an object, a string, or an entry without `id`) makes `/session load` raise `TypeError` or `KeyError` in `repair_orphan_tool_calls` (`scripts/agent/services/session_restore.py`).
- Confirmed (reproduced): `check_session_consistency` in `scripts/db/session_consistency.py` reports the damaged database as consistent. It checks counts, orphan messages, readability, and schema, but not message content.

## Reason for Change
Found by a review of session and long-term memory handling on 2026-12-26 (commit 8cc85d860). The behavior affects data integrity, security, or correctness of what the agent remembers and sends to the model.

## Implementation Intent
Treat an invalid shape as unreadable, drop tool rows that no call precedes, keep the covered-row accounting consistent with the dropped rows, and report both conditions.

## Requirements
- `REQ-001`: A stored `tool_calls` value that is not a list of objects with an `id` and a function name MUST be treated as unreadable and MUST NOT raise during load.
- `REQ-002`: Load MUST exclude a tool row that no preceding assistant call declares and MUST report the number excluded to the operator; stored rows MUST NOT change.
- `REQ-003`: Excluding rows inside the covered prefix of a saved reduction MUST move them from covered to hidden so that the summary neither duplicates nor drops other rows.
- `REQ-004`: The consistency report MUST count invalid `tool_calls` values and unpaired tool rows and show them as warnings, without changing the pass/fail predicate used by recovery verification.
- `REQ-005`: The state model document MUST describe the load behavior and the warnings.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify `_parse_row` to validate the `tool_calls` shape. | Wrong shapes reach the repair step and crash it. | REQ-001 | `_parse_row` (checked in Step 2) | `tests/agent/test_session_message_repo.py` | Verified |
| `scripts/agent/services/session_restore.py` | Modify: drop unpaired tool rows, count them, and adjust covered and hidden rows. | Broken JSON leaves an orphan tool row in history. | REQ-002, REQ-003 | `repair_orphan_tool_calls` call and reduction decode (checked in Step 2) | `tests/agent/test_session_restore.py` | Verified |
| `scripts/agent/services/models.py` | Modify `SessionRestoreResult` with the excluded count. | The count must reach the command. | REQ-002 | `SessionRestoreResult` (checked in Step 3) | `tests/agent/test_session_restore.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the load success message. | The operator must be told. | REQ-002 | Load success message (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/db/models.py` | Modify `SessionConsistencyReport` with two counts. | No field exists. | REQ-004 | `SessionConsistencyReport` (checked in Step 3) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/session_consistency.py` | Modify: compute the two counts. | The check reports a broken store as consistent. | REQ-004 | `check_session_consistency` (checked in Step 2) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/agent/services/db_maintenance_service.py` | Modify: include the counts in the recovery and health summary as warnings. | The summary is the operator view. | REQ-004 | Consistency summary in the maintenance service (checked in Step 3) | `tests/db/test_session_consistency.py` | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: wrong-shape row tests. | New behavior. | REQ-001 | Repository tests (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_restore.py` | Modify: damaged-row load tests with and without a saved reduction. | New behavior. | REQ-002, REQ-003 | Restore tests (checked in Step 3) | itself | Verified |
| `tests/db/test_session_consistency.py` | Modify: warning count tests. | New behavior. | REQ-004 | Consistency tests (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: message test. | New text. | REQ-002 | Session command tests (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the Load-Time Orphan Repair section. | Behavior changes. | REQ-005 | Section `Load-Time Orphan Repair` (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/reduction_state.py` | `covered_length`, `stored_row_count`, and `encode_state_row` accounting. | REQ-003 |
| `scripts/db/recovery_verification.py` | Uses the consistency predicate, which stays unchanged. | REQ-004 |
| `tests/db/test_db_recovery.py` | Recovery verification must still pass. | REQ-004 |

## Acceptance Criteria
- `AC-1` (REQ-001): Loading `{"a":1}`, `"str"`, and `[{"x":1}]` values succeeds.
- `AC-2` (REQ-002): A session with a broken call row loads a history without orphan tool rows and prints the excluded count.
- `AC-3` (REQ-003): With a saved summary covering the damaged row, the remaining rows appear exactly once.
- `AC-4` (REQ-004): The check reports the counts, and a backup with one damaged message still passes recovery verification.
- `AC-5` (REQ-005): The section describes the behavior.

## Tests
- REQ-001: each wrong shape and broken JSON.
- REQ-002: parallel calls, repeated call ids, a tool row before its call.
- REQ-003: excluded row before and after the covered boundary.
- REQ-004: counts and unchanged predicate.
- REQ-005: documentation gates.

## Documentation Impact
The state model document (REQ-005).

## Assumptions
- Stored rows are never rewritten (ADR-021).
- Compatible overlap with the open mypy-cleanup Plans (tmdb001, tmagent001, tmagent004): they make type-only edits to shared test files; new test code of this Plan is written mypy-clean, and whichever lands second rebases.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner decision taken (recommended option): damaged content is a warning, not a consistency failure, so one bad message cannot block a restore. | N/A: decided | N/A: decided | False |
| UNK-02 | A row excluded past the covered boundary may cause one row to be included again after the next save. | Not reproduced | Accept; harmless repetition. Test documents it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_message_repo.py` | Modify | Medium: every load | 11 | High (92% single author) | not applicable (not deployed) |
| `scripts/agent/services/session_restore.py` | Modify | High: restore path | 5 | High (96% single author) | not applicable (not deployed) |
| `scripts/agent/services/models.py` | Modify | Low: additive field | 14 | High (95% single author) | not applicable (not deployed) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 21 | High (96% single author) | not applicable (not deployed) |
| `scripts/db/models.py` | Modify | Low: additive fields | 5 | High (96% single author) | not applicable (not deployed) |
| `scripts/db/session_consistency.py` | Modify | Medium | 11 | High (100% single author) | not applicable (not deployed) |
| `scripts/agent/services/db_maintenance_service.py` | Modify | Low | 3 | High (89% single author) | not applicable (not deployed) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | 12 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/test_session_restore.py` | Modify | Low | 7 | High (100% single author) | not applicable (not deployed) |
| `tests/db/test_session_consistency.py` | Modify | Low | 7 | High (100% single author) | not applicable (not deployed) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 22 | High (100% single author) | not applicable (not deployed) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low | 17 | High (100% single author) | not applicable (not deployed) |

## Design
Order in restore: parse rows, drop unpaired tool rows, then run the existing orphan repair for unanswered calls, then decode the reduction state with `k` excluded rows inside the covered prefix: `covered_rows -= k`, `hidden_rows += k`.

The new report fields default to 0 and stay out of `_CANONICAL_FINDING_FIELDS`.

Consumer scan: `SessionRestoreResult` and `SessionConsistencyReport` gain defaulted fields, so existing constructors keep working. Module size: all below 32768 B.

## Implementation steps
1. **Phase 1: Load**
   - [ ] Validate the shape (REQ-001; `scripts/agent/session_message_repo.py`)
   - [ ] Drop unpaired rows and adjust the accounting (REQ-002, REQ-003; `scripts/agent/services/session_restore.py`)
   - [ ] Add the count field (REQ-002; `scripts/agent/services/models.py`)
   - [ ] Show the count (REQ-002; `scripts/agent/commands/cmd_session.py`)
2. **Phase 2: Consistency**
   - [ ] Add the report fields (REQ-004; `scripts/db/models.py`)
   - [ ] Compute them (REQ-004; `scripts/db/session_consistency.py`)
   - [ ] Show the warnings (REQ-004; `scripts/agent/services/db_maintenance_service.py`)
3. **Phase 3: Tests and documentation**
   - [ ] Add shape tests (REQ-001; `tests/agent/test_session_message_repo.py`)
   - [ ] Add load tests (REQ-002, REQ-003; `tests/agent/test_session_restore.py`)
   - [ ] Add consistency tests (REQ-004; `tests/db/test_session_consistency.py`)
   - [ ] Add the message test (REQ-002; `tests/agent/commands/test_agent_cmd_session.py`)
   - [ ] Update the section (REQ-005; `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Load and consistency | Unit/Integration | `uv run pytest tests/agent/test_session_message_repo.py tests/agent/test_session_restore.py tests/db/test_session_consistency.py tests/agent/commands/test_agent_cmd_session.py tests/db/test_db_recovery.py` | All pass | Passed within the 1524-test baseline run at 20d0bf433 |
| Layering | Static | `uv run lint-imports` | No violation | Not run at plan time |
| Docs | Documentation check | `uv run python tools/run_validation_gates.py` | All pass | Not run at plan time: unchanged |
| Changed lines | Coverage | `rules/toolchain.md` section 7 (`diff-cover`) | At least 90 percent | N/A: no `scripts/` diff at plan time |

## Risks
- **Risk**: Dropping a tool row removes information the model used. → **Mitigation**: Only rows the server would reject are dropped, and they stay in the database.
- **Risk**: The accounting adjustment is wrong for a saved summary. → **Mitigation**: Tests on both sides of the covered boundary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Load | Completed | — | 20261226-185944 |  |
| 2 | Consistency | Completed | — | 20261226-185944 |  |
| 3 | Tests and documentation | Completed | — | 20261226-185944 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-185843_01_scripts_agent_session_message_repo.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-185843_02_scripts_agent_services_session_restore.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-185843_03_scripts_agent_services_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-185843_04_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-185843_05_scripts_db_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-185843_06_scripts_db_session_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-185843_07_scripts_agent_services_db_maintenance_service.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-185843_08_tests_agent_test_session_message_repo.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-185843_09_tests_agent_test_session_restore.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-185843_10_tests_db_test_session_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-185843_11_tests_agent_commands_test_agent_cmd_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261226-185843_12_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-152541_sessload001_session-load-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-160612
- **Evidence revision**: 20d0bf433a493b65346d37cac55d99024dd088b8
- **Related target files**: `scripts/agent/session_message_repo.py`, `scripts/agent/services/session_restore.py`, `scripts/agent/services/models.py`, `scripts/agent/commands/cmd_session.py`, `scripts/db/models.py`, `scripts/db/session_consistency.py`, `scripts/agent/services/db_maintenance_service.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_restore.py`, `tests/db/test_session_consistency.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem, first item; Verification Results | `scripts/agent/session_message_repo.py` | 1 | AC-1 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Constraints | `scripts/agent/services/session_restore.py` | 1 | AC-2 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-003 | Verification Results | `scripts/agent/services/session_restore.py` | 1 | AC-3 | `tests/agent/test_session_restore.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes; Constraints | `scripts/agent/services/models.py` | 1 | AC-2 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `scripts/agent/commands/cmd_session.py` | 1 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/db/models.py` | 2 | AC-4 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/db/session_consistency.py` | 2 | AC-4 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-004 | Required Changes; Acceptance Criteria | `scripts/agent/services/db_maintenance_service.py` | 2 | AC-4 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-001 | Problem, first item; Verification Results | `tests/agent/test_session_message_repo.py` | 3 | AC-1 | `tests/agent/test_session_message_repo.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Constraints | `tests/agent/test_session_restore.py` | 3 | AC-2 | `tests/agent/test_session_restore.py` | Explicit in issue |
| REQ-003 | Verification Results | `tests/agent/test_session_restore.py` | 3 | AC-3 | `tests/agent/test_session_restore.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes; Acceptance Criteria | `tests/db/test_session_consistency.py` | 3 | AC-4 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 3 | AC-5 | Documentation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-185843 -->
