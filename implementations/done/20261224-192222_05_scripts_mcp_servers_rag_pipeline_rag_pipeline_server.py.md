## Goal
Delete the `dispatch()` override in `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`: No production caller

## Scope
- **In-Scope**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
- **Out-of-Scope**: every other file.
**Release unit**: dispatch-removal

## Assumptions
- The evidence recorded in the source Plan still holds: `async def dispatch(` delegates to a module-level helper.

## Design decisions
`rg -n '\.dispatch\(' scripts` matches only the agent command registry. Test stub classes that define `dispatch` become unused extra methods and are removed where they exist only for that contract.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`

### Procedure
1. Remove the `dispatch()` method from the server class.
2. Remove imports left unused; keep the module-level dispatch helper that `call_tool` uses.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-001.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` | Unit | `uv run pytest tests/mcp_servers tests/integration -q` | No new failure |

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
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
