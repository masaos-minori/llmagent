## Goal

- Append `test_rag_maintenance_module_removed`, `test_rag_mcp_package_removed`, and `test_rag_models_config_module_removed` (new) to the removal-guard module `tests/rag/test_removed_rag_names.py`, each in the commit that deletes the module it names, so the three deletions cannot be silently reintroduced (REQ-003, REQ-004).

## Scope

**Release unit**: both no-code modules removed with their gate entries

## Assumptions

- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 2 - that Plan creates `tests/rag/test_removed_rag_names.py` in its DTO-deletion commit, so this document's append target does not exist until `piprev004` executes, and its phase 2 guard additions set the shape and the current length of the file the append follows
- `Gated`: `plans/done/20261215-113740_piprev010_stage-name-vocabulary-mix.md` phase 4 - that Plan appends test_pipeline_stage_name_renamed to the same module, so its appended content moves every line number and the end-of-file position this document appends after
- Verified at HEAD 146f02001: `tests/rag/test_removed_rag_names.py` does not exist yet - the Frozen `piprev004` Plan creates it in its first DTO-deletion commit - so this document's append target, its existing guard names, and its end-of-file position must be read at execution time, and the Plan's Assumptions require recording the actual path if it differs from this name.
- Verified at HEAD 146f02001: the guard shape this Plan copies is `tests/agent/test_rag_get_cfg.py:154-159` (`test_rag_llm_module_does_not_exist`): a docstring, a local `import importlib`, and `with pytest.raises(ModuleNotFoundError): importlib.import_module("rag.llm")`.
- The `_REMOVED_NAME_PATTERNS` route in `tools/check_compat_shims.py:359` is rejected, as recorded independently by `piprev004`, `piprev005` (`:148`), `piprev006`, and `piprev010`; this Plan follows that decision rather than reopening it (Plan row evidence).

## Design decisions

- Guard module removal with `importlib.import_module` plus `pytest.raises(ModuleNotFoundError)` rather than `hasattr` checks: the three names being removed are whole modules, and a module-level import failure is the assertion that matches a module deletion (Plan Design decision 4, row evidence).
- Append in two batches - the maintenance and package guards in commit 1, the `models_config` guard in commit 2 - so no guard can pass before the deletion it protects has landed (Plan REQ-003, Release unit reasons).
- Keep one guard per deleted module instead of one parameterized guard, so a failing guard names the module that came back (Plan AC-1, AC-2, AC-3).

## Alternatives considered

- `hasattr`-style assertions against an imported package: rejected - they cannot express a missing module, and the sibling guard above already established the `ModuleNotFoundError` form for `rag.llm` (Plan row evidence `tests/agent/test_rag_get_cfg.py:154-159`).
- One combined guard asserting all three modules: rejected - the three deletions land in two different commits and two different release units, so a single guard would fail for a reason the author cannot attribute (Plan Release unit 1 and unit 2 reasons).
- Extend `tools/check_compat_shims.py`'s removed-name patterns: rejected - four closed Plans already rejected that mechanism, and the tool's contract is name-level shim detection rather than module existence.

## Implementation

### Target file
`tests/rag/test_removed_rag_names.py` (new)

### Procedure

1. Read the guard module as it exists after `piprev004` phase 2 and `piprev010` phase 4 landed: confirm its path, its existing guard function names, its import block, and whether it already declares `import importlib` at module level or locally per test (Plan Phase 1).
2. Commit 1: append `test_rag_maintenance_module_removed` (new) asserting `importlib.import_module("rag.maintenance")` raises `ModuleNotFoundError`, and `test_rag_mcp_package_removed` (new) asserting the same for `rag.mcp` (Plan Phase 2, REQ-003, AC-1, AC-2).
3. Commit 2: append `test_rag_models_config_module_removed` (new) asserting the same for `rag.models_config` (Plan Phase 3, REQ-004, AC-3).
4. Run `uv run pytest tests/rag/test_removed_rag_names.py -q` after each commit and confirm the collected count grows by exactly the appended guards (Plan Phase 1 captured collected count).

### Method

- Three appended test functions, each four lines, written in the sibling guard's shape; no change to the module's existing guards or imports unless the module lacks a local `import importlib` convention to copy.

### Details

