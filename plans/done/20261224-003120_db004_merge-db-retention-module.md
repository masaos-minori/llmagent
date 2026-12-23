## Goal
- `db/retention.py` is merged into `db/maintenance.py`.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- Its production importers are `maintenance.py` and `artifact_retention.py`, which already imports from `maintenance`.

## Problem
A small module beside its main consumer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the three functions without edits.

## Requirements
- `REQ-001`: The three functions live in `db.maintenance` and `db/retention.py` is deleted.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/retention.py` | Delete: the module after its functions move. | Small module beside its consumer. | REQ-001; AC-1 | `rg 'db\.retention'` (checked in Step 2) | N/A: no test covers it | Verified |
| `scripts/db/maintenance.py` | Modify: add `retention_guard`, `delete_by_age`, and `delete_beyond_limit` with their imports and drop the `db.retention` import. | Main consumer. | REQ-001; AC-1 | `from db.retention import` line (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/artifact_retention.py` | Modify: import the delete functions from `db.maintenance`. | It already imports from that module. | REQ-001; AC-1 | `from db.maintenance import (` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/rotation.py` | Imports maintenance config | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'db\.retention' scripts tests` returns nothing, `maintenance.py` stays under 32768 bytes, and retention tests pass.

## Tests
- Existing `test_db_maintenance.py`.

## Documentation Impact
N/A: no document names `db/retention.py`.

## Assumptions
- No test patches `db.retention`.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/retention.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/db/maintenance.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/db/artifact_retention.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`maintenance.py` is about 21 KB and the moved code about 2 KB. `maintenance` does not import `artifact_retention`, so no cycle arises. The functions delete files and are moved verbatim.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/db/retention.py`, `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest  | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Behavior drift in deletion code → **Mitigation**: Move the bodies verbatim and run the retention tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024807 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004515_01_scripts_db_retention.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004515_02_scripts_db_maintenance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004515_03_scripts_db_artifact_retention.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000126_db004_merge-db-retention-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003120
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/db/retention.py`, `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/retention.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/db/artifact_retention.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004515 -->
