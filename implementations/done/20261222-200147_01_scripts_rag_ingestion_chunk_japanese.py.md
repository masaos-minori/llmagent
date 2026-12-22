## Goal

- Normalize the Japanese emit-path flush to `buf[1] or None` so all four flush sites normalize identically (REQ-001); the companion test pins the documented pair shape (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- One expression change in `emit_and_overlap`; the companion test file gains one pin (see Companion test files).

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): normalize at the flush site rather than restate the docstrings around the single payload-boundary coercion; if the owner picks the other option, this code change is withdrawn and only the docstrings change.
- Step 8b overlap judgments carried from the plan: `scripts/rag/ingestion/chunk_japanese.py` is shared with the frozen plan `plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md` — judged compatible (that plan adds a hook call in `finalize_buffer`, this document changes `emit_and_overlap`, different callbacks); `tests/rag/ingestion/test_chunk_splitter.py` is shared with the frozen plans `plans/20261222-185632_chunkrev001_ja-discard-unrecorded-drop.md` and `plans/20261222-190235_chunkrev002_code-discard-chars-inexact.md` — judged compatible (three different test classes; this document adds to `TestJapaneseMergeRetention` only). No dependency order required.
- The change is behavior-preserving for stored output only; the in-memory pair shape for a stopword-only merged buffer changes from `""` to `None` (plan assumption, no existing pin observes it).

## Design decisions

- Normalization is applied at the flush site, not inside `append_item`, which keeps its `""` working values (plan decision).
- The payload boundary keeps its `or None` coercion unchanged (`scripts/rag/ingestion/chunk_splitter.py:664` (`norm_content`), reference only).

## Alternatives considered

- Restating the docstrings around the single coercion point was rejected by the plan's recommended option (`UNK-01`); it would weaken a stated invariant to match one site.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_japanese.py`
### Procedure
- Change the append in `emit_and_overlap` (`scripts/rag/ingestion/chunk_japanese.py:165` (`emit_and_overlap`)) at `scripts/rag/ingestion/chunk_japanese.py:170` (`result`) to normalize the normalized element as `buf[1] or None`, matching the other three flush sites. Correction at execution: the recorded line references shifted by +3 (now `:168`/`:173`) because plan 20261222-185632 landed its `Callable` contract declaration in the same file earlier in the execution sequence; constructs verified, change applied at the same append.
### Method
- Expression-level change only; the pair is appended as `(buf[0], buf[1] or None)`.
### Details
- The three sites that already normalize are left untouched: `place_oversized` (`scripts/rag/ingestion/chunk_japanese.py:149` (`place_oversized`), `scripts/rag/ingestion/chunk_japanese.py:157` (`buf`)), `short_tail` (`scripts/rag/ingestion/chunk_japanese.py:181` (`short_tail`), `scripts/rag/ingestion/chunk_japanese.py:190` (`result`)), `finalize_buffer` (`scripts/rag/ingestion/chunk_japanese.py:193` (`finalize_buffer`) and `scripts/rag/ingestion/chunk_japanese.py:200` (`result`)).
- The docstrings stating the `None` contract — `_split_into_ja_sentences` (`scripts/rag/ingestion/chunk_japanese.py:85` (`_split_into_ja_sentences`)) and `_merge_ja_sentence_pairs` (`scripts/rag/ingestion/chunk_japanese.py:117` (`_merge_ja_sentence_pairs`)) — are not edited; the change makes the module obey them. `append_item` (`scripts/rag/ingestion/chunk_japanese.py:130` (`append_item`)) is not edited.
- `scripts/rag/ingestion/chunk_splitter.py` passes the pairs through unchanged (`scripts/rag/ingestion/chunk_splitter.py:530` (`norm`), `scripts/rag/ingestion/chunk_splitter.py:440` (`pairs`)) and is reference only, not modified.

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: add one pin in `TestJapaneseMergeRetention` (`tests/rag/ingestion/test_chunk_splitter.py:513` (`TestJapaneseMergeRetention`)) asserting the normalized element is `None`, not `""`, for a merged stopword-only pair emitted through `emit_and_overlap` (the plan's row 2, REQ-002).
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_chunk_utils.py`; existing pins stay green, including the heading-path empty-string pin `tests/rag/ingestion/test_chunk_splitter.py:2311` (`normalized`), which the change does not touch.

## Compatibility considerations

- `scripts/rag/ingestion/chunk_japanese.py` is 9,417 B against the 32,768 B size gate (headroom 23,351 B); the change replaces one expression, so the gate stays green — confirm at the gate run.
- No `tools/`, `db/`, or `mcp_servers/` consumer reads the pair normalized element; stored output is unchanged because the payload boundary already coerced `""` to `None`.

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | Correction at execution: `chunk_japanese.py` is in the pyproject `[tool.coverage.run]` omit list, so diff-cover cannot measure its changed lines; the gate passes with the measured files only. Expression verified instead by the new pin plus a mutation check (1/1 caught) |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-200147_01_scripts_rag_ingestion_chunk_japanese.py.md` | clean |

## Completion criteria

- All four flush sites normalize identically (AC-1); the new pin passes and `test_chunk_splitter.py` and `test_chunk_utils.py` stay green (AC-2).

## Out of Scope

- The normalized-token integrity of overlap tails (issue Out-of-Scope); the payload schema; `append_item`'s internal `""` working values; the Japanese `min_chunk` drop recording owned by plan 20261222-185632; `chunk_splitter.py` (reference only, not modified).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the `buf[1] or None` change in `emit_and_overlap` | Completed | — | 20261222-211500 | `UNK-01` pending owner confirmation; proceeds under the recommended option Changed files: scripts/rag/ingestion/chunk_japanese.py |
| 2 | Add the companion pair-shape pin per Validation plan | Completed | 20261222-211500 | 20261222-211600 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-211600 | 20261222-211900 | targeted pytest green (149 passed, pins incl. heading-path pin unmodified); ruff/mypy green; diff-cover N/A: chunk_japanese.py in pyproject coverage omit list (correction recorded); expression verified by mutation check (1/1 caught); line refs shifted +3 by earlier plan 185632 landing (correction recorded); UNK-01 proceeded under recommended option; batch full suite run once in cycle 1 per memo3 |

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
- **Requirement ID**: `REQ-001` (normalize the emit-path flush at the flush site), `REQ-002` (pin the documented pair shape)
- **Source issue**: issues/20261221-052002_chunkrev003_ja-buffer-none-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-190904_chunkrev003_ja-buffer-none-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200147
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `tests/rag/ingestion/test_chunk_splitter.py`
