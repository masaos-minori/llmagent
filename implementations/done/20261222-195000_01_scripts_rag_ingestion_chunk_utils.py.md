## Goal

- Surface the dropped-buffer character lengths from `merge_text_items` through a new optional `on_discarded` (new) callback at its two existing drop sites (REQ-001, the dropped-items accounting surface).

## Scope
**Release unit**: N/A: not part of a release unit

- One optional parameter and its calls at the two drop sites in `merge_text_items`; merging behavior is unchanged. The existing pins stay green unmodified. Correction (Step 3b): the row originally added no tests, but this document's own Validation plan requires the new callback-call branches to be diff-cover covered, which no existing test can satisfy; six callback-coverage tests (`TestOnDiscardedCallback`) were added in `tests/rag/ingestion/test_chunk_utils.py` during execution.

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): the dropped-items accounting route proceeds; the net-of-separators restatement is the alternative if the owner decides otherwise.
- Step 8b overlap judgment: `scripts/rag/ingestion/chunk_utils.py` is shared with the frozen plan `plans/20261222-192111_chunkrev005_merge-docstring-invariant.md`; judged compatible — that plan changes only the docstring's first sentence, this document adds the callback and its call sites, different parts of the same function, no dependency order required.
- The optional trailing parameter keeps every positional call site green (`tests/rag/ingestion/test_chunk_utils.py:13` (`merge_text_items`)).

## Design decisions

- Optional trailing parameter, not a return-shape change, so all `test_chunk_utils.py` pins stay green unmodified (the plan's recorded design decision).

## Alternatives considered

- Returning a tuple was rejected on pin-breakage grounds; the net-of-separators restatement is pending the `UNK-01` owner decision.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_utils.py`
### Procedure
- Add the optional `on_discarded` (new) parameter to `merge_text_items` (`scripts/rag/ingestion/chunk_utils.py:96` (`merge_text_items`)), default `None`, and call it with the dropped buffer's character length at the two existing drop sites.
### Method
- In `place_oversized`, call the callback for the short buffer before the drop return at `scripts/rag/ingestion/chunk_utils.py:129` (`pieces`); in `finalize_buffer` (`scripts/rag/ingestion/chunk_utils.py:141` (`finalize_buffer`)), add the `else` branch to the `elif result:` chain at `scripts/rag/ingestion/chunk_utils.py:146` (`result`) and call the callback there for the empty-`result` drop.
- Type the callback with `Callable` (`scripts/rag/ingestion/chunk_utils.py:11` (`Callable`), already imported), confirm at implementation.
### Details
- The contract docstring at `scripts/rag/ingestion/chunk_utils.py:103` (`min_chunk`) is not modified by this document; its size-invariant qualification is owned by plan 20261222-192111. Merging behavior is unchanged per the plan's constraint.

## Compatibility considerations

- Consumer scan: the only production caller is `scripts/rag/ingestion/chunk_splitter.py:450` (`merge_text_items`); test consumers call it positionally without the new parameter; the English and Japanese merges use `accumulate_items` directly, not `merge_text_items`, so they are unaffected.

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_utils.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_utils.py` | AC-2, pins green unmodified |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | new callback-call branches covered |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-195000_01_scripts_rag_ingestion_chunk_utils.py.md` | clean |

## Completion criteria

- The callback fires at both drop sites, so the plan's blocks 5/30/5 reproduction surfaces 5 dropped characters through this helper when combined with row 2's recording (AC-1); the `test_chunk_utils.py` pins stay green unmodified (AC-2).

## Out of Scope

- The recording side in `_chunk_code` (row 2, plan 20261222-190235); the approximate item count; `merge_text_items` merging behavior itself; the docstring size-invariant wording owned by plan 20261222-192111.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the `on_discarded` (new) parameter and the two drop-site calls | Completed | 20261222-202254 | 20261222-203000 | `UNK-01` pending owner confirmation; proceeds under the recommended option Changed files: scripts/rag/ingestion/chunk_utils.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); no tests added by this row, pins stay green | Completed | 20261222-203100 | 20261222-210000 | ruff/mypy green (mypy file-level 2 errors are pre-existing at HEAD, out of CI scan scope); targeted + full filtered suite passed (20335 passed, 1 skipped); 6 callback-coverage tests added per correction; 4/4 mutation checks caught; diff-cover 100%; all fast gates pass |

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
- **Requirement ID**: `REQ-001` (optional dropped-buffer callback at the two existing drop sites)
- **Source issue**: issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195000
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`
