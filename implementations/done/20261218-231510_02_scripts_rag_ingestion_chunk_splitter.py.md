## Goal

Remove every generation-name literal from `scripts/rag/ingestion/chunk_splitter.py`: the three leftover globs become one call to `leftover_temp_files`, the two temp-name compositions become calls to `temp_path_for`, and the empty-rebuild retire call passes `None` instead of an empty string (REQ-001, REQ-002, REQ-003), with identical names on disk (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — `_clear_leftover_temp_files` (`:336-355`), the manifest and chunk temp names in `_write_chunk_files` (`:543`, `:547`), the retire call (`:531`), and the `from rag.ingestion.pipeline_utils import (...)` block (`:36-48`).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the three glob literals sit at `chunk_splitter.py:346-348` inside `_clear_leftover_temp_files`, whose existence check (`:343-344`) and per-file unlink-and-log error handling (`:349-355`) are the behavior REQ-002 says to keep; the temp-name literals are `manifest_final.name + ".tmp"` (`:543`) and `final_path.name + ".tmp"` (`:547`); the retire-all call `cleanup_other_generations(self._chunk_dir, stem, "")` is at `:531` and the normal cleanup call passes `generation_id` (`:573`); the module already imports the naming builders from `rag.ingestion.pipeline_utils` (`:36-48`), so no new layer permission is needed.
- Landing order: the Plan's Scope Dependencies place this Plan after chunkrev002 and chunkrev008, whose generated procedures (`implementations/20261218-224659_01_...`, `implementations/20261218-230741_01_...`) edit this module's import block and `_write_chunk_files` neighborhood; the helpers this file calls are added by the seq 01 procedure in the same batch. Cross-plan overlap on this file (11 Frozen Plans); `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 10. Sequencing dependency, not a conflict.
- Glob metacharacters in a stem (UNK-03) are inherited unchanged: `leftover_temp_files` globs the stem exactly as the deleted literals did.

## Design decisions

- Call-site-only changes (Plan keyword option, UNK-01): the name rules move to `pipeline_utils.py` (seq 01); this module keeps its control flow — existence check, delete-and-log-continue, and the same call conditions (REQ-002, REQ-003).

## Alternatives considered

N/A: recorded and rejected in the Plan (UNK-01 keyword option taken; escaping the stem is UNK-03, out of scope).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Add `leftover_temp_files` and `temp_path_for` to the existing `from rag.ingestion.pipeline_utils import (...)` block (`:36-48`, alphabetical position per ruff isort rules) after the seq 01 helpers exist (same batch).
2. Rewrite `_clear_leftover_temp_files` (`:336-355`): keep the chunk-dir existence check, then iterate `leftover_temp_files(self._chunk_dir, stem)` with the unchanged unlink-and-log-continue loop; the file holds no file-name literal (REQ-002).
3. In `_write_chunk_files`, replace the manifest temp composition (`:543`) and the chunk temp composition (`:547`) with `temp_path_for(manifest_final)` and `temp_path_for(final_path)` (REQ-001).
4. Change the empty-rebuild retire call at `:531` to `cleanup_other_generations(self._chunk_dir, stem, None)`; the normal cleanup call at `:573` already passes the active id and stays (REQ-003).

### Method

Literal deletion replaced by helper calls; no control-flow change beyond the two swapped expressions and one argument (REQ-004).

### Details

`.tmp` must not remain anywhere in this module after the edit (AC-1 of the Plan, checked across `scripts/rag/ingestion/`); the module-size effect is slightly negative (three glob lines collapse into one call).

## Compatibility considerations

Names on disk identical, so `TestGenerationScopedLayout`, the atomic-write tests, `test_leftover_temp_removed_by_next_run` and the lifecycle tests pass unmodified (REQ-004); `check_contract_drift.py` clean.

## Security considerations

N/A: file-name composition refactor through already-imported helpers.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py -q` — green, unmodified assertions (Plan phases).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` — clean (Plan phase 4).

## Completion criteria

AC-1/AC-2/AC-3: the module contains no `.tmp` or generation-glob literal and no empty-string retire call; cleanup and temp naming route through the `pipeline_utils` helpers; kept tests unmodified and green.

## Out of Scope

The helper implementations and `keep` semantics (seq 01), the tests (seq 03), the docs sentence (seq 04), glob metacharacters in a stem (UNK-03), and the publish order (UNCHANGED).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | Call-site only changes, control flow preserved. Three globs replaced by the leftover_temp_files call, two temp compositions by temp_path_for, the retire call passes None per REQ-003. No .tmp literal remains in the module, checked across scripts/rag/ingestion excluding pycache, AC-1. Citations treated as shift-only, constructs verified. |
| 2 | Add or update tests per Validation plan (test row handled by seq 03) | Completed | 20261219-120144 | 20261219-120144 | Kept tests unmodified and green, 123 passed for test_chunk_splitter plus test_generation_lifecycle. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120144 | 20261219-120144 | ruff, mypy, module-size, and lint-imports green. Full batch gate recorded in seq 03. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by seq 04 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-001` (temp sites call the helper), `REQ-002` (leftover call site literal-free), `REQ-003` (retire call passes None), `REQ-004` (names on disk unchanged)
- **Source issue**: issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231510
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
