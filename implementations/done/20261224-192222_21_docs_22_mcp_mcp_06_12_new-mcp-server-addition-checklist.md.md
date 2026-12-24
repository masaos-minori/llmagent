## Goal
Modify the checklist item in `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`: It names `dispatch()`

## Scope
- **In-Scope**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: `override `dispatch()``.

## Design decisions
`rg -n '\.dispatch\(' scripts` matches only the agent command registry. Test stub classes that define `dispatch` become unused extra methods and are removed where they exist only for that contract.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Procedure
1. Replace with inheriting `MCPServer` and providing the module-level dispatch used by `call_tool`.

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
| `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` | Static | `uv run python tools/run_validation_gates.py` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`dispatch_tool()`, the dedup gate, and the `call_tool` handlers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191431_mcpreq004_remove-unused-server-dispatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191739_mcpreq004_remove-unused-server-dispatch.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192222
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
