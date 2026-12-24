## Goal
Delete the unused members and parameters in `scripts/rag/pipeline.py`: Production uses only construction and `augment_run()`

## Scope
- **In-Scope**: `scripts/rag/pipeline.py`
- **Out-of-Scope**: every other file.
**Release unit**: pipeline-surface

## Assumptions
- The evidence recorded in the source Plan still holds: `def get_diagnostics`, `async def augment`, `self.last_timings`.

## Design decisions
`AugmentRunResult` already carries `text`, `fetch_result`, `timings`, `stage_results`, `diagnostics`, and `outcome`, so no behavior needs a new carrier. `resolve_rag_config(cfg)` keeps validation and defaults; a `None` cfg is no longer accepted. `refine_reranked_chunks()` loses `on_status`, which only the removed parameter fed.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/rag/pipeline.py`

### Procedure
1. Delete `augment()`, `get_diagnostics()`, every `self.last_*` field and assignment, and the four keyword parameters.
2. Construct `AugmentRefiner(cfg=self._cfg, llm=self._llm)`; keep `run()` returning the lifecycle result and `augment_run()` returning `AugmentRunResult`.
3. Call `resolve_rag_config(cfg)` and update docstrings.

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
| `scripts/rag/pipeline.py` | Unit | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline tests/integration tests/agent/test_rag_get_cfg.py -q` | No new failure |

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
- **Related target files**: `scripts/rag/pipeline.py`
