## Goal

Remove the parameters `accumulate_items` and `_split_overlong` never read in `scripts/rag/ingestion/chunk_utils.py` (REQ-001), and pin byte-identical output with the companion characterization test (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_utils.py` — `accumulate_items` loses `sep`, `min_chunk`, `max_chunk`, `chunk_overlap`; `_split_overlong` loses `sep`; the `merge_text_items` call and the `_split_overlong` call inside it; both docstrings.
- Companion test file: `tests/rag/ingestion/test_chunk_utils.py` — new characterization class plus rewritten calls (Plan row 4, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the four positional parameters at `chunk_utils.py:23-27`, `_split_overlong(item, sep, max_chunk)` at `:73`, the inner calls inside `merge_text_items` (`:98`, the `_split_overlong` call in its `segment_oversized` at `:124`), and the test file holds exactly six `accumulate_items` and two `_split_overlong` calls.
- `check_evidence_freshness.py` flagged only `pipeline_utils.py` (a Reference File: `compute_chunk_generation_id`, re-verified at line 117); no Plan correction needed.
- Landing order: the Plan's phase 2 edits this file together with `chunk_english.py` and `chunk_japanese.py` (seq 02, 03). Land seq 01, 02 and 03 in one batch and run `uv run pytest tests/rag/ingestion -q` only after all three signatures and call sites match, otherwise the intermediate state fails to import.
- Cross-plan overlap: `chunk_utils.py` is also targeted by chunkrev004; its Scope Dependency states it starts from this signature. Sequencing dependency, not a conflict; `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 3.
- `merge_text_items`'s signature is unchanged (it uses all four values); its `fits` already uses `len(sep)` (Plan Background).

## Design decisions

- Delete the unused parameters instead of passing the limits into the callbacks (Plan UNK-01 recommendation; the callbacks read the limits from `self._settings` or the closure).
- The characterization test records exact expected lists from the current code before any edit (Plan UNK-02 resolution), so byte identity is pinned by data, not by review.

## Alternatives considered

N/A: UNK-01's alternative (callbacks receive the limits) touches all 24 callbacks and is recorded and rejected in the Plan.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_utils.py`

### Procedure
1. Before editing the code, add the companion characterization test (see Companion test files) and run it green against the current code (Plan phase 1).
2. Change `accumulate_items` (`:22-38`) to `(items, *, fits, append_item, segment_oversized, place_oversized, should_emit, emit_and_overlap, short_tail, finalize_buffer, initial_buffer)` and `_split_overlong` (`:73`) to `(item, max_chunk)`; update the two inner calls in `merge_text_items` (the `accumulate_items` call and the `segment_oversized`-side `_split_overlong` call at `:124`).
3. Rewrite both docstrings so no wording implies the loop enforces the removed numbers; `accumulate_items` keeps naming its callback axes (REQ-001).

### Method
Signature subtraction plus call-site updates inside the same module; no callback body, order or name changes; `merge_text_items`'s signature stays (REQ-005).

### Details
- `ruff check --select ARG` is not part of the enforced select set (`E, W, F, I, UP, BLE001`); AC-2 is proven by the explicit `--select ARG` run, which must report no finding for the two functions' parameters while the callback-protocol findings stay (Plan Background: 13 findings before, 8 expected after for this file's callback parameters).
- Sequencing caveat: call sites in `chunk_english.py` and `chunk_japanese.py` are updated by sibling documents seq 02 and 03 in the same batch (Assumptions).

### Companion test files
- `tests/rag/ingestion/test_chunk_utils.py`
  - Procedure: Add `TestAccumulateOutputCharacterization` (new): `merge_text_items` (code path, separator `"\n\n"`), `_merge_paragraphs_en` and `_merge_ja_sentence_pairs` through a real `ChunkSplitter`; each corpus exercises a fitting run, an overflow with overlap, an oversized item and a short tail; record exact expected lists from the current code first (REQ-004). Rewrite the six `accumulate_items` and two `_split_overlong` calls without touching any expectation (REQ-002).
  - Validation: characterization green before and after the code edit; `uv run pytest tests/rag/ingestion/test_chunk_utils.py -q` green; mutation check with evidence recorded and restore: change a separator constant in one path and the characterization test fails (REQ-006, AC-4).

## Compatibility considerations

Chunk output is byte-identical (REQ-004), so the generation id computed from chunk content is unchanged; no external caller of the two functions exists outside this module and the two mixin modules plus tests (Plan Design: no new import edge, no importlinter change).

## Security considerations

N/A: internal helper signatures only.

## Rollback considerations

N/A: revert the commit (the characterization test makes accidental output drift visible either way).

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_utils.py -q` — green (Plan Validation plan).
- `uv run pytest tests/rag/ingestion -q` after seq 02/03 edits — green.
- `uv run ruff check --select ARG scripts/rag/ingestion/chunk_utils.py` — no finding for `accumulate_items` or `_split_overlong` parameters (AC-2).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (AC-5).

## Completion criteria

- AC-1: `rg` shows only new argument lists at all call sites, and both functions read every parameter they declare.
- AC-2: the explicit `--select ARG` run is clean for the two functions' parameters.
- AC-4: characterization test green before and after; mutation result recorded.

## Out of Scope

Accumulation rules, callback bodies, names or order; `merge_text_items`'s signature; passing limits into the callbacks (UNK-01 rejected); enabling ruff ARG in the select set; the English sentence loop (chunkrev004); `chunk_splitter.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | accumulate_items now (items, *, callbacks..., initial_buffer); _split_overlong now (item, max_chunk); inner calls updated; both docstrings rewritten so no wording implies the loop enforces the removed numbers. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_utils.py`) | Completed | 20261219-084959 | 20261219-084959 | TestAccumulateOutputCharacterization green before and after. Golden lists recorded from actual runs; the hand-traced JA overlap segment was corrected to ('p'*20 + ' tail', None). Six accumulate_items and two _split_overlong test calls rewritten without changing expectations. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | Finding: --select ARG reports 9 findings before the edit (5 belong to the two in-scope functions, 4 are out-of-scope callback parameters) and 4 after; the plan's 13-before/8-after numbers are stale. Mutations recorded and restored: EN sep to '\n\n' failed the EN golden, JA sep width change failed the JA golden. Batch gates green (seq 01/02/03 landed together). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by the chunkrev004 procedure (seq 04 row of this batch). |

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
- **Requirement ID**: `REQ-001` (drop unused parameters), `REQ-002` (call sites rewritten), `REQ-005` (public signatures outside the two functions unchanged); via the companion row also `REQ-004` (byte-identical characterization), `REQ-006` (mutation evidence)
- **Source issue**: issues/20261215-004503_chunkrev003_accumulate-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185450_chunkrev003_accumulate-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225002
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`, `tests/rag/ingestion/test_chunk_utils.py`
