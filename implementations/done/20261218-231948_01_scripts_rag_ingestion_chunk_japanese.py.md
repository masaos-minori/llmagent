## Goal

Make `scripts/rag/ingestion/chunk_japanese.py` the single chunk-side home of the Sudachi vocabulary: `build_sudachi_tokenizer()` as the one construction seam (REQ-001), the only chunk-side Sudachi and resolver imports here (REQ-002), the SplitMode.C rationale stated once with the permitted mode recorded in the `Tokenizer` Protocol docstring (REQ-003), with `normalized_content` and chunk output unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_japanese.py` — add `build_sudachi_tokenizer` (new), move the `resolve_sudachi_dict_path` and `sudachipy.dictionary` imports here, extend the `Tokenizer` Protocol docstring (`:38-46`), and keep the single rationale comment at `_SPLIT_MODE_C` (`:49-51`).
- Companion files (own procedures in this Plan): `scripts/rag/ingestion/chunk_splitter.py` (seq 02), `tests/rag/ingestion/test_chunk_splitter.py` (seq 03).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: the inline construction is `sudachi_dict.Dictionary(dict=resolve_sudachi_dict_path())` and `sd_dict.create()` at `chunk_splitter.py:212-213`, with the Sudachi imports at `:28-29` and the duplicate rationale comment at `:210`; `chunk_japanese.py` holds the Protocols (`_Token` `:27`, `Tokenizer` `:38-46`, `mode: object` at `:46`), the sole rationale comment (`:49-51`) and `_SPLIT_MODE_C` (`:51`), and is the only consumer of `_tokenizer` and `_SPLIT_MODE_C` (single use at `:87`); `repository.py` keeps its independent lazy query-side wrapper (Plan Out-of-Scope).
- Failure timing is preserved: the factory is called from `ChunkSplitter.__init__` (via seq 02), so a dictionary failure still fails at construction (Plan Background).
- `check_evidence_freshness.py` reports all evidence paths unchanged at this cycle; no Plan correction needed.
- UNK-01 recommendation taken: no Sudachi type in the `Tokenizer` Protocol — the docstring names the only permitted value; typing `mode` with the Sudachi enum would leak a third-party type into the Protocol. UNK-02 (sharing with the query-side wrapper) and UNK-03 (compiled-build dictionary intent) stay owner questions; the factory forwards the resolver's value unchanged.
- Cross-plan relation: chunkrev013 (module split) starts from this adapter ownership (its Scope Dependency names this Plan). No other memo2-plan edits `chunk_japanese.py` except chunkrev003 (call sites) and chunkrev004 (docstring), both landed earlier. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 11. Sequencing dependency, not a conflict.

## Design decisions

- Factory function over patching a third-party class (Plan recommendation, UNK-01): tests replace `build_sudachi_tokenizer` (new) in the splitter module (one call per construction, countable) instead of monkeypatching `sudachipy.dictionary.Dictionary` globally (REQ-001, REQ-005 via seq 03).
- The rationale comment stays only next to `_SPLIT_MODE_C` in this module; the splitter copy is deleted by seq 02 (REQ-003).

## Alternatives considered

N/A: recording `mode` as the Sudachi enum type is recorded in the Plan (UNK-01) and rejected; sharing the query-side wrapper is UNK-02, out of scope.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_japanese.py`

### Procedure
1. Add `build_sudachi_tokenizer() -> Tokenizer`: import `resolve_sudachi_dict_path` (from `shared.runtime_paths`) and `sudachipy.dictionary` here, resolve the dictionary path and return `Dictionary(dict=...).create()` forwarding the resolver's value verbatim (REQ-001, REQ-002).
2. Extend the `Tokenizer` Protocol docstring (`:38-46`): the only permitted `mode` value is `_SPLIT_MODE_C`; keep `mode: object` as the signature (UNK-01 recommendation) (REQ-003).
3. Keep the existing rationale comment at `_SPLIT_MODE_C` (`:49-51`) as the single copy; the factory's docstring states the construction behavior (resolves the dictionary, fails like the inline build did) without restating the rationale (REQ-003).

### Method

One module-level factory plus two import moves plus docstring wording; no value changes — `_SPLIT_MODE_C` and the resolver call are untouched in behavior (REQ-004).

### Details

The module already imports `sudachipy.tokenizer` (`:17`) for the mode constant; adding `sudachipy.dictionary` here keeps all chunk-side Sudachi vocabulary in one module (REQ-002). The Protocol is structural, so `Dictionary(...).create()`'s return satisfies `Tokenizer` without an adapter.

## Compatibility considerations

`normalized_content` and chunk output unchanged: `TestJapaneseChunkOverlap` (`test_chunk_splitter.py:305`), the Japanese Markdown and merge tests and the `TokenizationError` propagation tests pass unmodified (REQ-004). The import-layer contract is unchanged (`rag.ingestion` already imports `shared.runtime_paths`; `lint-imports` contracts describe it — Plan Out-of-Scope names it only to say it does not move).

## Security considerations

N/A: construction-seam refactor; the resolver and dictionary values are unchanged.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green after the seq 03 retarget (Plan phase 2).
- Mutation check with evidence recorded and restore (shared with seq 03): forwarding a different dictionary argument in the factory fails the wiring test; calling the factory twice fails the injection test that counts calls (REQ-007).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py` — green (Plan phase 4).

## Completion criteria

- AC-1: `build_sudachi_tokenizer` (new) exists here and `ChunkSplitter.__init__` calls it once (via seq 02); Sudachi and the resolver are imported by exactly one chunk-side module (REQ-002).
- AC-2: the SplitMode.C rationale appears once in `scripts/rag/ingestion/`; the Protocol docstring names the permitted mode (REQ-003).
- AC-3: kept Japanese tests pass unmodified with identical output (REQ-004).

## Out of Scope

The split mode, dictionary and `ja_stop_pos` values (UNCHANGED), the query-side `_SudachiTokenizer` (UNK-02), `scripts/shared/runtime_paths.py`, lazy loading, and typing `mode` with the Sudachi enum (UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | build_sudachi_tokenizer added as the single chunk-side construction seam, the resolver and dictionary imports moved here, the Tokenizer docstring names the only permitted mode value with mode kept as object per the UNK-01 recommendation, the single rationale comment kept at _SPLIT_MODE_C. Deviation, the no-cast constraint could not hold under the CI mypy invocation, `sudachipy.Dictionary.create()` is typed as returning Any, so `no-any-return` reported the seam, and the return is now `cast(Tokenizer, ...)` with `cast` added to the typing import. The cast is the repo convention for this shape elsewhere, `scripts/rag/stages/search.py`. Green after the cast, and the mutation B check below still fails the boundary test through the cast. |
| 2 | Add or update tests per Validation plan (test row handled by seq 03) | Completed | 20261219-120144 | 20261219-120144 | Phase 1 pin green, TestSudachiResolverWiring and TestJapaneseChunkOverlap, 10 passed against unchanged code before the move. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120144 | 20261219-120144 | Mutation evidence recorded in seq 03 per shared REQ-007. The module is the only chunk-side module importing Sudachi and the resolver, AC-2 verified by scan. |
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
- **Requirement ID**: `REQ-001` (factory as the seam), `REQ-002` (single Sudachi-importing module), `REQ-003` (single rationale, Protocol docstring), `REQ-004` (output unchanged); shared mutation evidence under `REQ-007`
- **Source issue**: issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190209_chunkrev011_sudachi-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231948
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
