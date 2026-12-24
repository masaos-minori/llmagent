## Goal
Modify by receiving the three stages in `scripts/rag/stage_lifecycle.py`: It is their only importer

## Scope
- **In-Scope**: `scripts/rag/stage_lifecycle.py`
- **Out-of-Scope**: every other file.
**Release unit**: stage-merge

## Assumptions
- The evidence recorded in the source Plan still holds: `from rag.stages.mqe import MqeStage` and two similar imports.

## Design decisions
Each module has one production importer (ADR-019 merge case). The merged file stays well under the size gate. The fusion log record moves to the `rag.stage_lifecycle` logger.

## Alternatives considered
N/A: the Plan fixes the approach.

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`

### Procedure
1. Move `MqeStage` with `_run_mqe`, `FusionStage`, `AugmentStage` with `_format_chunks` into the module and delete the three imports.
2. Use `RAG_BLOCK_START` and `RAG_BLOCK_END` directly, drop `FusionStage._reason`, and call `stage.get_status` without `hasattr`.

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
| `scripts/rag/stage_lifecycle.py` | Unit | `uv run pytest tests/rag -q` | No new failure |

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
- **Related target files**: `scripts/rag/stage_lifecycle.py`
