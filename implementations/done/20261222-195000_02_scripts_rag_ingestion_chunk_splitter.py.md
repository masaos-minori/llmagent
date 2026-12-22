## Goal

- Make `_chunk_code` record `discarded_chars` from the dropped-item characters surfaced by the row 1 callback instead of the length diff, and state the dropped-items basis in the comment and the `_approx_discarded_block_count` docstring (REQ-002); pin the 5/30/5 sequence in the companion test (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Recording in `_chunk_code`, the comment at `scripts/rag/ingestion/chunk_splitter.py:459` (`exact`) and the docstring sentence at `scripts/rag/ingestion/chunk_splitter.py:476` (`discarded_chars`); the companion test file gains the regression test (see Companion test files).

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): the dropped-items accounting route; the wording written here assumes that semantics.
- Step 8b overlap judgments carried from the plan: `tests/rag/ingestion/test_chunk_splitter.py` is shared with the frozen plan `plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md` — judged compatible (this document adds an arithmetic test, that plan adds `ja` cases, different tests); `scripts/rag/ingestion/chunk_splitter.py` is shared with the frozen plan `plans/20261222-175438_ingestrev002_free-text-failure-reasons.md` — judged compatible (those changes are around failure classification, not `_chunk_code`). No dependency order required.
- The behavior addition is intended per the plan: separator-covered drops now record instead of being silently skipped by the old `diff > 0` guard.

## Design decisions

- The recording condition becomes "dropped characters > 0" (replacing `if diff > 0:` at `scripts/rag/ingestion/chunk_splitter.py:462` (`diff`)); single-block pins stay equal because for a single dropped item the dropped length equals the old diff.
- The approximate item count stays approximate; `_approx_discarded_block_count` (`scripts/rag/ingestion/chunk_splitter.py:468` (`_approx_discarded_block_count`)) is unchanged in behavior — only its docstring sentence is restated.

## Alternatives considered

- The net-of-separators restatement was rejected by the plan's recommended route (`UNK-01`); it would keep a biased number under a qualified label.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`
### Procedure
- In `_chunk_code` (`scripts/rag/ingestion/chunk_splitter.py:447` (`_chunk_code`)), pass an `on_discarded` callback to the `merge_text_items` call (`scripts/rag/ingestion/chunk_splitter.py:450` (`merge_text_items`)) that accumulates the surfaced dropped total, and record it through the existing `self._record_discard` hook with the existing approximate item count when any drop occurred.
- Replace the diff-based recording (`diff` at `scripts/rag/ingestion/chunk_splitter.py:461` (`diff`)) with the accumulated dropped total.
- Restate the comment at `scripts/rag/ingestion/chunk_splitter.py:459` (`exact`) and the docstring sentence at `scripts/rag/ingestion/chunk_splitter.py:476` (`discarded_chars`) to describe the dropped-items basis.
### Method
- The callback is per-drop: each call adds the dropped buffer's character length to an accumulator; recording happens once, after `merge_text_items` returns, only when the accumulated total is greater than 0.
### Details
- `process_file`'s gate (`scripts/rag/ingestion/chunk_splitter.py:338` (`_discarded_count`)) is unchanged; the change affects only what gets recorded, so a separator-covered drop now reaches the log gate (reference only, not modified).

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: add the dropped-items regression test for the blocks 5/30/5 sequence (separator `"\n\n"`, `min_chunk=10`, `max_chunk=18`) asserting `_discarded_chars == 5`, placed in `TestDiscardOwnership` (`tests/rag/ingestion/test_chunk_splitter.py:1824` (`TestDiscardOwnership`)) or `TestDiscardLogging` per the existing class structure, as the plan's row 3.
  - Validation: targeted `uv run pytest tests/rag/ingestion/test_chunk_splitter.py`; the existing pins stay green unmodified — `tests/rag/ingestion/test_chunk_splitter.py:1843` (`_discarded_chars`) `== 4` and `:1849` (`_discarded_chars`) `== 3` single-block drops, and `test_T_003_short_code_block_logs_discard` at `tests/rag/ingestion/test_chunk_splitter.py:1953` (`test_T_003_short_code_block_logs_discard`).

## Compatibility considerations

- `scripts/rag/ingestion/chunk_splitter.py` is close to the module-size gate (1,520 B headroom, 31,248 B); the change replaces an existing computation rather than adding a block, roughly 3 net lines — `check_module_size.py` confirms at the gate run; if it would exceed, fold the comment lines rather than grow the file.
- `scripts/rag/ingestion/chunk_utils.py` is the row 1 file of the same plan (reference here, modified there); this document does not touch it. No `tools/`, `db/`, or `mcp_servers/` consumer reads `discarded_chars`.

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| Companion pins | Unit | `uv run pytest tests/rag/ingestion/test_chunk_utils.py` | AC-2, pins green unmodified |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | Correction at execution: `chunk_splitter.py` is in the pyproject `[tool.coverage.run]` omit list, so diff-cover cannot measure its changed lines; the gate passes with the measured files only. Recording branch verified instead by the regression test plus mutation checks (3/3 caught) |
| Imports | Import contract | `uv run lint-imports` | 10 kept, 0 broken |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-195000_02_scripts_rag_ingestion_chunk_splitter.py.md` | clean |

## Completion criteria

- The 5/30/5 reproduction case records 5 dropped characters and the guard no longer suppresses a real drop (AC-1); the new regression test passes and the existing pins stay green unmodified (AC-2).

## Out of Scope

- The approximate discarded-item count (stays approximate per the landed chunkrev009 ownership rule); separator policy design; the Japanese unrecorded drop (plan 20261222-185632 owns it); `merge_text_items` merging behavior itself; the docs sentence owned by plan row 4.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the callback recording in `_chunk_code` and restate the comment/docstring | Completed | — | 20261222-211400 | `UNK-01` pending owner confirmation; proceeds under the recommended option Changed files: scripts/rag/ingestion/chunk_splitter.py |
| 2 | Add the companion regression test per Validation plan | Completed | 20261222-211400 | 20261222-211600 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-211600 | 20261222-212100 | includes `lint-imports`, module-size gate, diff-cover `--fail-under=90` targeted pytest green (148 passed); ruff/mypy/lint-imports green (10 kept, 0 broken); diff-cover N/A: chunk_splitter.py in pyproject coverage omit list (correction recorded); wiring verified by 3/3 mutation checks; module-size headroom OK; batch full suite run once in cycle 1 per memo3 |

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
- **Requirement ID**: `REQ-002` (record from surfaced dropped characters, state the basis), `REQ-003` (regression test pins the 5/30/5 sequence)
- **Source issue**: issues/20261221-052001_chunkrev002_code-discard-chars-inexact.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195000
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
