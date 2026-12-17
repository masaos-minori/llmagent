## Goal
- Delete the inert `embed_retry=3` / `embed_workers=4` kwargs from the nine `SimpleNamespace` rag fixture sites in eight `tests/rag` modules, and replace the `_adapter_cfg` docstring's citation of the nonexistent `build_rag_cfg_adapter` with the real production path, so the rag fixtures stop contradicting the piprev009 vocabulary boundary.

## Priority
Low

## Scope
- **In-Scope**: the nine kwarg-pair deletions in the eight modules listed under `Implementation Target Files`; one docstring rewrite in `tests/rag/test_config_resolution.py`.
- **Out-of-Scope**: ingestion raw-dict fixtures (`tests/rag/ingestion/*`, `tests/integration/test_ingestion_e2e.py`, `tests/integration/test_capacity_policy_invariant.py`) and the validator key fixtures in `tests/shared/test_config_validator.py` (real production keys); any file under `scripts/` or `tools/`; the guard module `tests/rag/test_removed_rag_config_fields.py`; the stale-docstring targets of piprev014.
- **Dependencies**: the Issue's source plan piprev009 is done. The Issue's sequencing note (re-confirm piprev014 has not claimed these docstrings) is resolved: piprev014 is archived and its target list names neither `tests/rag/test_config_resolution.py` nor these fixtures. N/A: no open ordering dependency.

## Background
piprev009 removed `embed_retry` and `embed_workers` from the three config declarations, the resolver maps, and every `RagConfigImpl(` fixture construction, but its recorded policy left `SimpleNamespace`-shaped fixture pairs as residue (REQ-016 follow-up). Its inventory said eight pairs in seven modules; the measured state is nine pairs in eight modules, the added pair being `tests/rag/test_removed_pipeline_counters.py`, created by piprev008 after that baseline.

## Problem
A fixture that carries `embed_retry` while no declaration and no `scripts/` attribute reader uses it hides the vocabulary boundary: a test asserting `cfg.embed_retry` on such a fixture would pass although no production path can supply it. `SimpleNamespace` is untyped, so the guard module cannot catch a reintroduction. Separately, `tests/rag/test_config_resolution.py:267` states the shape is "as build_rag_cfg_adapter produces"; that builder exists nowhere in `scripts/`, `tests/`, or `docs/`.

## Reason for Change
The residue is inert but misleading for the next reader of the rag fixtures. Cleaning it closes the item piprev009 explicitly deferred.

## Implementation Intent
Delete the two kwargs from each pair. Rewrite the docstring to describe the shape the two `_adapter_cfg` callers actually pass: a service-shaped config without `rag_db_path`, completed by `module_cfg` layering in `resolve_rag_config`, reached through `RagPipeline.__init__` (`scripts/rag/pipeline.py:108`). No production caller passes `module_cfg=` today (`rg "module_cfg=" scripts` matches only the forwarding at `scripts/rag/pipeline.py:108`), so the docstring must describe the layering contract, not a production caller.

