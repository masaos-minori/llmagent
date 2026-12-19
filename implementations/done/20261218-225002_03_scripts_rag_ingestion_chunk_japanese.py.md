## Goal

Update the `accumulate_items` and `_split_overlong` call sites in `scripts/rag/ingestion/chunk_japanese.py` for the new signatures (REQ-002) and give the Japanese callback set one separator constant whose length replaces the `+ 1` literal in `fits` (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_japanese.py` — `_merge_ja_sentence_pairs` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan evidence: `fits` uses `+ 1` at `chunk_japanese.py:112`; the `_split_overlong(item[0], " ", self._settings.max_chunk)` call at `:130`; the `accumulate_items(pairs, " ", ...)` call starts at `:193` with the separator slot at `:195`.
- The separator is additionally spelled as `" "` inside the same callback set at `:119-120` (`append_item`), `:158` and `:161` (`emit_and_overlap`'s `start_next_buf` calls) and `:189-190` (`finalize_buffer`); the Plan's Scope ("call sites and the separator-length literal") covers replacing these spellings with the constant. The `" ".join` at `:100` belongs to a different function and stays.
- Landing order: this file's call sites change in the same batch as `chunk_utils.py` (seq 01); the characterization pin lives in seq 01's companion (Plan phase 2 edits the three files together).
- Cross-plan overlap: `chunk_japanese.py` is also targeted by chunkrev011 (sudachi vocabulary split); its Scope starts from this Plan's call-site shape. Sequencing dependency, not a conflict.

## Design decisions

- One local separator constant per callback set captured by the closures (Plan REQ-003, UNK-03 recommendation), mirroring `merge_text_items`'s `len(sep)` usage.

## Alternatives considered

N/A: the Plan fixed the local-constant form (UNK-03).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_japanese.py`

### Procedure
1. In `_merge_ja_sentence_pairs` (`:102`), bind one local separator constant `sep = " "`.
2. In `fits` (`:112`), replace `+ 1` with `+ len(sep)` (AC-3).
3. Use the constant in `append_item` (`:119-120`), `emit_and_overlap` (`:158`, `:161`) and `finalize_buffer` (`:189-190`) in place of the spelled `" "`.
4. Drop the four positional arguments from the `accumulate_items` call at `:193-197` (separator slot `:195` included), leaving `pairs` and the keyword callbacks; change `_split_overlong(item[0], " ", self._settings.max_chunk)` at `:130` to `_split_overlong(item[0], self._settings.max_chunk)` (REQ-002).

### Method
One function edited; callback bodies unchanged apart from constant use and the shortened `_split_overlong` call; byte-identical because `len(sep) == 1` equals the old `+ 1` literal.

### Details
`segment_oversized` (`:123`) keeps its role: only its inner `_split_overlong` call loses the separator argument. `self._settings` reads stay in the callbacks themselves.

## Compatibility considerations

`_merge_ja_sentence_pairs` is called only from the Japanese chunking path in the same module; no method signature changes (REQ-005). Chunk bytes are unchanged.

## Security considerations

N/A: internal helper call sites only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green with unmodified assertions (Japanese characterization and regression tests included; Plan Validation plan).
- `uv run pytest tests/rag/ingestion -q` after the batch, `uv run mypy scripts`, `uv run ruff check` — green.

## Completion criteria

- AC-1: `rg` shows the new argument lists at both call sites.
- AC-3: no `+ 1` separator literal remains in the Japanese `fits` callback.

## Out of Scope

The tokenizer and vocabulary usage (chunkrev011), module placement (chunkrev013), accumulation rules and callback bodies, the `" ".join` helper at `:100`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | sep = ' ' local constant in _merge_ja_sentence_pairs used by fits (+ len(sep)), append_item, emit_and_overlap, short_tail; the _split_overlong and start_next_buf calls and the accumulate_items call updated. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No new tests here; the characterization pin in seq 01 covers this call site, green before and after. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | Mutation recorded and restored: JA sep to two spaces failed the JA golden test. Full tests/rag/ingestion green after all three files landed; ruff clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by the chunkrev004 procedure (seq 04 of this batch). |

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
- **Requirement ID**: `REQ-002` (call sites rewritten), `REQ-003` (separator constant and length)
- **Source issue**: issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185450_chunkrev003_accumulate-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225002
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`
