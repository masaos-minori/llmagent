## Goal
- Build the `maintenance_op` event in one function.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Record contents, append ordering, `retention_purged`.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The envelope is written five times.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Add `maintenance_event(details: dict[str, str]) -> AuditEvent` to `events.py` (fresh `uuid4`, `time.time()`, source `maintenance`, outcome `ok`). Replace the five constructions and remove `SOURCE` and unused imports.

## Requirements
- `REQ-001`: One construction site for `maintenance_op`.
- `REQ-002`: Stored field values and `details_json` keys are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/events.py` | Modify: add `maintenance_event`. | No shared constructor. | `REQ-001`, `REQ-002` | `AuditEvent` (checked in Step 2) | `tests/audit_store/test_events.py` | Verified |
| `tests/audit_store/test_events.py` | Modify: add a test of the envelope fields. | Pins the constructor. | `REQ-001`, `REQ-002` | no such test (checked in Step 2) | itself | Verified |
| `scripts/audit_store/maintenance_backup.py` | Modify: call `maintenance_event` and drop `SOURCE`. | Inline construction. | `REQ-001`, `REQ-002` | `event_type="maintenance_op"` (checked in Step 2) | `tests/audit_store/test_maintenance_backup.py` | Verified |
| `scripts/audit_store/maintenance_export.py` | Modify: call `maintenance_event` and drop `SOURCE`. | Inline construction. | `REQ-001`, `REQ-002` | `event_type="maintenance_op"` (checked in Step 2) | `tests/audit_store/test_maintenance_export.py` | Verified |
| `scripts/audit_store/maintenance_query.py` | Modify: call `maintenance_event` and drop `SOURCE`. | Inline construction. | `REQ-001`, `REQ-002` | `event_type="maintenance_op"` (checked in Step 2) | `tests/audit_store/test_maintenance_query.py` | Verified |
| `scripts/audit_store/maintenance_resolve.py` | Modify: call `maintenance_event` and drop `SOURCE`. | Inline construction. | `REQ-001`, `REQ-002` | `event_type="maintenance_op"` (checked in Step 2) | `tests/audit_store/test_maintenance_resolve.py` | Verified |
| `scripts/audit_store/maintenance_restore.py` | Modify: call `maintenance_event` and drop `SOURCE`. | Inline construction. | `REQ-001`, `REQ-002` | `event_type="maintenance_op"` (checked in Step 2) | `tests/audit_store/test_maintenance_restore.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Record contract, unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'event_type="maintenance_op"' scripts` finds one site.
- `AC-2` (`REQ-002`): Existing record assertions pass.

## Tests
`uv run pytest tests/audit_store -q` (`REQ-001`, `REQ-002`).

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
| `scripts/audit_store/events.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_events.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_backup.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_export.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_query.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_resolve.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_restore.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Add `maintenance_event(details: dict[str, str]) -> AuditEvent` to `events.py` (fresh `uuid4`, `time.time()`, source `maintenance`, outcome `ok`). Replace the five constructions and remove `SOURCE` and unused imports.

## Implementation steps
1. **Phase 1: events.py**
   - [ ] Update `scripts/audit_store/events.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_events.py**
   - [ ] Update `tests/audit_store/test_events.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: maintenance_backup.py**
   - [ ] Update `scripts/audit_store/maintenance_backup.py` as its target row states (`REQ-001`, `REQ-002`)
4. **Phase 4: maintenance_export.py**
   - [ ] Update `scripts/audit_store/maintenance_export.py` as its target row states (`REQ-001`, `REQ-002`)
5. **Phase 5: maintenance_query.py**
   - [ ] Update `scripts/audit_store/maintenance_query.py` as its target row states (`REQ-001`, `REQ-002`)
6. **Phase 6: maintenance_resolve.py**
   - [ ] Update `scripts/audit_store/maintenance_resolve.py` as its target row states (`REQ-001`, `REQ-002`)
7. **Phase 7: maintenance_restore.py**
   - [ ] Update `scripts/audit_store/maintenance_restore.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/events.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_backup.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_export.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_query.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_resolve.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_restore.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A field value drifts. → **Mitigation**: A test pins every envelope field.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `events.py` | Completed | — | 20261225-192435 |  |
| 2 | Update `test_events.py` | Completed | — | 20261225-192435 |  |
| 3 | Update `maintenance_backup.py` | Completed | — | 20261225-192435 |  |
| 4 | Update `maintenance_export.py` | Completed | — | 20261225-192435 |  |
| 5 | Update `maintenance_query.py` | Completed | — | 20261225-192435 |  |
| 6 | Update `maintenance_resolve.py` | Completed | — | 20261225-192435 |  |
| 7 | Update `maintenance_restore.py` | Completed | — | 20261225-192435 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-192200_01_scripts_audit_store_events.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-192200_03_scripts_audit_store_maintenance_backup.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261225-192200_04_scripts_audit_store_maintenance_export.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261225-192200_05_scripts_audit_store_maintenance_query.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261225-192200_06_scripts_audit_store_maintenance_resolve.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261225-192200_07_scripts_audit_store_maintenance_restore.py.md | 7 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165432_auditmop001_build-the-maintenance-op.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-192153
- **Evidence revision**: bd7ba25ce51ef5b051d06c99c07afcb30e8aeff8
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`, `scripts/audit_store/maintenance_backup.py`, `scripts/audit_store/maintenance_export.py`, `scripts/audit_store/maintenance_query.py`, `scripts/audit_store/maintenance_resolve.py`, `scripts/audit_store/maintenance_restore.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/events.py` | 1 | AC-1 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/events.py` | 1 | AC-2 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/audit_store/test_events.py` | 2 | AC-1 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/audit_store/test_events.py` | 2 | AC-2 | `tests/audit_store/test_events.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_backup.py` | 3 | AC-1 | `tests/audit_store/test_maintenance_backup.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_backup.py` | 3 | AC-2 | `tests/audit_store/test_maintenance_backup.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_export.py` | 4 | AC-1 | `tests/audit_store/test_maintenance_export.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_export.py` | 4 | AC-2 | `tests/audit_store/test_maintenance_export.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_query.py` | 5 | AC-1 | `tests/audit_store/test_maintenance_query.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_query.py` | 5 | AC-2 | `tests/audit_store/test_maintenance_query.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_resolve.py` | 6 | AC-1 | `tests/audit_store/test_maintenance_resolve.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_resolve.py` | 6 | AC-2 | `tests/audit_store/test_maintenance_resolve.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_restore.py` | 7 | AC-1 | `tests/audit_store/test_maintenance_restore.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_restore.py` | 7 | AC-2 | `tests/audit_store/test_maintenance_restore.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-192200 -->
