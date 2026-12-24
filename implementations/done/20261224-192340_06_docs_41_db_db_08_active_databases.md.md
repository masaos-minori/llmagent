## Goal
Modify the affected statements in `docs/41_db/db_08_active_databases.md`: It names `schema.py`

## Scope
- **In-Scope**: `docs/41_db/db_08_active_databases.md`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: text names a removed or moved item.

## Design decisions
`db_tools.py` already belongs to the same package and layer, so importing the path from `db_conn` adds no new layer edge.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
1. State that `db_conn.py` applies the PRAGMAs.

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
| `docs/41_db/db_08_active_databases.md` | Static | `uv run python tools/run_validation_gates.py` | No new failure |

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
- **Related target files**: `docs/41_db/db_08_active_databases.md`
