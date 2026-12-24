## Goal
- The MQE, fusion, and augment stages live with the lifecycle that alone uses them.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `search.py`, `rerank.py`, and modules with several importers.
- **Dependencies**: Apply after the ragref002 Plan, which edits tests that import these stages.

## Background
`scripts/rag/stages/mqe.py`, `fusion.py`, and `augment.py` are at or under 2 KB and imported only by `stage_lifecycle.py`.

## Problem
Three single-importer files, two compatibility aliases, one unread attribute, and one needless `hasattr`.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Move the classes and functions into `stage_lifecycle.py`; keep class names.

## Requirements
- `REQ-001`: The three modules are merged into `stage_lifecycle.py` with unchanged class and function names.
- `REQ-002`: Tests and documents point at the new location and the aliases, `_reason`, and `hasattr` are gone.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/stage_lifecycle.py` | Modify by receiving the three stages | It is their only importer | REQ-001 | `from rag.stages.mqe import MqeStage` and two similar imports (checked in Step 3) | `tests/rag/test_rag_stages.py` | Verified |
| `scripts/rag/stages/mqe.py` | Delete after the move | Merged | REQ-001 | single importer (checked in Step 3) | `tests/rag/test_rag_stages.py` | Verified |
| `scripts/rag/stages/fusion.py` | Delete after the move | Merged | REQ-001 | single importer (checked in Step 3) | `tests/rag/test_fusion_mode_diagnostics.py` | Verified |
| `scripts/rag/stages/augment.py` | Delete after the move | Merged | REQ-001 | single importer (checked in Step 3) | `tests/rag/test_rag_pipeline.py` | Verified |
| `tests/rag/test_rag_stages.py` | Modify tests of removed or moved names | It imports the stage modules | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_rag_pipeline_stage.py` | Modify tests of removed or moved names | It imports the stage modules | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_stage_lifecycle.py` | Modify tests of removed or moved names | It imports `MqeStage` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_rag_pipeline.py` | Modify tests of removed or moved names | It imports the alias constants | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_chunk_rendering_shapes.py` | Modify tests of removed or moved names | It imports `_format_chunks` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify tests of removed or moved names | It imports `_format_chunks` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_fusion_mode_diagnostics.py` | Modify tests of removed or moved names | It imports `FusionStage` and its logger | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tools/check_docstrings_baseline.txt` | Delete the three stage rows | The files no longer exist | REQ-002 | rows `rag/stages/augment.py`, `fusion.py`, `mqe.py` (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify the affected statements | It cites `stages/augment.py` | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify the affected statements | It cites `stages/augment.py` | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify the affected statements | It cites `stages/augment.py` | REQ-002 | text names a removed or moved item (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/stage.py` | Stage protocol requiring `get_status` | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The three files do not exist and `stage_lifecycle.py` passes the module size and import-layer gates.
- `AC-2` (`REQ-002`): RAG tests pass and `rg -n 'stages[./](mqe|fusion|augment)' scripts tests docs` finds nothing.

## Tests
- `REQ-001`: Existing stage tests with updated imports.
- `REQ-002`: Validation gates for documents.

## Documentation Impact
Update `rag_03_05`, ADR-009, and ADR-010 path citations.

## Assumptions
- No consumer outside this repository uses the removed or moved names.
- Implementation note (2026-12-24): the `hasattr` branch in `_get_stage_status` was kept, because `tests/rag/test_stage_lifecycle.py` pins the behavior of a stage without `get_status`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/stage_lifecycle.py` | Modify | Medium | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/stages/mqe.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/stages/fusion.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/stages/augment.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `tests/rag/test_rag_stages.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_rag_pipeline_stage.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_stage_lifecycle.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_rag_pipeline.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_chunk_rendering_shapes.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_fusion_mode_diagnostics.py` | Modify | Low | N/A | N/A | None |
| `tools/check_docstrings_baseline.txt` | Delete | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Low | N/A | N/A | None |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify | Low | N/A | N/A | None |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify | Low | N/A | N/A | None |

## Design
Each module has one production importer (ADR-019 merge case). The merged file stays well under the size gate. The fusion log record moves to the `rag.stage_lifecycle` logger.

## Implementation steps
1. **Phase 1: Merge**
   - [ ] Modify by receiving the three stages (`scripts/rag/stage_lifecycle.py`; REQ-001)
   - [ ] Delete after the move (`scripts/rag/stages/mqe.py`; REQ-001)
   - [ ] Delete after the move (`scripts/rag/stages/fusion.py`; REQ-001)
   - [ ] Delete after the move (`scripts/rag/stages/augment.py`; REQ-001)
2. **Phase 2: Tests and tools**
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_stages.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_pipeline_stage.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_stage_lifecycle.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_pipeline.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_chunk_rendering_shapes.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_pipeline_refiner_fallback_counters.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_fusion_mode_diagnostics.py`; REQ-002)
   - [ ] Delete the three stage rows (`tools/check_docstrings_baseline.txt`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`; REQ-002)
   - [ ] Modify the affected statements (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`; REQ-002)
   - [ ] Modify the affected statements (`docs/10_adr/adr_02_06_010_rag-fallback.md`; REQ-002)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: stage-merge | **Phases**: 1, 2 | **Reason**: tests import the moved modules

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/rag -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A test or filter depends on the logger name `rag.stages.fusion` → **Mitigation**: only the fusion mode test sets it; update it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Merge | Pending | — | — | |
| 2 | Tests and tools | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192327_01_scripts_rag_stage_lifecycle.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192327_02_scripts_rag_stages_mqe.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192327_03_scripts_rag_stages_fusion.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192327_04_scripts_rag_stages_augment.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192327_05_tests_rag_test_rag_stages.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_06_tests_rag_test_rag_pipeline_stage.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_07_tests_rag_test_stage_lifecycle.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_08_tests_rag_test_rag_pipeline.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_09_tests_rag_test_chunk_rendering_shapes.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_10_tests_rag_test_pipeline_refiner_fallback_counters.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_11_tests_rag_test_fusion_mode_diagnostics.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_12_tools_check_docstrings_baseline.txt.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192327_13_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192327_14_docs_10_adr_adr_02_06_009_rag-fts5-text-separation.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192327_15_docs_10_adr_adr_02_06_010_rag-fallback.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191434_ragref003_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191932
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/rag/stage_lifecycle.py`, `scripts/rag/stages/mqe.py`, `scripts/rag/stages/fusion.py`, `scripts/rag/stages/augment.py`, `tests/rag/test_rag_stages.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_chunk_rendering_shapes.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_fusion_mode_diagnostics.py`, `tools/check_docstrings_baseline.txt`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, `docs/10_adr/adr_02_06_010_rag-fallback.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/stage_lifecycle.py` | 1 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/stages/mqe.py` | 1 | AC-1 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/stages/fusion.py` | 1 | AC-1 | `tests/rag/test_fusion_mode_diagnostics.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/stages/augment.py` | 1 | AC-1 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_stages.py` | 2 | AC-2 | `tests/rag/test_rag_stages.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_pipeline_stage.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_stage_lifecycle.py` | 2 | AC-2 | `tests/rag/test_stage_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_pipeline.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_chunk_rendering_shapes.py` | 2 | AC-2 | `tests/rag/test_chunk_rendering_shapes.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 2 | AC-2 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_fusion_mode_diagnostics.py` | 2 | AC-2 | `tests/rag/test_fusion_mode_diagnostics.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/check_docstrings_baseline.txt` | 2 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes | `docs/10_adr/adr_02_06_010_rag-fallback.md` | 3 | AC-2 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192327 -->
