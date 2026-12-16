## Goal

- Re-point `tests/agent/test_rag_get_cfg.py:12` to `rag.models_data` in commit 2, and rewrite `test_pipeline_stage_result_not_in_rag_types` (`:161-166`) into the module-removal form in commit 4, so the agent-layer guard file stays truthful about both moves (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:12` is `from rag.models_config import RagConfigImpl`; `:154-159` is `test_rag_llm_module_does_not_exist` (docstring, local `import importlib`, `with pytest.raises(ModuleNotFoundError): importlib.import_module("rag.llm")`); `:161-166` is `test_pipeline_stage_result_not_in_rag_types`, which does `import rag.types` and asserts `not hasattr(rag.types, "PipelineStageResult")`.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 3 - lands the connection contract in this file
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - deletes the two embedding fields
- The guard rewrite is the only changed assertion in the whole batch, which `AC-8` names explicitly: the old assertion proves a name is absent from a module that no longer exists, and the new form proves the module itself is gone (Plan AC-8, row evidence).
- The rewritten guard keeps the existing function name so the test-id history stays comparable across the batch (Plan row responsibility).

## Design decisions

- Convert the `hasattr` guard into `importlib.import_module("rag.types")` under `pytest.raises(ModuleNotFoundError)`: after commit 4 there is no `rag.types` to inspect, and the sibling guard directly above is the file's established form for a deleted module (Plan Design decision 4).
- Land the guard rewrite in commit 4, the commit that deletes `scripts/rag/types.py` (seq 37), and the import rewire in commit 2, the commit that deletes `scripts/rag/models_config.py` (seq 07): each edit is inside the commit that makes it necessary (Plan Release unit 2 and unit 4 reasons).

## Alternatives considered

- Delete the guard outright: rejected - the guard is the only regression protection that `rag.types` does not return as a docstring-only namespace, which is the pattern this Plan removes (Plan `## Adversarial Verification`).
- Keep the `hasattr` assertion and add a second guard: rejected - `import rag.types` inside the test would raise `ModuleNotFoundError` and error the test rather than fail it, and two guards for one deletion duplicate the mechanism seq 05 already provides for the other modules.
- Rewrite the guard in commit 2 with the import rewire: rejected - `rag.types` still exists at commit 2, so the new assertion would fail.

## Implementation

### Target file
`tests/agent/test_rag_get_cfg.py`

### Procedure

1. Re-locate `:12` and both guard functions by content, after `piprev009` phases 3 and 5 landed, and record the file's collected count (Plan Phase 1).
2. Commit 2: rewrite `:12` as `from rag.models_data import RagConfigImpl` (Plan Phase 3, REQ-007, AC-3).
3. Commit 4: rewrite the guard body as a docstring, `import importlib`, and `with pytest.raises(ModuleNotFoundError): importlib.import_module("rag.types")`, dropping the `import rag.types` line and the `hasattr` assertion (Plan Phase 5, REQ-007, AC-5).
4. Run `uv run pytest tests/agent/test_rag_get_cfg.py -q` after each commit, and `uv run python tools/check_mock_patch_targets.py` at the batch gate (Plan Phase 3 and Phase 5 gate lists, AC-8).

### Method

- One import-line module change in commit 2; one four-line guard-body rewrite in commit 4, written against the sibling guard directly above it.

### Details

- The guard's docstring must be rewritten to state what it now proves - that `rag.types` no longer exists - because the old sentence promises a `PipelineStageResult` absence the new code no longer checks (Plan row evidence).
- `tests/agent/test_rag_get_cfg.py` is the only `tests/agent` file in the Plan's 41 rows, and it is where the agent layer touches rag vocabulary, which is why the Plan records the guard here rather than in `tests/rag/test_removed_rag_names.py` (seq 05, Plan row responsibility).

## Compatibility considerations

- Two `piprev009` phases edit this file before commit 2, so the recorded line numbers are re-location anchors (Plan Phase 1 re-location rule).
- The file's `rag.llm` guard and its other agent-layer guards are untouched.

## Security considerations

- The rewritten guard keeps the deletion protected by a test, which is what makes commit 4's module deletion reviewable rather than cosmetic (Plan REQ-006).

## Rollback considerations

- Reverting commit 4 restores both `scripts/rag/types.py` and the `hasattr` form of the guard; reverting commit 2 restores the module and the import line (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "rag\.models_config" tests/agent/test_rag_get_cfg.py` returns no match after commit 2 (AC-3).
- `rg -n "importlib.import_module\(\"rag.types\"\)" tests/agent/test_rag_get_cfg.py` returns one match inside a `pytest.raises(ModuleNotFoundError)` block after commit 4, and `rg -n "hasattr\(rag.types" tests/agent/test_rag_get_cfg.py` returns no match (AC-5).
- `uv run pytest tests/agent/test_rag_get_cfg.py -q` is green after each commit with the collected count equal to the Phase 1 baseline plus zero (Plan AC-8).

## Completion criteria

- The agent guard file imports `RagConfigImpl` from `rag.models_data` and its `rag.types` guard asserts `ModuleNotFoundError` in the sibling guard's form, with the collected count unchanged (REQ-007; AC-3, AC-5).

## Out of Scope

- `test_rag_llm_module_does_not_exist`, which this Plan copies but does not edit; the `tests/rag` guards (seq 05); `scripts/rag/types.py` itself (seq 37).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import and both guards after `piprev009` phases 3 and 5 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 3 - lands the connection contract in this file; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields executed in piprev013 commits 39304e50e dceb572f1 |
| 2 | Commit 2: re-point `:12` to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e dceb572f1 |
| 3 | Commit 4: rewrite the `rag.types` guard into the `ModuleNotFoundError` form | Completed | 2026-12-16 | 2026-12-16 | REQ-006, REQ-007, AC-5 executed in piprev013 commits 39304e50e dceb572f1 |
| 4 | Run the guard file after each commit and the patch-target check at the batch gate | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5, AC-8 executed in piprev013 commits 39304e50e dceb572f1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/agent/test_rag_get_cfg.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: `:12` imports only `RagConfigImpl`; the guard `test_pipeline_stage_result_not_in_rag_types` measured at `:159-163` (plan-cited `:161-166`), sitting directly below `test_rag_llm_module_does_not_exist` at `:154-159` - the module-removal form the plan says to copy.
- Executed in two commits: `39304e50e` re-pointed `:12`; `dceb572f1` rewrote the guard as `test_rag_types_module_removed` in the `importlib.import_module("rag.types")` under `pytest.raises(ModuleNotFoundError)` form, dropping the vacuous `PipelineStageResult` assertion (the name never existed in `rag.types`), exactly as the row prescribes. The neighbouring guard and the config tests are unchanged (AC-5).
