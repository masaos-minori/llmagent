## Goal
- Name the authorizer action codes with `sqlite3` constants in both audit authorizers, with identical decisions.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Schema, grants, pragmas, connection lifecycle, and any stricter decision.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Hand-written action numbers carry wrong names and comments.

## Reason for Change
Behavior-preserving refactoring requested by the owner.

## Implementation Intent
Replace the numbers with `sqlite3.SQLITE_*`. Runtime: keep the deny set (codes 1-16 and 26), then the transaction-verb table rule, then `UPDATE`/`TRANSACTION` limited to `audit_stream_heads`, `INSERT` on two tables, and `SELECT`/`READ`/`FUNCTION`/`PRAGMA`. Maintenance: key the grant map and pass-through set by the same constants and drop the `AUTH_*` names.

## Requirements
- `REQ-001`: No numeric action code or wrongly named constant remains in either module.
- `REQ-002`: Every (action code, table argument) decision is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/audit_store/store.py` | Modify: express `_authorizer` with `sqlite3` constants and correct comments. | Names and comments describe other actions. | `REQ-001`, `REQ-002` | `_AUTH_DELETE = 8`, `_authorizer` (checked in Step 2) | `tests/audit_store/test_store.py` | Verified |
| `tests/audit_store/test_store.py` | Modify: add the runtime decision-table test. | No test pins every decision. | `REQ-001`, `REQ-002` | `TestAuthorizer` (checked in Step 2) | itself | Verified |
| `scripts/audit_store/maintenance_store.py` | Modify: key `MAINTENANCE_GRANTS` and `PASSTHROUGH_CODES` by `sqlite3` constants. | Mislabelled codes and a false offset comment. | `REQ-001`, `REQ-002` | `AUTH_STATEMENT_START = 21` (checked in Step 2) | `tests/audit_store/test_maintenance_store.py` | Verified |
| `tests/audit_store/test_maintenance_store.py` | Modify: add the decision-table test and replace the constant tests. | Tests read the removed constants. | `REQ-001`, `REQ-002` | `test_codes_that_agree_with_the_runtime_module` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_10_audit_store.md` | Documented denials, unchanged. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Both modules name actions only through `sqlite3.SQLITE_*`.
- `AC-2` (`REQ-002`): A decision-table test written against the old code passes unchanged.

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
| `scripts/audit_store/store.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_store.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/audit_store/maintenance_store.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/audit_store/test_maintenance_store.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Replace the numbers with `sqlite3.SQLITE_*`. Runtime: keep the deny set (codes 1-16 and 26), then the transaction-verb table rule, then `UPDATE`/`TRANSACTION` limited to `audit_stream_heads`, `INSERT` on two tables, and `SELECT`/`READ`/`FUNCTION`/`PRAGMA`. Maintenance: key the grant map and pass-through set by the same constants and drop the `AUTH_*` names.

## Implementation steps
1. **Phase 1: store.py**
   - [ ] Update `scripts/audit_store/store.py` as its target row states (`REQ-001`, `REQ-002`)
2. **Phase 2: test_store.py**
   - [ ] Update `tests/audit_store/test_store.py` as its target row states (`REQ-001`, `REQ-002`)
3. **Phase 3: maintenance_store.py**
   - [ ] Update `scripts/audit_store/maintenance_store.py` as its target row states (`REQ-001`, `REQ-002`)
4. **Phase 4: test_maintenance_store.py**
   - [ ] Update `tests/audit_store/test_maintenance_store.py` as its target row states (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/audit_store/store.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |
| `scripts/audit_store/maintenance_store.py` | Unit | `uv run pytest tests/audit_store -q` | pass | Passing before the change (run in Step 2) |

## Risks
- **Risk**: A decision changes on the append-only boundary. → **Mitigation**: The decision table covers codes 0-33 against every table argument and is run against the old code first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update `store.py` | Completed | — | 20261225-192132 |  |
| 2 | Update `test_store.py` | Completed | — | 20261225-192132 |  |
| 3 | Update `maintenance_store.py` | Completed | — | 20261225-192132 |  |
| 4 | Update `test_maintenance_store.py` | Completed | — | 20261225-192132 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-191918_01_scripts_audit_store_store.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-191918_03_scripts_audit_store_maintenance_store.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165432_auditauthz001_name-the-audit-store.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-191911
- **Evidence revision**: bb657c0f3912a38661b5b26fb2df34fcbed0512f
- **Related target files**: `scripts/audit_store/store.py`, `tests/audit_store/test_store.py`, `scripts/audit_store/maintenance_store.py`, `tests/audit_store/test_maintenance_store.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/store.py` | 1 | AC-1 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/store.py` | 1 | AC-2 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/audit_store/test_store.py` | 2 | AC-1 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/audit_store/test_store.py` | 2 | AC-2 | `tests/audit_store/test_store.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_store.py` | 3 | AC-1 | `tests/audit_store/test_maintenance_store.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `scripts/audit_store/maintenance_store.py` | 3 | AC-2 | `tests/audit_store/test_maintenance_store.py` | Explicit in issue |
| REQ-001 | Issue Required Changes / Constraints | `tests/audit_store/test_maintenance_store.py` | 4 | AC-1 | `tests/audit_store/test_maintenance_store.py` | Explicit in issue |
| REQ-002 | Issue Required Changes / Constraints | `tests/audit_store/test_maintenance_store.py` | 4 | AC-2 | `tests/audit_store/test_maintenance_store.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-191918 -->
