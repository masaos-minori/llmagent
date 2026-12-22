## Goal
Add guards that stop the three removed names from returning (REQ-003: a retired constant and two unused re-exports must not reappear).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: two new test functions and a docstring extension in `tests/rag/test_removed_rag_names.py`. Not in scope: existing guards.

## Assumptions
- A `hasattr` guard cannot detect the return of the `rag.stage` re-exports because the names stay bound in the module through the imports; the guard reads `__all__` (Plan Step 2).
- The module is marked `pytest.mark.contract`; new tests inherit it.
- This procedure follows the two source procedures of this Plan, so the tests pass when they run.

## Design decisions
- One test per site: the retired constant is guarded by `hasattr`, the re-exports by the contents of `__all__`.
- Follow the module's failure-message style naming the module.

## Alternatives considered
N/A: a deletion of consumer-less names; no alternative shape applies.

## Implementation
### Target file
`tests/rag/test_removed_rag_names.py`

### Procedure
1. Add `test_retired_refiner_max_tokens_not_reintroduced` (new): import `rag.llm_prompts`, assert `not hasattr(llm_prompts, "_REFINER_MAX_TOKENS")` and that the name is not in `llm_prompts.__all__`.
2. Add `test_stage_all_excludes_unused_reexports` (new): import `rag.stage`, assert neither `"SearchDiagnostics"` nor `"StageStatus"` is in `stage.__all__`.
3. Extend the module docstring's removed-names list with a line for these three names and the Plan.

### Method
Follow `test_dead_exception_classes_not_reintroduced` for structure (import inside the function, loop over names, f-string message naming the module).

### Details
Keep both tests free of any dependency on the other tests; no new imports at module level.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input, trust boundary, or credential is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_removed_rag_names.py -v` passes.
- Verify once that each new test fails when the name is restored (temporarily restore, run, then revert).
- `uv run pytest tests/rag -q` passes (all tests passing at HEAD before this change).
- `uv run ruff format --check` and `uv run ruff check` on the changed file; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`; `PYTHONPATH=scripts uv run lint-imports`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both guard tests and the docstring line exist and pass; each fails when its name is restored (verified once).
- Lint, types, and gates pass.

## Out of Scope
- Production files (separate procedures of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `test_retired_refiner_max_tokens_not_reintroduced` (new) and `test_stage_all_excludes_unused_reexports` (new), extend the docstring | Completed | 20261222-162435 | 20261222-162435 | Files: tests/rag/test_removed_rag_names.py; both new tests fail on the old code and pass on the fix |
| 2 | Run the targeted tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162435 | 20261222-162435 | tests/rag + tests/mcp_servers/rag_pipeline 1498 passed; full suite 20281 passed, 1 skipped; no docs/00_index.md task-scope row matched, so Steps 5-6 are N/A |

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
- **Requirement ID**: `REQ-003` (guard against reintroduction)
- **Source issue**: `issues/20261221-041238_ragrev004_dead-prompt-stage-exports.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261222-152905_ragrev004_dead-prompt-stage-exports.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-161312
- **Related target files**: `tests/rag/test_removed_rag_names.py`
