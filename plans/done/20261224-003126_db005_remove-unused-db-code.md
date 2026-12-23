## Goal
- Two database helper methods with only test callers are removed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: `scripts/db/recovery_verification.py` and every other file.
- **Dependencies**: Apply in any order with db003.

## Background
- `SQLiteHelper.begin_exclusive` and `WriteGate.close_now` have no production caller.
- The missing-verifier branch for `_MANDATORY_LOGICAL_TARGETS` cannot run with the current table, but it is a deliberate fail-closed guard of recovery, pinned by `test_unknown_mandatory_target_fails_closed` and stated in `db_07`; it stays.

## Problem
Unused surface.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete `begin_exclusive` and `close_now` and adapt the tests; keep the fail-closed missing-verifier branch.

## Requirements
- `REQ-001`: `SQLiteHelper.begin_exclusive` and `WriteGate.close_now` are removed.
- `REQ-002`: The helper document describes only `begin_immediate`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify: delete `begin_exclusive`. | No production caller. | REQ-001; AC-1 | `rg begin_exclusive` (checked in Step 2) | `tests/db/test_sqlite_helper.py` | Verified |
| `scripts/db/write_gate.py` | Modify: delete `close_now`. | No production caller. | REQ-001; AC-1 | `rg close_now` (checked in Step 2) | `tests/db/test_write_gate.py` | Verified |
| `tests/db/test_sqlite_helper.py` | Modify: delete `TestBeginExclusiveRollback` and the exclusive refusal case, porting any uncovered rollback assertion to `begin_immediate`, and close the gate with two `close` calls. | Both methods are removed. | REQ-001; AC-1 | `TestBeginExclusiveRollback` (checked in Step 2) | `tests/db/test_sqlite_helper.py` | Verified |
| `tests/db/test_write_gate.py` | Modify: delete the `close_now` and exclusive cases and close the gate through a local two-step helper. | Both methods are removed. | REQ-001; AC-1 | `gate.close_now()` (checked in Step 2) | `tests/db/test_write_gate.py` | Verified |
| `tests/db/test_helper_thread_safety.py` | Modify: close the gate with two `close` calls. | `close_now` is removed. | REQ-001; AC-1 | `gate.close_now()` (checked in Step 2) | `tests/db/test_helper_thread_safety.py` | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: remove `begin_exclusive` from the transaction paragraph. | The method is removed. | REQ-002; AC-2 | `begin_exclusive()` paragraph (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/recovery_verification.py` | The retained guard | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'begin_exclusive|close_now' scripts` returns nothing and the DB tests pass.
- `AC-2` (`REQ-002`): `db_01` names no removed method.

## Tests
- Existing write-gate and helper tests.

## Documentation Impact
`db_01` transaction paragraph.

## Assumptions
- Keeping the fail-closed branch is the recommended option.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/write_gate.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_sqlite_helper.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_write_gate.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_helper_thread_safety.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`close()` called twice moves an open gate to closed, which is what `close_now` did. `_MANDATORY_LOGICAL_TARGETS` stays: it is a fail-closed guard of a destructive recovery flow, pinned by `test_unknown_mandatory_target_fails_closed` and stated in `db_07`.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/db/helper.py`, `scripts/db/write_gate.py`, `tests/db/test_sqlite_helper.py`, `tests/db/test_write_gate.py`, `tests/db/test_helper_thread_safety.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`)

### Release units
**Unit**: change | **Phases**: 1,2 | **Reason**: the documents would name removed or moved code if the phases landed separately

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/db/test_helper_thread_safety.py tests/db/test_sqlite_helper.py tests/db/test_write_gate.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Losing rollback coverage with the deleted class → **Mitigation**: Keep equivalent `begin_immediate` cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024824 |  |
| 2 | Documentation | Completed | — | 20261224-024824 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004519_01_scripts_db_helper.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004519_02_scripts_db_write_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004519_05_tests_db_test_helper_thread_safety.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004519_06_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000127_db005_remove-unused-db-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003126
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/db/helper.py`, `scripts/db/write_gate.py`, `tests/db/test_sqlite_helper.py`, `tests/db/test_write_gate.py`, `tests/db/test_helper_thread_safety.py`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/helper.py` | 1 | AC-1 | `tests/db/test_sqlite_helper.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/write_gate.py` | 1 | AC-1 | `tests/db/test_write_gate.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_sqlite_helper.py` | 1 | AC-1 | `tests/db/test_sqlite_helper.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_write_gate.py` | 1 | AC-1 | `tests/db/test_write_gate.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_helper_thread_safety.py` | 1 | AC-1 | `tests/db/test_helper_thread_safety.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004519 -->
