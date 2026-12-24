## Goal
- `RagPipeline` exposes what the RAG pipeline MCP service uses.

## Priority
Low

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: Stage behavior, ranking, ingestion, and `resolve_capacity_values()`.
- **Dependencies**: Shares `scripts/rag/pipeline.py` with the ragref001 Plan; apply after it.

## Background
The only production construction is `RagPipeline(self._http, cast(RagConfig, cfg))`, followed by `augment_run()`.

## Problem
`augment()`, `get_diagnostics()`, `diagnostics.py`, the `last_*` snapshot, four constructor parameters, and two configuration sources serve only tests.

## Reason for Change
The owner asked to delete unneeded and backward-compatibility-only code and to merge small files.

## Implementation Intent
Remove them; tests read `AugmentRunResult` and `PipelineRunResult` instead.

## Requirements
- `REQ-001`: `RagPipeline` has no `augment()`, `get_diagnostics()`, `last_*` fields, or `module_cfg`, `on_status`, `on_clear`, `augment_refiner` parameters; `diagnostics.py` is gone.
- `REQ-002`: Tests assert live behavior through `run()` and `augment_run()` results, and configuration resolves from the passed object or mapping only.
- `REQ-003`: Documents describe the remaining surface.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/pipeline.py` | Delete the unused members and parameters | Production uses only construction and `augment_run()` | REQ-001 | `def get_diagnostics`, `async def augment`, `self.last_timings` (checked in Step 3) | `tests/rag/test_rag_pipeline.py` | Verified |
| `scripts/rag/diagnostics.py` | Delete the module | Only `get_diagnostics()` uses it | REQ-001 | imported by `pipeline.py` alone (checked in Step 3) | `tests/rag/test_diagnostics.py` | Verified |
| `scripts/rag/augment.py` | Delete the `on_status` parameter | Only the removed pipeline parameter fed it | REQ-001 | `self._on_status = on_status or (lambda _: None)` (checked in Step 3) | `tests/rag/test_augment_refiner.py` | Verified |
| `scripts/rag/pipeline_refiner.py` | Delete the `on_status` parameter | Its only source is removed | REQ-001 | `on_status: Callable[[str], None],` (checked in Step 3) | `tests/rag/test_augment_refiner.py` | Verified |
| `scripts/rag/config_resolution.py` | Delete the `module_cfg` and `config_loader` sources | Only tests use them | REQ-002 | `def _load_from_loader(` (checked in Step 3) | `tests/rag/test_config_resolution.py` | Verified |
| `tests/rag/test_rag_pipeline.py` | Modify tests of removed or moved names | It calls `augment()` and `get_diagnostics()` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_diagnostics.py` | Modify tests of removed or moved names | It tests `PipelineDiagnostics` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_rag_quality_regression.py` | Modify tests of removed or moved names | It reads `get_diagnostics()` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify tests of removed or moved names | It asserts diagnostics counters | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_pipeline_outcomes.py` | Modify tests of removed or moved names | It reads `last_outcome` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_pipeline_concurrency.py` | Modify tests of removed or moved names | It reads the `last_*` snapshot | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_stage_observability.py` | Modify tests of removed or moved names | It reads `last_stage_results` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_fusion_mode_diagnostics.py` | Modify tests of removed or moved names | It reads `fusion_mode` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_removed_pipeline_counters.py` | Modify tests of removed or moved names | It reads the diagnostics payload | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_rag_pipeline_stage.py` | Modify tests of removed or moved names | It reads `pipeline.last_timings` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_augment_refiner.py` | Modify tests of removed or moved names | It passes `on_status` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/rag/test_config_resolution.py` | Modify tests of removed or moved names | It tests the removed sources | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `tests/agent/test_rag_get_cfg.py` | Modify tests of removed or moved names | It passes `config_loader` | REQ-002 | imports or calls a removed or moved name (checked in Step 3) | `itself` | Verified |
| `docs/21_rag/rag_01_system_overview.md` | Modify the affected statements | It names `augment()` and diagnostics | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Modify the affected statements | It describes `augment()` and `last_*` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md` | Modify the affected statements | It describes `module_cfg` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify the affected statements | It documents `get_diagnostics()` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify the affected statements | It names `fusion_mode` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify the affected statements | It names the diagnostics counters and `on_status` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify the affected statements | It says `RagPipeline` mirrors the outcome | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify the affected statements | It cites `RagPipeline.augment()` | REQ-003 | text names a removed or moved item (checked in Step 3) | N/A | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py` | Only production construction and call | REQ-001 |
| `scripts/rag/stage.py` | Result dataclass fields | REQ-002 |
| `scripts/rag/ingestion/ingester.py` | Uses `resolve_capacity_values()` | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'get_diagnostics|PipelineDiagnostics|last_stage_results|module_cfg|on_clear' scripts/rag` matches only the stage lifecycle's own fields.
- `AC-2` (`REQ-002`): RAG, rag-pipeline server, and integration tests pass.
- `AC-3` (`REQ-003`): `rg -n 'get_diagnostics' docs` finds nothing.

## Tests
- `REQ-001`: `augment_run()` results for success, degraded, empty, and failure outcomes.
- `REQ-002`: Refiner fallback stage records on the result.
- `REQ-003`: Validation gates for documents.

## Documentation Impact
Update `rag_01`, `rag_03_01` to `rag_03_05`, and `rag_04`; add a note to ADR-010 that `augment()` was later removed.

## Assumptions
- No consumer outside this repository uses the removed or moved names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/pipeline.py` | Delete | Medium | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/diagnostics.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/augment.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/pipeline_refiner.py` | Delete | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/rag/config_resolution.py` | Delete | Medium | N/A | N/A | Redeploy of `scripts/` required |
| `tests/rag/test_rag_pipeline.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_diagnostics.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_rag_quality_regression.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_pipeline_outcomes.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_pipeline_concurrency.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_stage_observability.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_fusion_mode_diagnostics.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_removed_pipeline_counters.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_rag_pipeline_stage.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_augment_refiner.py` | Modify | Low | N/A | N/A | None |
| `tests/rag/test_config_resolution.py` | Modify | Low | N/A | N/A | None |
| `tests/agent/test_rag_get_cfg.py` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_01_system_overview.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_01_query_pipeline-overview.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | Modify | Low | N/A | N/A | None |
| `docs/21_rag/rag_04_dto-models-types.md` | Modify | Low | N/A | N/A | None |
| `docs/10_adr/adr_02_06_010_rag-fallback.md` | Modify | Low | N/A | N/A | None |

## Design
`AugmentRunResult` already carries `text`, `fetch_result`, `timings`, `stage_results`, `diagnostics`, and `outcome`, so no behavior needs a new carrier. `resolve_rag_config(cfg)` keeps validation and defaults; a `None` cfg is no longer accepted. `refine_reranked_chunks()` loses `on_status`, which only the removed parameter fed.

## Implementation steps
1. **Phase 1: Production**
   - [ ] Delete the unused members and parameters (`scripts/rag/pipeline.py`; REQ-001)
   - [ ] Delete the module (`scripts/rag/diagnostics.py`; REQ-001)
   - [ ] Delete the `on_status` parameter (`scripts/rag/augment.py`; REQ-001)
   - [ ] Delete the `on_status` parameter (`scripts/rag/pipeline_refiner.py`; REQ-001)
   - [ ] Delete the `module_cfg` and `config_loader` sources (`scripts/rag/config_resolution.py`; REQ-002)
2. **Phase 2: Tests**
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_pipeline.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_diagnostics.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_quality_regression.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_pipeline_refiner_fallback_counters.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_pipeline_outcomes.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_pipeline_concurrency.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_stage_observability.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_fusion_mode_diagnostics.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_removed_pipeline_counters.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_rag_pipeline_stage.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_augment_refiner.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/rag/test_config_resolution.py`; REQ-002)
   - [ ] Modify tests of removed or moved names (`tests/agent/test_rag_get_cfg.py`; REQ-002)
