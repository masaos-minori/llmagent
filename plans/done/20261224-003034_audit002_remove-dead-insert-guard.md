## Goal
- The unused insert-only guard is removed and the docstring names the real enforcement.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `ensure_insert_only` and `assert_insert_only_script` have no production caller; the enforcement is the authorizer in `store.py`.

## Problem
Documentation in code names the wrong enforcement point.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the guard functions and constant; `store._authorizer` remains the enforcement.

## Requirements
- `REQ-001`: `ensure_insert_only`, `assert_insert_only_script`, and `_ALLOWED_STATEMENT_PREFIXES` are removed.
- `REQ-002`: The `ddl.py` docstring names `store._authorizer` as the append-only enforcement.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/ddl.py` | Modify: delete the two guard functions and their constant and rewrite the docstring to name `store._authorizer`. | Only tests call the guard. | REQ-001, REQ-002; AC-1, AC-2 | `rg 'ensure_insert_only/assert_insert_only_script'` (checked in Step 2) | `tests/audit_store/test_ddl.py`, `tests/audit_store/test_store.py` | Verified |
| `tests/audit_store/test_ddl.py` | Modify: delete `TestInsertOnlyGuard` and the guard mention in the module docstring. | It tests removed functions. | REQ-001; AC-1 | `TestInsertOnlyGuard` (checked in Step 2) | `tests/audit_store/test_ddl.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/audit_store/store.py` | Holds `_authorizer` | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'insert_only|_ALLOWED_STATEMENT_PREFIXES' scripts tests` returns nothing and the store append-only tests pass.
- `AC-2` (`REQ-002`): The docstring mentions no code guard in `ddl.py`.

## Tests
- Existing `test_ddl.py` and `test_store.py`.

## Documentation Impact
N/A: no document names the guard.

## Assumptions
- `test_store.py` covers the authorizer.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/audit_store/ddl.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/audit_store/test_ddl.py` | Modify | Low | N/A | N/A | rsynced |

## Design
Pure deletion. `AUDIT_CANONICAL_DDL` and `AUDIT_USER_VERSION` are unchanged, so no schema fingerprint moves.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001, REQ-002; `scripts/audit_store/ddl.py`, `tests/audit_store/test_ddl.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/audit_store/test_ddl.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A reader loses the only test of statement refusal → **Mitigation**: Confirm the authorizer refusal tests in `test_store.py` still pass.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-022129 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004259_01_scripts_audit_store_ddl.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-235644_audit002_remove-dead-insert-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003034
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/audit_store/ddl.py`, `tests/audit_store/test_ddl.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/audit_store/ddl.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_ddl.py`, `tests/audit_store/test_store.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/audit_store/ddl.py` | 1 | AC-1, AC-2 | `tests/audit_store/test_ddl.py`, `tests/audit_store/test_store.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/audit_store/test_ddl.py` | 1 | AC-1 | `tests/audit_store/test_ddl.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004259 -->
