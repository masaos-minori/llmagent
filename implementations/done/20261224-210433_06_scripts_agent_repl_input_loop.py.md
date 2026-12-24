## Goal
Refactor repl_input_loop.py in `scripts/agent/repl_input_loop.py`: Extract the per-line processing from `_repl_loop`. Use `contextlib.suppress`; return the `/exit` comparison directly.

## Scope
- **In-Scope**: `scripts/agent/repl_input_loop.py`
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
`scripts/agent/repl_input_loop.py`

### Procedure
1. Extract the per-line processing from `_repl_loop`.
2. Use `contextlib.suppress`; return the `/exit` comparison directly.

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
| `scripts/agent/repl_input_loop.py` | Unit | `uv run pytest tests/agent -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: none.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-205519_r2repl001_repl-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-210432_r2repl001_repl-code-quality.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-210433
- **Related target files**: `scripts/agent/repl_input_loop.py`
