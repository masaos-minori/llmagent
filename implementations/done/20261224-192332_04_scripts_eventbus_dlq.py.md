## Goal
Modify the two record sites in `scripts/eventbus/dlq.py`: They duplicate the unused builder

## Scope
- **In-Scope**: `scripts/eventbus/dlq.py`
- **Out-of-Scope**: every other file.
**Release unit**: eventbus-dead-code

## Assumptions
- The evidence recorded in the source Plan still holds: `def _build_dlq_record(` and two `DlqEventRecord(` calls that pass `dlq_at=row["dlq_at"]`.

## Design decisions
Shutdown decides connection closing without the counter: no production code reads `_active_db_users`.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/eventbus/dlq.py`

### Procedure
1. Rename the builder parameter `now` to `dlq_at` and call `_build_dlq_record(row, row["dlq_at"], failure_count)` from the reconcile and rebuild paths.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-002.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/eventbus/dlq.py` | Unit | `uv run pytest tests/eventbus tests/deploy/test_setup_services_eventbus.py -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`reset_window_state()`, the three test-read accessors, and delivery, retention, and authorization behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191435_ebref001_remove-dead-eventbus-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191934_ebref001_remove-dead-eventbus-code.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192332
- **Related target files**: `scripts/eventbus/dlq.py`
