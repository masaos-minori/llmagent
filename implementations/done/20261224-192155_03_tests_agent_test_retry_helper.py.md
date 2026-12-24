## Goal
Modify tests of the removed option in `tests/agent/test_retry_helper.py`: They pass the removed parameter or expect an immediate first call

## Scope
- **In-Scope**: `tests/agent/test_retry_helper.py`
- **Out-of-Scope**: every other file.
**Release unit**: retry-option

## Assumptions
- The evidence recorded in the source Plan still holds: The delayed-path cases pass `skip_first_attempt=True`.

## Design decisions
`rg -n 'retry_once_with_delay' scripts tests` lists the helper, two call sites, and two test files; `test_startup_mcp_lifecycle.py` only spies on the call and passes no option.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/agent/test_retry_helper.py`

### Procedure
1. Remove `skip_first_attempt=True` from the delayed-path tests and keep them.
2. Delete tests that assert an immediate first call; keep one test per delay, shutdown, masking, and type-preservation behavior.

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
| `tests/agent/test_retry_helper.py` | Unit | `uv run pytest tests/agent/test_retry_helper.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`interruptible_sleep`, health checking, and startup policy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191426_agentshared001_remove-unused-retry-attempt.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191731_agentshared001_remove-unused-retry-attempt.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192155
- **Related target files**: `tests/agent/test_retry_helper.py`
