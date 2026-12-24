## Goal
Refactor config_utils.py in `scripts/shared/config_utils.py`: Narrow `Any` where a concrete type exists.

## Scope
- **In-Scope**: `scripts/shared/config_utils.py`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: the sites listed in the source Issue.

## Design decisions
Sites read at HEAD. Kept unchanged: none.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/shared/config_utils.py`

### Procedure
1. Narrow `Any` where a concrete type exists.

### Method
Direct edit; refactoring only, with no behavior change.

### Details
Related requirement: REQ-001.

## Compatibility considerations
N/A: public names, signatures, and behavior are unchanged.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/shared/config_utils.py` | Unit | `uv run pytest tests -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | N/A | 2026-12-24 | 2026-12-24 | Not applied: get_typed stays Any: typed callers depend on it |
| 2 | Validate | N/A | 2026-12-24 | 2026-12-24 | Not applied: get_typed stays Any: typed callers depend on it |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-205530_r2lib001_sharedlib-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-212546_r2lib001_sharedlib-code-quality.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-212547
- **Related target files**: `scripts/shared/config_utils.py`
