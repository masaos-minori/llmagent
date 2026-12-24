## Goal
Modify the affected statements in `docs/24_eventbus/eventbus_08_reference_api.md`: It lists removed functions

## Scope
- **In-Scope**: `docs/24_eventbus/eventbus_08_reference_api.md`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: text names a removed or moved item.

## Design decisions
Shutdown decides connection closing without the counter: no production code reads `_active_db_users`.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
1. Delete the rows for the removed functions and update the sweep signature.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-003.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `docs/24_eventbus/eventbus_08_reference_api.md` | Static | `uv run python tools/run_validation_gates.py` | No new failure |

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
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
