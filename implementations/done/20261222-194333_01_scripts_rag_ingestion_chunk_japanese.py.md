## Goal

- Record the Japanese final-buffer drop in `finalize_buffer`'s empty-`result` branch through the host discard hook (REQ-001, the only unrecorded drop path; REQ-002, the `below_min_chunk` vocabulary choice).

## Scope
**Release unit**: N/A: not part of a release unit

- One `else` branch in `finalize_buffer`; the companion test file gains the `ja` pins (see Companion test files). Correction (Step 3e): the `_record_discard: Callable[[int, int], None]` hook contract annotation was added to `ChunkJapaneseMixin` mirroring `ChunkEnglishMixin` (with the `Callable` import), the root-cause fix for the mypy `attr-defined` error the new call produced.

## Assumptions

- REQ-002 (recommended option of `UNK-02`, needs confirmation) is recorded as an assumption, not a resolved fact: the recorded reason reuses the existing `below_min_chunk` vocabulary; the code fix lands either way, only the test string would change if the owner picks a distinct reason.
- Step 8b overlap judgment: `scripts/rag/ingestion/chunk_japanese.py` is shared with the frozen plan `plans/20261222-190904_chunkrev003_ja-buffer-none-normalization.md`; judged compatible — that plan changes `emit_and_overlap`, this document adds a branch in `finalize_buffer`, different callbacks, no dependency order required.
- The companion test file is shared with plans 20261222-190235 and 20261222-190904; judged compatible — different test classes (`TestDiscardLogging` / `TestDiscardOwnership` here, dropped-items arithmetic test and `TestJapaneseMergeRetention` there).

## Design decisions

- The drop is recorded through the existing `self._record_discard` hook contract (no signature change), consistent with the landed chunkrev009 ownership rule that `ChunkSplitter` owns the counters and every path records its drops.

## Alternatives considered

- N/A: single-function change confined to the missing `else` branch; the plan's Assumptions already bounded the vocabulary alternative.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_japanese.py`

### Procedure
- Add an `else` branch to the `elif result:` chain in `finalize_buffer` (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`)) that records the drop before returning.

### Method
- In the new branch, call `self._record_discard(1, len(buf[0]))`; the hook sets the reason (`below_min_chunk` per REQ-002), so the document adds no reason string in this file.

### Details
- The keep branch (`len(buf[0]) >= self._settings.min_chunk`, `scripts/rag/ingestion/chunk_japanese.py:199` (`min_chunk)`) and the merge branch (`scripts/rag/ingestion/chunk_japanese.py:201` (`result`)) are untouched; the new branch is reached only when the buffer is non-empty, below `min_chunk`, and `result` is empty.
- `process_file` logs the discard summary only when `self._discarded_count > 0` (`scripts/rag/ingestion/chunk_splitter.py:338` (`_discarded_count`)), reference only; the new record makes that gate reachable for the Japanese path.

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: add a `ja` case to `TestDiscardLogging` (`tests/rag/ingestion/test_chunk_splitter.py:1869` (`TestDiscardLogging`)) asserting a discard log record with reason `below_min_chunk` for a whole text under `min_chunk`, and a Japanese-path pin in `TestDiscardOwnership` (`tests/rag/ingestion/test_chunk_splitter.py:1824` (`TestDiscardOwnership`)) pinning `discarded_count == 1` and `discarded_chars == len(text)` through the same boundary contract.
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py`; existing pins stay green by construction (`TestJapaneseMergeRetention` pins the merge rule; the four `lang="en"` `TestDiscardLogging` tests are unaffected).

## Compatibility considerations

- N/A: behavior addition on an unreachable-otherwise path only; no existing pin observes the empty-`result` drop case (plan Step 2 reproduction returned `[]` with counters 0).

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | Correction at execution: `chunk_japanese.py` is in the pyproject `[tool.coverage.run]` omit list, so diff-cover cannot measure its changed lines; the gate passes with the measured files only. Branch behavior verified instead by the `ja` test plus mutation checks (3/3 caught) |
| Suppression/format gates | Gate run | `uv run python tools/run_validation_gates.py` | clean |

## Completion criteria

- The reproduction case (Japanese text shorter than `min_chunk`, no chunk yet) yields `discarded_count == 1`, `discarded_chars == len(text)`, and a discard log line (AC-1); the new pins pass (AC-2).

## Out of Scope

- The approximate item count on the code path (chunkrev009 Out-of-Scope); the character-total accounting owned by plan 20261222-190235; merge behavior itself; separator policy design; `chunk_splitter.py` (reference only, not modified).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the `else` branch in `finalize_buffer` | Completed | — | 20261222-210300 | REQ-002 is a recommended option pending owner confirmation (`UNK-01`); the fix lands under `below_min_chunk` meanwhile Changed files: scripts/rag/ingestion/chunk_japanese.py |
| 2 | Add companion test pins per Validation plan | Completed | 20261222-210230 | 20261222-210400 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-210400 | 20261222-210659 | targeted pytest green (107 passed); diff-cover N/A: chunk_japanese.py in pyproject coverage omit list (correction recorded); branch verified by 3/3 mutation checks; gates clean; batch full suite run once in cycle 1 per memo3 |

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
- **Requirement ID**: `REQ-001` (record the drop through the host hook), `REQ-002` (reuse the `below_min_chunk` vocabulary, recommended option)
- **Source issue**: issues/20261221-052000_chunkrev001_ja-discard-unrecorded-drop.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-194333
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_splitter.py`
