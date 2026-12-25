## Goal
- State each DB retention default once, on `DbMaintenanceConfig`.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `config/agent.toml`, the projection classes, `SQLiteHelper.checkpoint`'s own default.
- **Dependencies**: N/A: none (after dbsweep001, which edits `artifact_retention.py`)

## Background
See the source Issue.

## Problem
Defaults are written up to three times.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
`from_mapping` passes `cls.<field>` as each default; the three projection classes take `DbMaintenanceConfig.<field>` as their field defaults.

## Requirements
- `REQ-001`: Each default value is written once in `scripts/db/`.
- `REQ-002`: No default value changes and no-argument constructors keep working.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify: reference the field defaults in `from_mapping` and both projections. | Repeated literals. | `REQ-001`, `REQ-002` | `from_mapping`, `RetentionConfig`, `CorruptArchiveRetentionConfig` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/artifact_retention.py` | Modify: reference the field defaults in `ArtifactRetentionConfig`. | Repeated literals. | `REQ-001`, `REQ-002` | `ArtifactRetentionConfig` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: add a test pinning all default values. | Values are unpinned as a set. | `REQ-001`, `REQ-002` | no such test (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | Own checkpoint default, not modified. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): No repeated literal remains.
- `AC-2` (`REQ-002`): `tests/db` passes, including a default-equality test.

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
| `scripts/db/maintenance.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/db/artifact_retention.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
`from_mapping` passes `cls.<field>` as each default; the three projection classes take `DbMaintenanceConfig.<field>` as their field defaults.

## Implementation steps
1. **Phase 1: maintenance.py**
   - [ ] Update `scripts/db/maintenance.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: artifact_retention.py**
   - [ ] Update `scripts/db/artifact_retention.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: test_db_maintenance.py**
   - [ ] Update `tests/db/test_db_maintenance.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/maintenance.py` | Unit | `uv run pytest tests/db -q` | pass | Passing before the change (run in Step 2) |
| `scripts/db/artifact_retention.py` | Unit | `uv run pytest tests/db -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A default points at the wrong field. → **Mitigation**: A test pins every value and is run against the old code first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `maintenance.py` | Completed | — | 20261225-193121 |  |
| 2 | Update `artifact_retention.py` | Completed | — | 20261225-193121 |  |
| 3 | Update `test_db_maintenance.py` | Completed | — | 20261225-193121 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-193036_01_scripts_db_maintenance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-193036_02_scripts_db_artifact_retention.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-193036_03_tests_db_test_db_maintenance.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165433_dbdefault001_state-each-db-retention.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-193029
- **Evidence revision**: 1adb297c7ee4ba167e9e1dbd522b0d6d3ac7e6c1
- **Related target files**: `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`, `tests/db/test_db_maintenance.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/db/maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/db/maintenance.py` | 1 | AC-2 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/db/artifact_retention.py` | 2 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/db/artifact_retention.py` | 2 | AC-2 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/db/test_db_maintenance.py` | 3 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/db/test_db_maintenance.py` | 3 | AC-2 | `tests/db/test_db_maintenance.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-193036 -->
