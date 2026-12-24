## Goal
Modify tests of removed or moved names in `tests/eventbus/test_eventbus_db_migration.py`: It imports from `eventbus.schema`

## Scope
- **In-Scope**: `tests/eventbus/test_eventbus_db_migration.py`
- **Out-of-Scope**: every other file.
**Release unit**: schema-merge

## Assumptions
- The evidence recorded in the source Plan still holds: imports or calls a removed or moved name.

## Design decisions
`db_tools.py` already belongs to the same package and layer, so importing the path from `db_conn` adds no new layer edge.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/eventbus/test_eventbus_db_migration.py`

### Procedure
1. Import from `eventbus.db_conn` and update the module docstring.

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
| `tests/eventbus/test_eventbus_db_migration.py` | Unit | `uv run pytest tests/eventbus tests/db/test_create_schema.py -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`schema.sql`, the fingerprint check, `_constants.py`, and `json_utils.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191436_ebref002_merge-eventbus-schema-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191936_ebref002_merge-eventbus-schema-module.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192340
- **Related target files**: `tests/eventbus/test_eventbus_db_migration.py`
