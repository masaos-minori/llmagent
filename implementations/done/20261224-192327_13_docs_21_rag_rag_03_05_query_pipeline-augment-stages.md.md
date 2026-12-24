## Goal
Modify the affected statements in `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`: It cites `stages/augment.py`

## Scope
- **In-Scope**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
- **Out-of-Scope**: every other file.
**Release unit**: N/A

## Assumptions
- The evidence recorded in the source Plan still holds: text names a removed or moved item.

## Design decisions
Each module has one production importer (ADR-019 merge case). The merged file stays well under the size gate. The fusion log record moves to the `rag.stage_lifecycle` logger.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`

### Procedure
1. Cite `scripts/rag/stage_lifecycle.py`.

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
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Static | `uv run python tools/run_validation_gates.py` | No new failure |

## Completion criteria
- The procedure steps are applied and the validation command passes.

## Out of Scope
`search.py`, `rerank.py`, and modules with several importers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Apply the change | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Validate | Completed | 2026-12-24 | 2026-12-24 | |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Source issue**: issues/20261224-191434_ragref003_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-191932_ragref003_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261224-192327
- **Related target files**: `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`
