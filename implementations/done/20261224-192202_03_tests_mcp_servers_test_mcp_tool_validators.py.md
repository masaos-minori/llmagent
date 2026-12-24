## Goal
Modify tests of the removed validators in `tests/mcp_servers/test_mcp_tool_validators.py`: They call validators that are removed

## Scope
- **In-Scope**: `tests/mcp_servers/test_mcp_tool_validators.py`
- **Out-of-Scope**: every other file.
**Release unit**: dead-validators

## Assumptions
- The evidence recorded in the source Plan still holds: `validate_tool_args("shell_run", ...)` and `"trigger_workflow"` cases.

## Design decisions
`normalize_vector` rejects a non-sequence, an empty vector, a non-string token, and an empty token; `TriggerWorkflowRequest` and the allowlist guards validate cicd inputs. The `git_commit` and `git_push` validators stay.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/mcp_servers/test_mcp_tool_validators.py`

### Procedure
1. Delete the `shell_run` and `trigger_workflow` validator cases.
2. Add model-level rejection cases using `ShellRunRequest` and `TriggerWorkflowRequest`.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-001.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
The change narrows accepted input; command authorization is unchanged.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tests/mcp_servers/test_mcp_tool_validators.py` | Unit | `uv run pytest tests/mcp_servers/test_mcp_tool_validators.py tests/mcp_servers/shell -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
Wiring `validate_args()` into other servers; command allowlist policy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191428_mcpreq001_remove-dead-tool-validators.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191735_mcpreq001_remove-dead-tool-validators.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192202
- **Related target files**: `tests/mcp_servers/test_mcp_tool_validators.py`
