## Goal
- Give the three artifact sweeps one age-then-count routine.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `purge_corrupt_archives`, `_sweep_stale_work_files`.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The sequence is repeated three times.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Add `_sweep_age_then_count(candidates, *, max_age_days, age_key, max_files, files_key, min_keep, delete, noun, label)`; the three `_sweep_*` keep their names and candidate factories and pass `Path.unlink` or `shutil.rmtree`.

## Requirements
- `REQ-001`: `delete_by_age` and `delete_beyond_limit` have one call site each in the module.
- `REQ-002`: `min_keep`, name guard, error keys, counts and log text are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/artifact_retention.py` | Modify: add the shared routine and remove the two wrappers. | Repeated sequence. | `REQ-001`, `REQ-002` | `_sweep_rotation_archives`, `_sweep_drill_artifacts`, `_sweep_quarantine_dirs` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: repoint the two patch strings and add a log-text test. | Patches the removed wrapper. | `REQ-001`, `REQ-002` | `db.artifact_retention._unlink_candidate` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/maintenance.py` | `delete_by_age`, `delete_beyond_limit`. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): One call site each.
- `AC-2` (`REQ-002`): Sweep tests pass, including a log-text test written first.

## Tests
`uv run pytest tests/db -q` (`REQ-001`, `REQ-002`).

## Documentation Impact
N/A: no document states the changed internals.

## Assumptions
- Behavior and performance are preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/artifact_retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Add `_sweep_age_then_count(candidates, *, max_age_days, age_key, max_files, files_key, min_keep, delete, noun, label)`; the three `_sweep_*` keep their names and candidate factories and pass `Path.unlink` or `shutil.rmtree`.

## Implementation steps
1. **Phase 1: artifact_retention.py**
   - [ ] Update `scripts/db/artifact_retention.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_db_maintenance.py**
   - [ ] Update `tests/db/test_db_maintenance.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/artifact_retention.py` | Unit | `uv run pytest tests/db -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: Log text or `min_keep` drifts. → **Mitigation**: The log-text test is run against the old code first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `artifact_retention.py` | Completed | — | 20261225-193008 |  |
| 2 | Update `test_db_maintenance.py` | Completed | — | 20261225-193008 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-192916_01_scripts_db_artifact_retention.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165433_dbsweep001_share-the-age-then.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-192909
- **Evidence revision**: e0d8d240c61e4549990078e073b697a2ea46063c
- **Related target files**: `scripts/db/artifact_retention.py`, `tests/db/test_db_maintenance.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/db/artifact_retention.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/db/artifact_retention.py` | 1 | AC-2 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/db/test_db_maintenance.py` | 2 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/db/test_db_maintenance.py` | 2 | AC-2 | `tests/db/test_db_maintenance.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-192916 -->
