## Goal
Refactor rag_pipeline_health_probe.py in `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`: Narrow `Any` where a concrete type exists.

## Scope
- **In-Scope**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: the sites listed in the source Issue.

## Design decisions
Sites read at HEAD. Kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them); `rag_pipeline_health_probe` `caller: Any` (a test stub or an HTTP client).

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`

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
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` | Unit | `uv run pytest tests/mcp_servers -q` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `call_tool` handlers, `run_http`, `make_health_response`, `parse_markdown`, `dispatch_tool` (the open Plans mcpsrv001 to mcpsrv006 already restructure them); `rag_pipeline_health_probe` `caller: Any` (a test stub or an HTTP client).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | N/A | 2026-12-24 | 2026-12-24 | Not applied: caller stays Any: it is a test stub or an HTTP client |
| 2 | Validate | N/A | 2026-12-24 | 2026-12-24 | Not applied: caller stays Any: it is a test stub or an HTTP client |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-205527_r2mcpreq001_mcpreq-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-212114_r2mcpreq001_mcpreq-code-quality.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-212116
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`
