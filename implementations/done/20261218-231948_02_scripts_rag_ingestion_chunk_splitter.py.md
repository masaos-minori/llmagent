## Goal

Edit `scripts/rag/ingestion/chunk_splitter.py` to build the tokenizer through the `chunk_japanese` factory instead of inline (REQ-001), drop its Sudachi and resolver imports (REQ-002), and delete the duplicate SplitMode.C rationale comment (REQ-003), keeping construction-time failure behavior identical (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — the tokenizer construction in `__init__` (`:210-213`) and the Sudachi-related imports (`:28-29`).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: `__init__` builds `sudachi_dict.Dictionary(dict=resolve_sudachi_dict_path())` at `:212` and assigns `sd_dict.create()` to `self._tokenizer` at `:213`, with the duplicate rationale comment at `:210` and the imports `resolve_sudachi_dict_path` (`:28`) and `sudachipy.dictionary` (`:29`); the `Tokenizer` annotation import from `chunk_japanese` stays (REQ-002 permits it).
- Failure timing: the factory call stays inside `__init__`, so a dictionary failure still raises at construction exactly as the inline build does (Plan Background).
- The Plan's Step 2 correction is honored: the Issue's import line references match the current lines 28-29; the Issue's unexecuted measurements (0.063 s, 69.8 MB) are not needed.
- Landing order: the factory this file calls is added by the seq 01 procedure in the same batch; chunkrev013 (module split) starts from this adapter ownership later. Cross-plan overlap on this file (11 Frozen Plans); earlier procedures in this batch touched its imports, skip branch and digest neighbors. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 11. Sequencing dependency, not a conflict.

## Design decisions

- Call the factory, delete the imports (Plan recommendation): the module keeps `Tokenizer` as an annotation only; all Sudachi vocabulary moves to `chunk_japanese.py` (REQ-002). Tests can replace the factory name imported into this module — the plan's injection design relies on the import style (`from rag.ingestion.chunk_japanese import build_sudachi_tokenizer` stays a name lookup at call time from this module's namespace).

## Alternatives considered

N/A: keeping the inline build is the pre-change state the Plan rejects; no alternative recorded beyond it.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Delete the two imports `resolve_sudachi_dict_path` (`:28`) and `sudachipy.dictionary as sudachi_dict` (`:29`); add `build_sudachi_tokenizer` to the existing `from rag.ingestion.chunk_japanese import (...)` block (alphabetical position per ruff isort rules) (REQ-001, REQ-002).
2. Replace the inline construction (`:212-213`) with `self._tokenizer: Tokenizer = build_sudachi_tokenizer()` called once in `__init__` (REQ-001).
3. Delete the duplicate SplitMode.C rationale comment at `:210` (REQ-003); no replacement text — the single copy lives next to `_SPLIT_MODE_C` in `chunk_japanese.py`.

### Method

Two imports removed, one added, two statements replaced by one call, one comment deleted; construction-time failure behavior unchanged (REQ-004).

### Details

Keep the `Tokenizer` import used by the annotation; ruff F401 settles any leftover unused import. The module-size effect is slightly negative (three lines removed).

## Compatibility considerations

Chunk output and `normalized_content` unchanged (REQ-004); `TestJapaneseChunkOverlap`, the Japanese Markdown and merge tests and the tokenization-error tests pass unmodified; `TestSudachiResolverWiring` is retargeted by seq 03 in the same batch (its current patch target `chunk_splitter.resolve_sudachi_dict_path` disappears with this edit, so seq 02 and seq 03 land in one commit).

## Security considerations

N/A: construction refactor through an internal factory; resolver and dictionary values unchanged.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green together with the seq 03 retarget (Plan phase 2).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `PYTHONPATH=scripts uv run lint-imports` — green (Plan phase 4).

## Completion criteria

AC-1/AC-2: `__init__` calls `build_sudachi_tokenizer()` once; the module imports neither `sudachipy` nor `resolve_sudachi_dict_path`; the rationale comment appears once in `scripts/rag/ingestion/`.

## Out of Scope

The factory implementation and Protocol docstring (seq 01), the tests (seq 03), the docs sentence (seq 04), the split mode and dictionary values (UNCHANGED), and the query-side wrapper (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | The two Sudachi imports deleted, build_sudachi_tokenizer added to the chunk_japanese import block, the inline construction replaced by one call in __init__, the duplicate rationale comment deleted with no replacement. The rationale appears once in scripts/rag/ingestion, AC-2, failure timing unchanged. |
| 2 | Add or update tests per Validation plan (test row handled by seq 03) | Completed | 20261219-120144 | 20261219-120144 | Kept tests unmodified, 105 passed with the seq 03 retarget in the same batch. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120144 | 20261219-120144 | ruff, mypy, module-size, and lint-imports green, the Tokenizer annotation import kept per REQ-002. |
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
- **Requirement ID**: `REQ-001` (call the factory once), `REQ-002` (no Sudachi or resolver import here), `REQ-003` (duplicate comment deleted), `REQ-004` (failure timing and output unchanged)
- **Source issue**: issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190209_chunkrev011_sudachi-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231948
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`
