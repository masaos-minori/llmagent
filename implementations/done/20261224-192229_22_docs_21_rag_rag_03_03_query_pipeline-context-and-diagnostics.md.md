## Goal
Modify the affected statements in `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`: It documents `get_diagnostics()`

## Scope
- **In-Scope**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: text names a removed or moved item.

## Design decisions
`AugmentRunResult` already carries `text`, `fetch_result`, `timings`, `stage_results`, `diagnostics`, and `outcome`, so no behavior needs a new carrier. `resolve_rag_config(cfg)` keeps validation and defaults; a `None` cfg is no longer accepted. `refine_reranked_chunks()` loses `on_status`, which only the removed parameter fed.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`

### Procedure
1. Replace section 4.3 with the fields of the run result.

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
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Static | `uv run python tools/run_validation_gates.py` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
Stage behavior, ranking, ingestion, and `resolve_capacity_values()`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191433_ragref002_trim-rag-pipeline-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191930_ragref002_trim-rag-pipeline-surface.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192229
- **Related target files**: `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`
