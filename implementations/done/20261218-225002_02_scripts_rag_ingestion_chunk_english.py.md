## Goal

Update the `accumulate_items` call site in `scripts/rag/ingestion/chunk_english.py` for the new parameter-less signature (REQ-002) and give the English callback set one separator constant whose length replaces the `+ 1` literal in `fits` (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_english.py` — `_merge_paragraphs_en` only.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan evidence: `fits` uses `+ 1` at `chunk_english.py:57`; `append_item` spells `"\n"` at `:60`; `emit_and_overlap` spells `"\n"` at `:80`; the `accumulate_items(non_empty, "\n", ...)` call starts at `:88`.
- The `+ 1` at `:111` is inside `_split_sentences_en` (the English sentence loop), which the Plan keeps out of scope for chunkrev004; it stays unchanged here.
- Landing order: this file's call site must change in the same batch as `chunk_utils.py` (seq 01) whose new `accumulate_items` signature it calls (Plan phase 2 edits the three files together); the characterization pin lives in seq 01's companion.
- Cross-plan overlap: `chunk_english.py` is also targeted by chunkrev004 (sentence loop) and chunkrev009 (discard counter ownership); both Scope Dependencies place them after this Plan. Sequencing dependency, not a conflict.

## Design decisions

- The separator becomes one local constant of `_merge_paragraphs_en` captured by the callback closures, matching how `merge_text_items` already uses `len(sep)` (Plan REQ-003, UNK-03 recommendation).

## Alternatives considered

N/A: the Plan fixed the local-constant form (UNK-03); keeping spelled literals was the rejected alternative.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_english.py`

### Procedure
1. In `_merge_paragraphs_en` (`:48`), bind one local separator constant `sep = "\n"` and use it in `append_item` (`:60`), `emit_and_overlap` (`:80`) and the `accumulate_items` call's former separator slot.
2. In `fits` (`:57`), replace `+ 1` with `+ len(sep)` (AC-3).
3. Drop the four positional arguments (`sep`, `min_chunk`, `max_chunk`, `chunk_overlap` values) from the `accumulate_items` call at `:88-93`, leaving `non_empty` and the keyword callbacks (REQ-002).

### Method
One function edited; callback bodies otherwise unchanged apart from the constant use; behavior byte-identical because `len(sep) == 1` equals the old literal.

### Details
`self._settings.min_chunk`, `max_chunk` and `chunk_overlap` remain read by the callbacks themselves (`:57`, `:80`); the deleted arguments were read by nothing (Plan Background).

## Compatibility considerations

`_merge_paragraphs_en` is called only from the English chunking path inside the same module; no signature change to any method (REQ-005). Chunk bytes are unchanged.

## Security considerations

N/A: internal helper call site only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` — green with unmodified assertions (Plan Validation plan; includes the English characterization and Markdown tests).
- `uv run pytest tests/rag/ingestion -q` after the batch, `uv run mypy scripts`, `uv run ruff check` — green.

## Completion criteria

- AC-1: `rg` shows the new `accumulate_items` argument list at this call site.
- AC-3: no `+ 1` separator literal remains in the English `fits` callback (the `_split_sentences_en` one stays out of scope).

## Out of Scope

`_split_sentences_en` (chunkrev004), the discard counter (chunkrev009), module placement (chunkrev013), accumulation rules and callback bodies.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | sep = '\n' local constant in _merge_paragraphs_en used by append_item, emit_and_overlap and fits (+ len(sep)); the four positional arguments dropped from the call. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No new tests here; the characterization pin in seq 01 covers this call site, green before and after. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | No '+ 1' separator literal remains in the English fits callback. Mutation recorded and restored: sep to '\n\n' failed the EN golden test. Batch gates green. |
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
- **Requirement ID**: `REQ-002` (call site rewritten), `REQ-003` (separator constant and length)
- **Source issue**: issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185450_chunkrev003_accumulate-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225002
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`