3. **Phase 3: Documents**
   - [ ] Modify the affected statements (`docs/21_rag/rag_01_system_overview.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_01_query_pipeline-overview.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_04_query_pipeline-search-stages.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/21_rag/rag_04_dto-models-types.md`; REQ-003)
   - [ ] Modify the affected statements (`docs/10_adr/adr_02_06_010_rag-fallback.md`; REQ-003)
4. **Phase 4: Deployment and verification**
   - [ ] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
**Unit**: pipeline-surface | **Phases**: 1, 2 | **Reason**: tests use the removed members

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/rag tests/mcp_servers/rag_pipeline tests/integration tests/agent/test_rag_get_cfg.py -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD 323f8ae1e |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A removed counter test was the only check of a degraded path → **Mitigation**: port the assertion to `stage_results` and `outcome` on the result.
- **Risk**: A dict cfg caller relied on `module_cfg` to complete it → **Mitigation**: the only production caller passes a full `RagPipelineConfig`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Production | Pending | — | — | |
| 2 | Tests | Pending | — | — | |
| 3 | Documents | Pending | — | — | |
| 4 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-192229_01_scripts_rag_pipeline.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192229_02_scripts_rag_diagnostics.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192229_03_scripts_rag_augment.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192229_04_scripts_rag_pipeline_refiner.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192229_05_scripts_rag_config_resolution.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261224-192229_06_tests_rag_test_rag_pipeline.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_07_tests_rag_test_diagnostics.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_08_tests_rag_test_rag_quality_regression.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_09_tests_rag_test_pipeline_refiner_fallback_counters.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_10_tests_rag_test_pipeline_outcomes.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_11_tests_rag_test_pipeline_concurrency.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_12_tests_rag_test_stage_observability.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_13_tests_rag_test_fusion_mode_diagnostics.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_14_tests_rag_test_removed_pipeline_counters.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_15_tests_rag_test_rag_pipeline_stage.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_16_tests_rag_test_augment_refiner.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_17_tests_rag_test_config_resolution.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_18_tests_agent_test_rag_get_cfg.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261224-192229_19_docs_21_rag_rag_01_system_overview.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_20_docs_21_rag_rag_03_01_query_pipeline-overview.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_21_docs_21_rag_rag_03_02_query_pipeline-rag-pipeline-class.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_22_docs_21_rag_rag_03_03_query_pipeline-context-and-diagnostics.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_23_docs_21_rag_rag_03_04_query_pipeline-search-stages.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_24_docs_21_rag_rag_03_05_query_pipeline-augment-stages.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_25_docs_21_rag_rag_04_dto-models-types.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261224-192229_26_docs_10_adr_adr_02_06_010_rag-fallback.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-191433_ragref002_trim-rag-pipeline-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-191930
- **Evidence revision**: 323f8ae1e8c93ec1cc4835c646ddbca96e0d64cf
- **Related target files**: `scripts/rag/pipeline.py`, `scripts/rag/diagnostics.py`, `scripts/rag/augment.py`, `scripts/rag/pipeline_refiner.py`, `scripts/rag/config_resolution.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_diagnostics.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_pipeline_concurrency.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_fusion_mode_diagnostics.py`, `tests/rag/test_removed_pipeline_counters.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/test_augment_refiner.py`, `tests/rag/test_config_resolution.py`, `tests/agent/test_rag_get_cfg.py`, `docs/21_rag/rag_01_system_overview.md`, `docs/21_rag/rag_03_01_query_pipeline-overview.md`, `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md`, `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md`, `docs/21_rag/rag_03_04_query_pipeline-search-stages.md`, `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md`, `docs/21_rag/rag_04_dto-models-types.md`, `docs/10_adr/adr_02_06_010_rag-fallback.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/rag/pipeline.py` | 1 | AC-1 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/diagnostics.py` | 1 | AC-1 | `tests/rag/test_diagnostics.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/augment.py` | 1 | AC-1 | `tests/rag/test_augment_refiner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/rag/pipeline_refiner.py` | 1 | AC-1 | `tests/rag/test_augment_refiner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/rag/config_resolution.py` | 1 | AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_pipeline.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_diagnostics.py` | 2 | AC-2 | `tests/rag/test_diagnostics.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_quality_regression.py` | 2 | AC-2 | `tests/rag/test_rag_quality_regression.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_pipeline_refiner_fallback_counters.py` | 2 | AC-2 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_pipeline_outcomes.py` | 2 | AC-2 | `tests/rag/test_pipeline_outcomes.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_pipeline_concurrency.py` | 2 | AC-2 | `tests/rag/test_pipeline_concurrency.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_stage_observability.py` | 2 | AC-2 | `tests/rag/test_stage_observability.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_fusion_mode_diagnostics.py` | 2 | AC-2 | `tests/rag/test_fusion_mode_diagnostics.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_removed_pipeline_counters.py` | 2 | AC-2 | `tests/rag/test_removed_pipeline_counters.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_rag_pipeline_stage.py` | 2 | AC-2 | `tests/rag/test_rag_pipeline_stage.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_augment_refiner.py` | 2 | AC-2 | `tests/rag/test_augment_refiner.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/rag/test_config_resolution.py` | 2 | AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_rag_get_cfg.py` | 2 | AC-2 | `tests/agent/test_rag_get_cfg.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_01_system_overview.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_03_01_query_pipeline-overview.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_03_02_query_pipeline-rag-pipeline-class.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_03_03_query_pipeline-context-and-diagnostics.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_03_04_query_pipeline-search-stages.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/21_rag/rag_04_dto-models-types.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_06_010_rag-fallback.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-192229 -->