## Requirements
- `REQ-001`: Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair from each of the nine fixture sites (eight modules).
- `REQ-002`: Rewrite the `_adapter_cfg` docstring in `tests/rag/test_config_resolution.py` so it names only symbols that exist under `scripts/`.
- `REQ-003`: Change nothing else: collected case counts stay identical, `scripts/` and `tools/` stay byte-identical, ingestion fixtures and the guard module stay untouched.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/test_fusion_mode_diagnostics.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:42-43` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_fusion_mode_diagnostics.py`` matches only the two kwarg lines at `:42-43`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_pipeline_outcomes.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:49-50` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_pipeline_outcomes.py`` matches only the two kwarg lines at `:49-50`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:53-54` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_pipeline_refiner_fallback_counters.py`` matches only the two kwarg lines at `:53-54`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_rag_pipeline_no_cache_freshness.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:66-67` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_rag_pipeline_no_cache_freshness.py`` matches only the two kwarg lines at `:66-67`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_rag_pipeline.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:333-334, 443-444` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_rag_pipeline.py`` matches only the two kwarg lines at `:333-334, 443-444`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_rag_quality_regression.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:51-52` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_rag_quality_regression.py`` matches only the two kwarg lines at `:51-52`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_removed_pipeline_counters.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:49-50` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_removed_pipeline_counters.py`` matches only the two kwarg lines at `:49-50`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_stage_observability.py` | Delete the `embed_retry=3,` / `embed_workers=4,` kwarg pair at `:36-37` from the `SimpleNamespace(**defaults)` fixture builder | The pair is inert: no config declaration and no `scripts/` attribute reader uses it, and the fixture hides the piprev009 vocabulary boundary | REQ-001, REQ-003; AC-1, AC-2 | `rg -n -e embed_retry -e embed_workers `tests/rag/test_stage_observability.py`` matches only the two kwarg lines at `:36-37`; `rg -n -e embed_retry -e embed_workers scripts/rag scripts/mcp_servers scripts/agent` matches only `scripts/rag/ingestion/ingester.py` (checked in Step 3) | itself | Verified |
| `tests/rag/test_config_resolution.py` | Rewrite the `_adapter_cfg` docstring at `:267` to name the real path its shape models | The docstring cites `build_rag_cfg_adapter`, which `rg build_rag_cfg_adapter scripts tests docs` finds only in that docstring | REQ-002; AC-3 | `:267` docstring text; callers `:410` (`test_module_cfg_layers_below_cfg_and_fills_missing`) and `:426` (`test_service_shape_resolves_module_cfg_db_path`); `scripts/rag/pipeline.py:87,108` (`RagPipeline.__init__` forwards `module_cfg` to `resolve_rag_config`); `scripts/rag/config_resolution.py:188-206` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/pipeline.py` | Confirms `RagPipeline.__init__` forwards `module_cfg` to `resolve_rag_config` at `:108` (docstring source) | REQ-002 |
| `scripts/rag/config_resolution.py` | Confirms the `module_cfg` layering contract the rewritten docstring names (`:188-206`) | REQ-002 |
| `scripts/rag/ingestion/ingester.py` | Confirms `cfg["embed_retry"]` is read from a raw dict (`:169-171`), so ingestion fixtures keep the keys | REQ-003 |
| `tests/rag/test_removed_rag_config_fields.py` | The piprev009 guard module that pins the declarations; stays untouched | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "embed_retry|embed_workers" tests/rag tests/agent` plus the mcp_servers tests directory (an uncommitted-edit directory, so not cited as a path) reports only the ingestion-dict sites under `tests/rag/ingestion/`, the guard module `tests/rag/test_removed_rag_config_fields.py`, and the absence assertions in the mcp_servers rag_pipeline models test (`test_rag_pipeline_models.py`, the `hasattr` checks at HEAD `:268-272`; not backticked as a path because that file carries uncommitted edits from another in-flight change, so its lines may shift). The Issue's text omitted the last group; it is a string-naming guard like the first and stays.
- `AC-2` (REQ-001, REQ-003): `uv run pytest tests/rag --collect-only -q` reports the same case count before and after, and `uv run pytest tests/rag -q` passes.
- `AC-3` (REQ-002): every symbol the rewritten `_adapter_cfg` docstring names is found under `scripts/` by `rg`, and `rg build_rag_cfg_adapter scripts tests docs` reports no match.
- `AC-4` (REQ-003): `git diff --name-only` lists exactly the nine test files of `Implementation Target Files` (eight fixture modules plus `tests/rag/test_config_resolution.py`; no `scripts/` or `tools/` path).

## Tests
- No new tests (REQ-001, REQ-003): pure deletion; the piprev009 guard module and the surviving `RagConfigImpl` fixtures already pin the declarations.
- Regression run (REQ-001, REQ-002, REQ-003): `uv run pytest tests/rag -q` and `uv run ruff check tests/rag`.

## Documentation Impact
N/A: no `docs/*.md` page describes these fixtures or the removed builder (`rg build_rag_cfg_adapter docs` reports no match).

