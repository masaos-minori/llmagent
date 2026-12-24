## Goal
Refactor http_lifecycle_stderr_log_manager.py in `scripts/agent/http_lifecycle_stderr_log_manager.py`: Use `pathlib` for directory, size, open, remove, and listing operations. Chain the `OSError` cause.

## Scope
- **In-Scope**: `scripts/agent/http_lifecycle_stderr_log_manager.py`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: the sites listed in the source Issue.

## Design decisions
Sites read at HEAD. Kept unchanged: `_build_model(**fields: Any)` (arbitrary model fields); `client_kwargs: Any` (passed through to httpx); `validate_section_fields(section: Any)` (validators accept different section types).

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/agent/http_lifecycle_stderr_log_manager.py`

### Procedure
1. Use `pathlib` for directory, size, open, remove, and listing operations.
2. Chain the `OSError` cause.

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
| `scripts/agent/http_lifecycle_stderr_log_manager.py` | Unit | `uv run pytest tests/agent -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `_build_model(**fields: Any)` (arbitrary model fields); `client_kwargs: Any` (passed through to httpx); `validate_section_fields(section: Any)` (validators accept different section types).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-205518_r2start001_startup-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-205547_r2start001_startup-code-quality.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-205549
- **Related target files**: `scripts/agent/http_lifecycle_stderr_log_manager.py`
