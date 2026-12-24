## Goal
Modify the classifier tests in `tests/mcp_servers/web_search/test_web_search_audit.py`: They pin the removed prefix fallback

## Scope
- **In-Scope**: `tests/mcp_servers/web_search/test_web_search_audit.py`
- **Out-of-Scope**: every other file.
**Release unit**: classifier-signature

## Assumptions
- The evidence recorded in the source Plan still holds: calls `_classify_dispatch_error("Unknown tool: not_real", None)`.

## Design decisions
Every error `DispatchResult` in `dispatch.py` and `dedup_gate.py` sets `error_type`; `mcpsrv001` later edits the same module and re-reads it.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`tests/mcp_servers/web_search/test_web_search_audit.py`

### Procedure
1. Rewrite the classifier cases to pass only `error_type` and expect `dispatch_error` when it is `None`.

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
| `tests/mcp_servers/web_search/test_web_search_audit.py` | Unit | `uv run pytest tests/mcp_servers/web_search -q` | No new failure |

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
- **Related target files**: `tests/mcp_servers/web_search/test_web_search_audit.py`