## Assumptions
- The pre-change case count is read from `uv run pytest tests/rag --collect-only -q` at implementation start; the Issue gives no figure.
- A `SimpleNamespace` fixture with the two kwargs removed still satisfies every attribute the pipeline reads, because `rg -n "embed_retry|embed_workers" scripts/rag scripts/mcp_servers scripts/agent` finds readers only in `scripts/rag/ingestion/ingester.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Pre-change `tests/rag` collected case count | Not recorded in the Issue | Run `uv run pytest tests/rag --collect-only -q` before the first edit and compare after Step 2 | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/test_fusion_mode_diagnostics.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 1 | N/A | not applicable (rsynced) |
| `tests/rag/test_pipeline_outcomes.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 1 | N/A | not applicable (rsynced) |
| `tests/rag/test_pipeline_refiner_fallback_counters.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 4 | N/A | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline_no_cache_freshness.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 0 | N/A | not applicable (rsynced) |
| `tests/rag/test_rag_pipeline.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 5 | N/A | not applicable (rsynced) |
| `tests/rag/test_rag_quality_regression.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 4 | N/A | not applicable (rsynced) |
| `tests/rag/test_removed_pipeline_counters.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 3 | N/A | not applicable (rsynced) |
| `tests/rag/test_stage_observability.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 2 | N/A | not applicable (rsynced) |
| `tests/rag/test_config_resolution.py` | Modify | Low: no importer of this test module under `tests/` or `scripts/` (checked in Step 3) | 5 | N/A | not applicable (rsynced) |

## Design
- Path B (nine files). Architecture, dependency, and operational analyses are trivial: the targets are leaf test modules (`rg "from tests|import tests" tests scripts` finds no importer of them), edits remove keyword arguments from `SimpleNamespace(**defaults)` builders and change one docstring, so no import edge, call signature, persisted schema, MCP server, or DB changes.
- Consumer scan and predictable-fallout check: not applicable; no symbol is removed or renamed, no file gains code, and no list, inventory, or covered instruction file changes.
- Docstring target text: describe `_adapter_cfg` as a service-shaped config without `rag_db_path` that `resolve_rag_config(cfg, module_cfg=...)` completes by layering, as `RagPipeline.__init__` forwards at `scripts/rag/pipeline.py:108`. Do not cite a builder.
- Issue corrections folded in: the Issue's acceptance search omitted the `hasattr` absence assertions in the mcp_servers rag_pipeline models test (added to `AC-1`); the Issue's production-path candidates are narrowed to the single forwarding path above.
- Validation quality baseline: `N/A: no Python target under scripts/ or tools/` (`radon`, `vulture`, `bandit` not run). `diff-cover`: no `scripts/` line changes, so there is nothing to measure (`rules/toolchain.md` section 7).

## Implementation steps
1. **Phase 1: Delete the inert fixture kwargs**
   - [ ] Record the pre-change case count with `uv run pytest tests/rag --collect-only -q` (REQ-003; UNK-01).
   - [ ] Delete the kwarg pair at each cited line in `tests/rag/test_fusion_mode_diagnostics.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_pipeline_no_cache_freshness.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_removed_pipeline_counters.py`, `tests/rag/test_stage_observability.py` (REQ-001).
2. **Phase 2: Rewrite the stale docstring**
   - [ ] Rewrite the `_adapter_cfg` docstring at `:267` of `tests/rag/test_config_resolution.py` after re-reading its two callers (REQ-002).
3. **Phase 3: Verification (no deploy)**
   - [ ] Run `uv run pytest tests/rag -q`, `uv run ruff check tests/rag`, the AC-1 and AC-3 `rg` checks, and compare the collected case count (REQ-001, REQ-002, REQ-003). No `scripts/` or `config/` file changes, so no deploy step applies (`tests/rag/test_config_resolution.py` and the eight modules above).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag` | Unit | `uv run pytest tests/rag -q` | All tests pass |
