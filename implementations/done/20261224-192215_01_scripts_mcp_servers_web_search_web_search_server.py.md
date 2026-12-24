## Goal
Modify `_classify_dispatch_error()` and its caller in `scripts/mcp_servers/web_search/web_search_server.py`: The fallback serves no production caller

## Scope
- **In-Scope**: `scripts/mcp_servers/web_search/web_search_server.py`
- **Out-of-Scope**: every other file.
**Release unit**: classifier-signature

## Assumptions
- The evidence recorded in the source Plan still holds: `def _classify_dispatch_error(output: str, error_type: str | None)`.

## Design decisions
Every error `DispatchResult` in `dispatch.py` and `dedup_gate.py` sets `error_type`; `mcpsrv001` later edits the same module and re-reads it.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/mcp_servers/web_search/web_search_server.py`

### Procedure
1. Change the signature to `_classify_dispatch_error(error_type: str | None)`, remove the prefix branches, and trim the docstring.
2. Call it with `r.error_type`, and reword the nearby comment that relies on the prefix fallback.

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
| `scripts/mcp_servers/web_search/web_search_server.py` | Unit | `uv run pytest tests/mcp_servers/web_search -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
The audit emission structure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191429_mcpreq002_remove-search-error-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191736_mcpreq002_remove-search-error-fallback.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192215
- **Related target files**: `scripts/mcp_servers/web_search/web_search_server.py`
