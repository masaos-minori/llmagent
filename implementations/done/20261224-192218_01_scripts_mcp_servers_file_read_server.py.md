## Goal
Delete the `/list_allowed_directories` route in `scripts/mcp_servers/file/read_server.py`: No caller and it discloses paths

## Scope
- **In-Scope**: `scripts/mcp_servers/file/read_server.py`
- **Out-of-Scope**: every other file.
**Release unit**: route-removal

## Assumptions
- The evidence recorded in the source Plan still holds: `@app.get("/list_allowed_directories")` and its module docstring line.

## Design decisions
The self-test in `test_route_inventory.py` adds its own `/v1/list_allowed_directories` to a scratch app; only its name is incidental and it stays valid.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/mcp_servers/file/read_server.py`

### Procedure
1. Remove the route function, its docstring line, and any import left unused.

### Method
Direct edit; removal or move only, with no new behavior.

### Details
Related requirement: REQ-001.

## Compatibility considerations
N/A: no supported external caller of the removed or moved names exists.

## Security considerations
Removes an endpoint that disclosed filesystem paths.

## Rollback considerations
Revert the commit that carries this change.

## Validation plan
| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `scripts/mcp_servers/file/read_server.py` | Unit | `uv run pytest tests/mcp_servers/test_route_inventory.py tests/mcp_servers/file -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
Other routes and the `allowed_dirs` configuration.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191430_mcpreq003_remove-allowed-directories-route.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191738_mcpreq003_remove-allowed-directories-route.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192218
- **Related target files**: `scripts/mcp_servers/file/read_server.py`