| `tests/rag` | Collection | `uv run pytest tests/rag --collect-only -q` before and after | Identical case count |
| `tests/rag`, `tests/agent` | Static search | `rg -n -e embed_retry -e embed_workers tests/rag tests/agent` plus the mcp_servers tests directory (an uncommitted-edit directory, so not cited as a path) | Only the groups named in AC-1 |
| `tests/rag/test_config_resolution.py` | Static search | `rg build_rag_cfg_adapter scripts tests docs` and `rg` for each symbol the docstring names | No builder match; every named symbol found under `scripts/` |
| `tests/rag` | Lint | `uv run ruff check tests/rag` | Clean |

## Risks
- **Risk**: A deletion removes a kwarg that a fixture consumer reads through `getattr` → **Mitigation**: `rg` finds readers only in `scripts/rag/ingestion/ingester.py`; `uv run pytest tests/rag -q` runs every consumer.
- **Risk**: Deleting a pair from an ingestion-shaped fixture by mistake breaks `RagIngester` (`cfg["embed_retry"]`) → **Mitigation**: edit only the nine cited `SimpleNamespace` sites; AC-1 and AC-4 confirm the ingestion dict sites remain.
- **Risk**: The rewritten docstring names a symbol that does not exist → **Mitigation**: AC-3 greps each named symbol under `scripts/` before the edit lands.
- **Risk**: Cited line numbers drift before implementation → **Mitigation**: locate each pair by content (`embed_retry=3,` followed by `embed_workers=4,`), not by line.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the case count and delete the nine kwarg pairs in the eight fixture modules | Completed | — | 20261217-145755 |  |
| 2 | Rewrite the `_adapter_cfg` docstring in `tests/rag/test_config_resolution.py` | Completed | — | 20261217-145755 |  |
| 3 | Run the regression, lint, and `rg` checks | Completed | 20261217-145807 | 20261217-145807 | tests/rag 1105 cases unchanged; ruff clean; rg checks as AC-1/AC-3; one unrelated pre-existing failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-143757_01_tests_rag_test_fusion_mode_diagnostics.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_02_tests_rag_test_pipeline_outcomes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_03_tests_rag_test_pipeline_refiner_fallback_counters.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_04_tests_rag_test_rag_pipeline_no_cache_freshness.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_05_tests_rag_test_rag_pipeline.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_06_tests_rag_test_rag_quality_regression.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_07_tests_rag_test_removed_pipeline_counters.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_08_tests_rag_test_stage_observability.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-143757_09_tests_rag_test_config_resolution.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261216-192753_testfix001_rag-fixture-namespace-residue.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-142844
- **Evidence revision**: ab7b257d073a150fa30505026fe5f2d8fc64a915
- **Related target files**: `tests/rag/test_fusion_mode_diagnostics.py`, `tests/rag/test_pipeline_outcomes.py`, `tests/rag/test_pipeline_refiner_fallback_counters.py`, `tests/rag/test_rag_pipeline_no_cache_freshness.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_quality_regression.py`, `tests/rag/test_removed_pipeline_counters.py`, `tests/rag/test_stage_observability.py`, `tests/rag/test_config_resolution.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_fusion_mode_diagnostics.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_fusion_mode_diagnostics.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_pipeline_outcomes.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_pipeline_outcomes.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_pipeline_refiner_fallback_counters.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_rag_pipeline_no_cache_freshness.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_rag_pipeline_no_cache_freshness.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_rag_pipeline.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_rag_pipeline.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_rag_quality_regression.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_rag_quality_regression.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_removed_pipeline_counters.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_removed_pipeline_counters.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-001 | Issue `Required Changes` bullet 1; `rg -n` at the cited lines | `tests/rag/test_stage_observability.py` | Step 1 | AC-1, AC-2 | Validation plan rows 1-3 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` and `Required Changes` bullet 3 | `tests/rag/test_stage_observability.py` | Step 1 | AC-2 | Validation plan rows 2-3 | Explicit in issue |
| REQ-002 | Issue `Required Changes` bullet 2; `rg build_rag_cfg_adapter scripts tests docs` | `tests/rag/test_config_resolution.py` | Step 2 | AC-3 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-003 | Issue `Constraints` (scripts/ and tools/ byte-identical, ingestion fixtures keep the keys) | `tests/rag/test_config_resolution.py` | Step 2 | AC-2 | Validation plan rows 2-3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-143757 -->
