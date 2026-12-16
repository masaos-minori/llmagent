## Goal
- Add the eight unmocked resolution-level `rrf_k` cases to `tests/rag/test_config_resolution.py` in the commit-1 commit - four rejected shapes on the dict config shape, the MCP-shaped object, the accepted boundary, the absent-key default, and the crash regression that replaces today's `ZeroDivisionError` with a resolution failure (REQ-002, REQ-007).

## Scope
**Release unit**: rag `rrf_k` validation

## Assumptions
- Verified at HEAD 146f02001: the `mock_validator` fixture (from `:70`, patching `rag.config_resolution.RagConfigValidator`) is used only by cases that take it as an argument; the unmocked pattern `test_non_string_template_raises` (from `:168`) calls `resolve_rag_config` with the real validator and asserts `ValueError`; `_make_cfg(overrides)` (from `:35`) builds the base dict these cases extend. Matches the Plan's recorded evidence.
- The new cases must not request the `mock_validator` fixture anywhere, or the validator under test is patched away and the cases prove nothing (REQ-007).
- No gate on this row: none of the five gated Frozen Plans edits this file. Forward overlaps recorded: `plans/20261215-110742_piprev009_sqlite-default-conflict.md` (new cases in this module) and `plans/20261215-140156_piprev013_merge-small-rag-modules.md` (re-points this file's `:28` models import) both land after this Plan in the execution order.
- Adversarial verification 2026-12-16 at HEAD f00ed6e33: the file is unchanged since 146f02001; `_make_cfg` `:35` and `test_non_string_template_raises` `:168` re-confirmed byte-identical. Correction: the `mock_validator` fixture sits at `@pytest.fixture` `:68` / `def mock_validator():` `:69`, not `:70` as recorded. Baseline: 28 cases collected. Verified live in the reproduction probe: `RagPipelineConfig` carries field defaults `rrf_k: int = 60` (`rag_pipeline_models.py:57`), and `resolve_rag_config` runs the validator before `_require_search_fields` (`config_resolution.py:233`), so once the bound lands the MCP-shape `ValueError` names `rrf_k` ahead of any search-fields error.

## Design decisions
- The eight case names are fixed by the Plan's Tests section: `test_rrf_k_below_minimum_raises` (new), `test_rrf_k_zero_raises`, `test_rrf_k_non_int_raises` (new), `test_rrf_k_bool_raises` (new), `test_rrf_k_boundary_resolves` (new), `test_rrf_k_absent_resolves_to_default` (new), `test_mcp_shape_rrf_k_below_minimum_raises` (new), `test_invalid_rrf_k_fails_before_rrf_merge` (new) (Plan Tests section).
- The MCP-shaped case builds the object with `RagPipelineConfig.from_dict({"rrf_k": -1})` (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py:76-115`) and passes it to `resolve_rag_config`, proving the object-shaped path the shipped process actually uses (AC-5).
- The regression case patches `RagScorer.rrf_merge` as a never-call sentinel: `resolve_rag_config` must raise `ValueError` naming `rrf_k` before the sentinel is ever invoked - the executable form of "the pipeline never reaches `scripts/rag/repository.py`'s division" (AC-5).

## Alternatives considered
- Reusing the `mock_validator` fixture and asserting the call - rejected: the fixture patches the real validator away, so the resolution-level rule could not be proven (REQ-007).
- Driving the regression through a full `RagPipeline` construction - rejected: `RagPipeline.__init__` calls `resolve_rag_config` at `scripts/rag/pipeline.py:115`, so the resolver-level failure is the minimal faithful path; the full pipeline is covered unchanged by `tests/rag/test_rag_pipeline_stage.py` (Plan Validation plan).

## Implementation
### Target file
`tests/rag/test_config_resolution.py`

### Procedure
1. Plan Phase 2 (commit 1): append the seven config-shape cases after the existing unmocked validation cases, each calling `resolve_rag_config(_make_cfg({"rrf_k": <shape>}))` without fixtures: the four rejected shapes assert `pytest.raises(ValueError)` whose message contains `rrf_k` and the offending value; `1` resolves with `cfg.rrf_k == 1`; an absent key resolves with `cfg.rrf_k == 60` (`_DEFAULTS_FOR_ALL` unchanged) (REQ-002, REQ-007; AC-2, AC-5).
2. Add `test_mcp_shape_rrf_k_below_minimum_raises` (new): build `RagPipelineConfig.from_dict({"rrf_k": -1})` (imported from `mcp_servers.rag_pipeline.rag_pipeline_models`) and assert `resolve_rag_config` raises `ValueError` naming `rrf_k` for that object shape (AC-5).
3. Add `test_invalid_rrf_k_fails_before_rrf_merge` (new): with `rag.repository.RagScorer.rrf_merge` patched as a sentinel, `resolve_rag_config(_make_cfg({"rrf_k": -1}))` raises `ValueError` and the sentinel records no call (AC-5; replaces the HEAD `ZeroDivisionError` behavior).

### Method
- New symbols (resolution-level case functions, all new): `test_rrf_k_below_minimum_raises` (new), `test_rrf_k_zero_raises`, `test_rrf_k_non_int_raises` (new), `test_rrf_k_bool_raises` (new), `test_rrf_k_boundary_resolves` (new), `test_rrf_k_absent_resolves_to_default` (new), `test_mcp_shape_rrf_k_below_minimum_raises` (new), `test_invalid_rrf_k_fails_before_rrf_merge` (new).
- After the commit run `uv run pytest tests/rag/test_config_resolution.py -q`, then `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q`, then `uv run pytest tests/integration/test_standard_config_integration.py -q` against the real config files (Plan Phase 2).

### Details
- Do not touch the `mock_validator` fixture or any case that uses it (REQ-009).
- `rg -n "ZeroDivisionError" tests/rag` must report no test expecting it from the rag layer after the commit (AC-5).
- Match the module's existing import block and `_make_cfg` helper; add no new helper beyond what the sentinel patch needs (REQ-007).

## Compatibility considerations
- The new cases only pass after seq 01 lands in the same commit; before commit 1 these four shapes resolve unchanged (the recorded HEAD reproduction) (REQ-001).
- `tests/integration/test_standard_config_integration.py` and the five `rrf_k` assertions in `tests/mcp_servers/rag_pipeline/test_rag_pipeline_models.py` must stay green - the shipped `60` and the DTO default are untouched (REQ-009; AC-7).
- `tests/agent/memory` stays unchanged: the memory-side constant pair and its `>= 1` validator are out of scope (Plan Validation plan).

## Security considerations
- The regression case is the executable record that an invalid value now fails at load, not mid-request (AC-5).

## Rollback considerations
- The eight cases revert with the seq 01 commit as one unit; left alone without the bound they fail, which is the intended debt marker (seq 01 Rollback).

## Validation plan
- `uv run pytest tests/rag/test_config_resolution.py -q` green with eight new passing cases (AC-2, AC-5).
- `rg -c "def test_rrf_k_|def test_mcp_shape_rrf_k_|def test_invalid_rrf_k_" tests/rag/test_config_resolution.py` reports 8 (Plan Tests section names).
- `rg -n "ZeroDivisionError" tests/rag` reports no rag-layer expectation (AC-5).
- `uv run ruff check .` and `uv run mypy scripts` clean; `uv run pytest tests/rag tests/shared tests/mcp_servers/rag_pipeline -q` green (Plan Phase 2; AC-7).

## Completion criteria
- All eight named cases exist, use no fixtures that patch the validator, and pass: `-1`, `0`, `"60"`, `True` raise `ValueError` naming `rrf_k` on both config shapes; `1` and the absent key resolve; the sentinel proves `rrf_merge` is never reached (REQ-002, REQ-007; AC-2, AC-5).

## Out of Scope
- The `_INT_MINIMUMS` registration (seq 01); the validator-level cases (seq 06); the MCP DTO itself (`scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`, untouched per REQ-009); the sqlite-key cases `piprev009` will add later; the models-import re-point `piprev013` will perform later.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the seven dict-shape and MCP-shape cases outside the `mock_validator` fixture in the commit-1 commit (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | REQ-002, REQ-007; AC-2, AC-5 executed in commit 17b75779b; gates green at Plan Phase 6 |
| 2 | Add `test_invalid_rrf_k_fails_before_rrf_merge` (new) with the never-call sentinel (Plan Phase 2) | Completed | 2026-12-16 | 2026-12-16 | AC-5 executed in commit 17b75779b; gates green at Plan Phase 6 |
| 3 | Run the resolution suite, the three-tree pytest set, and the real-file integration suite (Plan Phases 2, 6) | Completed | 2026-12-16 | 2026-12-16 | AC-5, AC-7 executed in commit 17b75779b; gates green at Plan Phase 6 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002, REQ-007, REQ-009
- **Source issue**: issues/20261214-204007_piprev007_single-source-rrf-k.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-094805_piprev007_single-source-rrf-k.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-233030
- **Related target files**: `tests/rag/test_config_resolution.py`
