## Goal

Retarget `TestSudachiResolverWiring` to the new factory patch target and add `TestSudachiTokenizerSeam` (new) (factory output and injection by replacing the factory name in the splitter module) to `tests/rag/ingestion/test_chunk_splitter.py` (REQ-005), with the two mutation checks recorded here (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `tests/rag/ingestion/test_chunk_splitter.py` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: `TestSudachiResolverWiring` (`test_chunk_splitter.py:1206`) monkeypatches `rag.ingestion.chunk_splitter.resolve_sudachi_dict_path` (module attribute patch) and `sudachipy.dictionary.Dictionary` (global patch); after the seq 02 import deletion the first patch target must move to `rag.ingestion.chunk_japanese.resolve_sudachi_dict_path` because the resolver lookup happens inside the factory (Plan Background: the `Dictionary` patch keeps working because the call looks the name up at call time).
- The second wiring test (`test_init_default_core_when_unset_uncompiled`) pins the resolver's own default ("core" when unset and uncompiled) through the same patched `Dictionary`; it retargets the same way (REQ-005).
- Sequencing: the retarget and the seam tests land in the same commit as the seq 01/02 code edits (the old patch target disappears with them); the whole suite stays green at every commit in the batch (Plan phases 1-2). Phase 1 runs the current wiring tests and `TestJapaneseChunkOverlap` (`:305`) green before the move (Plan phase 1).
- This row is a Plan target row, not a companion (rows 1-2 of this Plan name the same test file only as "Related Tests"; the row's own responsibility is the test edit).

## Design decisions

- Injection via the factory name (Plan Tests): the injection test replaces `build_sudachi_tokenizer` as imported into `rag.ingestion.chunk_splitter` with a counting stub and patches no `sudachipy` symbol — this is the seam the Plan exists to create (REQ-005).
- `TestSudachiResolverWiring` keeps its assertions (resolver value forwarded verbatim to `Dictionary(dict=...)`) with only the patch target moved (REQ-005).

## Alternatives considered

N/A: the Plan fixed the two-class shape (Tests section); keeping global `sudachipy` patching is the pre-change state it rejects.

## Implementation
### Target file
`tests/rag/ingestion/test_chunk_splitter.py`

### Procedure
1. Run the phase-1 pin: `TestSudachiResolverWiring` and `TestJapaneseChunkOverlap` green against the current code (Plan phase 1).
2. Retarget both `TestSudachiResolverWiring` patch calls to `rag.ingestion.chunk_japanese.resolve_sudachi_dict_path`; keep the `sudachipy.dictionary.Dictionary` mock patch and the `assert_called_once_with(dict=sentinel)` assertions (REQ-005).
3. Add `TestSudachiTokenizerSeam` (new): (a) factory test — `build_sudachi_tokenizer()` returns an object whose `tokenize(text, _SPLIT_MODE_C)` output exposes `part_of_speech()` and `normalized_form()` on a Japanese sentence (real dictionary; REQ-005); (b) injection test — replace the factory name in `rag.ingestion.chunk_splitter` with a counting stub, construct a `ChunkSplitter`, and assert exactly one factory call and that the stub's return is stored as `_tokenizer`, with no patch of `sudachipy` (REQ-005).
4. Run the two mutation checks with evidence recorded and restore (Plan Tests): forwarding a different dictionary argument in the factory fails the wiring test; making the splitter call the factory twice fails the injection call-count assertion (REQ-007).

### Method

Patch-target retarget plus one new test class; `TestJapaneseChunkOverlap` (`:305`), `TestJapaneseMarkdownChunking`, `TestJapaneseMergeRegression` and the tokenization-error tests stay unmodified (REQ-004).

### Details

The factory test uses the real Sudachi dictionary available in the test environment (the existing Japanese tests already tokenize Japanese text); the injection test needs no dictionary at all — that is the point of the seam (REQ-005).

## Compatibility considerations

No production code changes in this row; the wiring tests keep their assertions throughout (REQ-005), and all kept tests pass unmodified (REQ-004 via seq 01/02).

## Security considerations

N/A: tests only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green at each phase step (Plan phases 1-2).
- Both mutation results recorded with restore confirmed clean (REQ-007, AC-4).
- `uv run pytest tests/rag/ingestion -q` — green (Plan phase 4, shared).

## Completion criteria

AC-4: the wiring tests pass against the factory patch target; the seam tests green; the wiring test fails under the wrong-argument mutation and the injection test fails under the double-call mutation; kept tests unmodified and green.

## Out of Scope

The factory and Protocol docstring (seq 01), the splitter import and construction edits (seq 02), the docs sentence (seq 04), and the query-side wrapper (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | Both patch targets retargeted to rag.ingestion.chunk_japanese.resolve_sudachi_dict_path, assertions kept. TestSudachiTokenizerSeam added, the factory test uses the real dictionary, the injection test replaces the factory name in the splitter module with a counting stub and patches no sudachipy symbol. Finding, the uncompiled pin reads the resolver module own globals so the retargeted delattr is hygiene only in test runs, existing behavior kept unchanged. |
| 2 | Add or update tests per Validation plan (this row is the test update) | Completed | 20261219-120144 | 20261219-120144 | 105 passed after the seq 01 and seq 02 edits, kept Japanese tests unmodified. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120145 | 20261219-120145 | Mutation A evidence, forwarding a different dictionary argument in the factory fails the wiring test. Mutation B evidence, a double factory call fails the injection call-count assertion, assert len 2 == 1, verified again after the cast was added at the seam. Restored from /tmp backup copies, suite re-green 105 passed. |
| 4 | N/A: test-only row, no documentation change | N/A | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-005` (retargeted wiring, factory and injection tests), `REQ-007` (mutation evidence); supports `REQ-004` via the kept unmodified tests
- **Source issue**: issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190209_chunkrev011_sudachi-vocabulary-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231948
- **Related target files**: `tests/rag/ingestion/test_chunk_splitter.py`
