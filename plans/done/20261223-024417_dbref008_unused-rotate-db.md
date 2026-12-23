## Goal
- The uncalled function `rotation.rotate_db` no longer exists and `db_06` no longer lists it.

## Priority
Low

## Scope
- **In-Scope**: Deleting `rotate_db` from `scripts/db/rotation.py` and its clause in `db_06`.
- **Out-of-Scope**: `rotate_all_dbs`, `rotate_session_db`, `rotate_workflow_db`, archive naming and retention.
- **Dependencies**: Runs after the dbref009 Plan, which removes the package re-export, and after the dbref004 Plan, which renames helpers in the same module.
  - **Depends on**: plans/20261223-024349_dbref009_db-package-facade.md | phase all | it removes the `rotate_db` re-export from `scripts/db/__init__.py`, so this Plan does not edit that file
  - **Depends on**: plans/20261223-022631_dbref004_private-helper-cross-imports.md | phase all | both edit `scripts/db/rotation.py` and `db_06`

## Background
`rotate_db` archives rag and session only. No production or test code calls it, and the operator procedures use `rotate_all_dbs()`.

## Problem
An untested rotation entry point duplicates two steps of `rotate_all_dbs` and can break unnoticed.

## Reason for Change
An unused entry point adds maintenance cost without behavior.

## Implementation Intent
Delete the function and the document clause that lists it.

## Requirements
- `REQ-001`: Delete `rotate_db`; the other rotation functions are unchanged.
- `REQ-002`: `db_06` no longer mentions `rotate_db`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/rotation.py` | Modify: delete the function `rotate_db`. | No caller. | REQ-001 / AC-1, AC-2 | `def rotate_db(` returns the rag and session archive paths; `rg -nw rotate_db` finds only the definition, the package re-export and `db_06` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: delete the `rotate_db()` clause from the rotation paragraph of section 7. | It would name a removed function. | REQ-002 / AC-1 | The sentence starting `db/rotation.py` archives databases ends with the clause `rotate_db()` for rag and session only (checked in Step 2) | N/A: documentation; AC-1 | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/__init__.py` | Re-exports `rotate_db` today; the dbref009 Plan removes it. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -nw rotate_db scripts tests deploy tools docs init.d` returns nothing.
- `AC-2` (REQ-001): `uv run pytest tests/db` passes, and `mypy` and `lint-imports` pass.

## Tests
- `REQ-001`: existing rotation tests; no new test for a deletion.

## Documentation Impact
`db_06` section 7: remove the `rotate_db()` clause (REQ-002). Selected through `docs/00_index.md` DB references.

## Assumptions
- The two ordering dependencies land first, so no re-export of `rotate_db` remains when this Plan is implemented.
- Overlap judgment: the dbref004 Plan targets `scripts/db/rotation.py` and `db_06`, so it is a sequencing dependency; the dbref011 Plan targets another section of `db_06` and is compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/rotation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: one function and one document clause; the function is uncalled and belongs to no `__all__` once the dbref009 Plan lands. Consumer scan (`rg -nw`, checked in Step 2): the definition, the re-export (dbref009 Plan) and `db_06`; older Plans mention it only as history.

## Implementation steps
1. **Phase 1: Delete the function**
   - [ ] Delete `rotate_db` from `scripts/db/rotation.py` (REQ-001).
2. **Phase 2: Update the document**
   - [ ] Delete the `rotate_db()` clause in `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and repair the sentence (REQ-002).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/db/rotation.py` (REQ-001).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/rotation.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/rotation.py` | Static | AC-1 `rg` | No match | 3 matching files (definition, re-export, db_06) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 751 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: An operator runs `rotate_db` by hand. → **Mitigation**: The documented procedures use `rotate_all_dbs()`, which archives a superset.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete rotate_db | Completed | — | 20261223-170341 |  |
| 2 | Edit db_06 | Completed | — | 20261223-170341 |  |
| 3 | Run the checks | Completed | — | 20261223-170341 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-164129_01_scripts_db_rotation.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261223-164129_02_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004407_dbref008_unused-rotate-db.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024417
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/db/rotation.py`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `scripts/db/rotation.py` | 1, 3 | AC-1, AC-2 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-002 | Issue Documentation Impact | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 2 | AC-1 | AC-1 `rg` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-164129 -->
