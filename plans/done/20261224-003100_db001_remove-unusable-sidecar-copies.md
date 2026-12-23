## Goal
- Rotation writes one archive file per database.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- Rotation names the copies without the `.sqlite` part; restore looks for `.sqlite-wal` and the retention sweep globs `session_*.sqlite`.
- The main copy comes from the SQLite backup API and is already consistent.

## Problem
Conversation data accumulates in files nothing uses or deletes.

## Reason for Change
It is a data handling defect found during review.

## Implementation Intent
Delete the sidecar copy code instead of repairing its naming.

## Requirements
- `REQ-001`: Rotation copies no `-wal` or `-shm` files.
- `REQ-002`: The DB maintenance document says older sidecar copies need manual removal.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/rotation.py` | Modify: delete `SIDECAR_SUFFIXES`, both sidecar helpers, the session branch, unused imports, and the docstring paragraph. | The copies are named so that restore and cleanup never read them. | REQ-001; AC-1 | `_archive_sidecars`; `_sweep_rotation_archives` matches `.sqlite` only (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: delete the sidecar helper tests and turn the live-WAL flow test into a one-file assertion, keeping the archive content test. | It imports the removed helpers. | REQ-001; AC-1 | `TestSessionArchiveUnit` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: note in section 7 that older sidecar copies must be removed by hand. | Existing files on hosts are not deleted by code. | REQ-002; AC-2 | section 7 DB Rotation (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/artifact_retention.py` | Sweep patterns | REQ-002 |
| `scripts/db/recovery_restore.py` | Sidecar naming used by restore | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Rotating a session database with a live WAL leaves only the `.sqlite` copy in the archive directory.
- `AC-2` (`REQ-002`): `db_06` names the `session_<timestamp>-wal` and `-shm` files and states that no sweep removes them.

## Tests
- One-file assertion with a live WAL connection.

## Documentation Impact
`db_06` section 7 gains the cleanup note.

## Assumptions
- Restore looks for `<name>.sqlite-wal`, which rotation never produced.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/rotation.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/db/test_db_maintenance.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | not applicable |

## Design
The backup-API copy already contains committed WAL content, so the sidecar copies add nothing.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/db/rotation.py`, `tests/db/test_db_maintenance.py`)
2. **Phase 2: Documentation**
   - [ ] Bring the documents in step (REQ-002; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest tests/db/test_db_maintenance.py | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Operators rely on the sidecar copies → **Mitigation**: The backup-API copy is the verified recovery point.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024308 |  |
| 2 | Documentation | Completed | — | 20261224-024308 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004400_01_scripts_db_rotation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004400_03_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000123_db001_remove-unusable-sidecar-copies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003100
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/db/rotation.py`, `tests/db/test_db_maintenance.py`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/rotation.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/db/test_db_maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 2 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004400 -->