- `rag.mcp` is a package rather than a module, and `importlib.import_module("rag.mcp")` raises `ModuleNotFoundError` for a missing package, so the same assertion form covers both kinds (Plan AC-2).
- The Plan's Phase 1 records this module's collected count as a baseline, so the Phase 6 whole-batch comparison can assert the batch added exactly three tests (Plan Phase 1, Phase 6).
- Commit 4's `rag.types` deletion needs no guard here: `tests/agent/test_rag_get_cfg.py`'s existing `test_pipeline_stage_result_not_in_rag_types` is rewritten into this same `ModuleNotFoundError` form in commit 4 (seq 19), which already guards that module.

## Compatibility considerations

- The module is shared with `piprev004` (five name guards) and `piprev010` (one stage-name guard); appending three functions adds no import and removes nothing, so both earlier Plans' guards keep passing (Plan Assumptions, `piprev004` `:56`, `piprev010` `:56`).
- `tests/rag` collection grows by three, which is the exact delta AC-8 compares against the Phase 1 baseline (Plan AC-8).

## Security considerations

- The guards are the mechanism that keeps the deleted placeholder modules and the deleted config module from returning without a reviewer noticing, which is what makes commit 1 and commit 2 durable rather than cosmetic (Plan REQ-003, REQ-004).

## Rollback considerations

- Each guard is appended in the same commit as its deletion, so reverting a commit removes both the deletion and its guard; no commit of this Plan leaves a guard asserting a module that still exists (Plan Release unit reasons).

## Validation plan

- `uv run pytest tests/rag/test_removed_rag_names.py -q` is green after commit 1 with the two new guards collected, and green after commit 2 with all three (AC-1, AC-2, AC-3).
- `rg -n "def test_rag_(maintenance_module_removed|mcp_package_removed|models_config_module_removed)" tests/rag/test_removed_rag_names.py` returns three matches, each containing `pytest.raises(ModuleNotFoundError)` and `importlib.import_module` (Plan Design decision 4).
- `rg -c "^def test_" tests/rag/test_removed_rag_names.py` equals the Phase 1 count plus 2 after commit 1 and plus 3 after commit 2 (Plan Phase 1 baselines, AC-8).

## Completion criteria

- Three guards exist in the removal-guard module in the commits that deleted the modules they name, the module's tests are green, and the whole-batch test delta is exactly three (REQ-003, REQ-004; AC-1, AC-2, AC-3).

## Out of Scope

- the guards `piprev004` and `piprev010` already add; the `rag.types` guard rewrite, which lives in `tests/agent/test_rag_get_cfg.py` (seq 19); `_REMOVED_NAME_PATTERNS` in `tools/check_compat_shims.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the guard module as `piprev004` and `piprev010` left it, and record its path and collected count | Completed | 2026-12-16 | 2026-12-16 | REQ-003 evidence; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 2 - creates the guard module this document appends to and sets its current content executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 2 | Append `test_rag_maintenance_module_removed` (new) and `test_rag_mcp_package_removed` (new) in commit 1 | Completed | 2026-12-16 | 2026-12-16 | REQ-003, AC-1, AC-2; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 2 - creates the guard module this document appends to and sets its current content executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 3 | Append `test_rag_models_config_module_removed` (new) in commit 2 | Completed | 2026-12-16 | 2026-12-16 | REQ-004, AC-3; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 2 - creates the guard module this document appends to and sets its current content executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |
| 4 | Run the guard module after each commit and confirm the collected-count delta | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-8 executed in piprev013 commits 7ffc363ea 39304e50e dceb572f1 |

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
- **Requirement ID**: REQ-003, REQ-004
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/test_removed_rag_names.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: the module exists with 6 guards (piprev004's five plus piprev010's rename guard) in the `hasattr` style the plan describes.
- Executed: `test_rag_maintenance_module_removed` and `test_rag_mcp_package_removed` appended in `7ffc363ea`, `test_rag_models_config_module_removed` appended in `39304e50e`, each in the local `import importlib` plus `pytest.raises(ModuleNotFoundError)` form of `tests/agent/test_rag_get_cfg.py`'s `test_rag_llm_module_does_not_exist`; the module docstring gained one 'Module-removal guards (Plan piprev013)' line naming the deleted paths. Collected 6 to 9.
- Verification delta that changes the plan row's claim: the row says 'the module's existing guards pass unchanged', but `test_dead_pipeline_type_not_reintroduced` imports `rag.types`, the module commit 4 deletes. In `dceb572f1` that guard was retargeted rather than deleted: it now asserts `import rag.types` raises `ModuleNotFoundError` and `not hasattr(rag.stage, "RagQuery")`, keeping the REQ-005 claim alive under the stronger form. The row's append-only description was extended by this measured fact.
