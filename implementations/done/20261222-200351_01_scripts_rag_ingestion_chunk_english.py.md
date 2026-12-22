## Goal

- Bind one local separator value in `_split_sentences_en` and express the size test as `len(sep)` with the join using the same value (REQ-001), removing the last `+ 1` size literal in the English path (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- One local constant and two expressions in `_split_sentences_en`; no tests added; no other module touched.

## Assumptions

- `UNK-01` (recommended option, needs owner confirmation): the join uses the new constant (the issue's Acceptance Criteria name "one separator value"); if the owner keeps the literal space in the join, only the size test changes.
- The separator value stays a space, so the change is behavior-preserving today: `+ 1` and `len(sep)` agree.
- "Fourth expression" is the plan's recorded reading: a site of the same quantity outside the archived plan's three-callback-set enumeration, not part of it.

## Design decisions

- N/A: single-function change completing the existing `len(sep)` convention (`scripts/rag/ingestion/chunk_english.py:51` (`sep`), `scripts/rag/ingestion/chunk_english.py:54` (`len`)); no new design.

## Alternatives considered

- Keeping the join as a literal space was rejected by the plan's recommended option (`UNK-01`), which binds one value read by both the size test and the join.

## Implementation
### Target file
`scripts/rag/ingestion/chunk_english.py`
### Procedure
- In `_split_sentences_en` (`scripts/rag/ingestion/chunk_english.py:98` (`_split_sentences_en`)), define one local separator constant (the space), replace the `+ 1` in the size test at `scripts/rag/ingestion/chunk_english.py:112` (`len`) with `len(sep)` of that constant, and make the join at `scripts/rag/ingestion/chunk_english.py:113` (`buf`) use the same constant.
### Method
- Expression-level changes only; the size test becomes `len(buf) + len(s) + len(sep) <= self._settings.max_chunk` and the join concatenates with the constant.
### Details
- Confirm after the change that no `+ 1` size literal remains in `scripts/rag/ingestion/chunk_english.py` (AC-2 grep); the sibling `fits` callback convention (`scripts/rag/ingestion/chunk_english.py:54` (`len`)) is reference only, not modified.

## Compatibility considerations

- `scripts/rag/ingestion/chunk_english.py` is 5,112 B against the 32,768 B size gate (headroom 27,656 B); one added line stays far below the gate — confirm at the gate run.
- `TestEnglishSentenceSplitRule` (`tests/rag/ingestion/test_chunk_splitter.py:2347` (`TestEnglishSentenceSplitRule`)) stays green unmodified; it is a reference file, not a modification target, and no `inspect.getsource` pins exist on this module.

## Security considerations

- N/A: no security surface.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Target file | Strategy | Tool / Command | Expected outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_english.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | Correction at execution: `chunk_english.py` is in the pyproject `[tool.coverage.run]` omit list, so diff-cover cannot measure its changed lines; the gate passes with the measured files only. The change is value-preserving (the separator stays a space), so no mutation check can distinguish it; verified by the existing pins staying green and the AC-2 grep |
| `scripts/rag/ingestion/chunk_english.py` | Static check (no `+ 1` size literal) | `rg -n "\+ 1" scripts/rag/ingestion/chunk_english.py` | AC-2: no match |
| Structure | Work item structure check | `uv run python tools/check_workitem_structure.py --file implementations/20261222-200351_01_scripts_rag_ingestion_chunk_english.py.md` | clean |

## Completion criteria

- The size test and the join read the same separator value (AC-1); the grep finds no `+ 1` size literal in the module and `TestEnglishSentenceSplitRule` stays green unmodified (AC-2).

## Out of Scope

- Other modules (issue constraint); the English sentence rule itself, which stays a deliberate second rule alongside `accumulate_items`; `chunk_overlap` behavior; no new tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the local separator constant, `len(sep)` size test, and join use | Completed | — | 20261222-211600 | `UNK-01` pending owner confirmation; proceeds under the recommended option (join uses the constant) Changed files: scripts/rag/ingestion/chunk_english.py |
| 2 | Run the validation sequence (`rules/toolchain.md`); no tests added by this row | Completed | 20261222-211600 | 20261222-211750 | includes the AC-2 grep check AC-2 grep no match; targeted pytest green (109 passed, TestEnglishSentenceSplitRule unmodified); ruff/mypy green; diff-cover N/A: chunk_english.py in pyproject coverage omit list (correction recorded); value-preserving change so no mutation check applies; UNK-01 proceeded under recommended option (join uses the constant); batch full suite run once in cycle 1 per memo3 |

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
- **Requirement ID**: `REQ-001` (one local separator value used by size test and join), `REQ-002` (no `+ 1` size literal remains)
- **Source issue**: issues/20261221-052003_chunkrev004_en-separator-length-literal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-191835_chunkrev004_en-separator-length-literal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200351
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`
