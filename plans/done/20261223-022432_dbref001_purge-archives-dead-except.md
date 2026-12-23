## Goal
- `purge_corrupt_archives` has one exception path, for `OSError`; the unreachable `sqlite3.Error` clause is gone.

## Priority
Low

## Scope
- **In-Scope**: Removing the `except sqlite3.Error` clause of `purge_corrupt_archives` in `scripts/db/maintenance.py`.
- **Out-of-Scope**: Retention logic, the `OSError` handling, and the `sqlite3.Error` handlers of `vacuum_db` and `purge_old_sessions`.
- **Dependencies**: Sibling issues dbref002, dbref003 and dbref004 also edit `scripts/db/maintenance.py`; this Plan goes first.

## Background
The clause is dead code (confirmed 2026-12-23): the `try` body only checks the cancellation event and calls two helpers that glob, stat and unlink files.

## Problem
`purge_corrupt_archives` returns `_stopped_or_error("prune", ...)` for a `sqlite3.Error` that nothing in the body can raise; the action name `prune` matches nothing else.

## Reason for Change
Dead error handling suggests a database step that does not exist.

## Implementation Intent
Delete the clause and keep the `OSError` handling.

## Requirements
- `REQ-001`: Remove the `except sqlite3.Error` clause from `purge_corrupt_archives`; `OSError` behavior in STRICT and BEST_EFFORT modes is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify: delete the trailing `except sqlite3.Error` clause of `purge_corrupt_archives`. | It is unreachable. | REQ-001 / AC-1, AC-2 | `scripts/db/maintenance.py` `purge_corrupt_archives`: `try` body calls `_stopped_result`, `_delete_corrupt_archives_by_age`, `_delete_corrupt_archives_beyond_limit` only; clause `_stopped_or_error("prune", mode, e)` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/db/test_db_maintenance.py` | Holds the `purge_corrupt_archives` tests, including the `OSError` BEST_EFFORT case (`purge_corrupt_archives_failed`). | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n 'prune"' scripts/db/maintenance.py` returns nothing, and `purge_corrupt_archives` has exactly one `except` clause, for `OSError`.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes unchanged, including the STRICT and BEST_EFFORT cases of `purge_corrupt_archives`.

## Tests
- `REQ-001`: existing `purge_corrupt_archives` tests in `tests/db/test_db_maintenance.py`; no new test, because removing an unreachable clause adds no behavior.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- `sqlite3` stays imported: `checkpoint_wal`, `vacuum_db` and `purge_old_sessions` use it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one file, no interface change. `_stopped_or_error` keeps its other callers (`vacuum_db`, `purge_old_sessions`). Fallout check: the file shrinks; no module-size baseline row is involved.

## Implementation steps
1. **Phase 1: Remove the dead clause**
   - [ ] Delete the `except sqlite3.Error` clause in `scripts/db/maintenance.py` (REQ-001).
2. **Phase 2: Verification**
   - [ ] Run the Validation plan commands for `scripts/db/maintenance.py` (REQ-001).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/maintenance.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/maintenance.py` | Static | `rg -n 'prune"' scripts/db/maintenance.py` | No match | 1 match (the clause to delete) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A caller relies on a `sqlite3.Error` result from this function (low likelihood: nothing in the body opens SQLite). → **Mitigation**: Confirmed by reading both helpers; no test raises `sqlite3.Error` through it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the sqlite3.Error clause | Completed | — | 20261223-164451 |  |
| 2 | Run the checks | Completed | — | 20261223-164451 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163130_01_scripts_db_maintenance.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004400_dbref001_purge-archives-dead-except.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022432
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/maintenance.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/db/maintenance.py` | 1, 2 | AC-1, AC-2 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163130 -->
