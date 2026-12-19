## Goal

Rewrite the `accumulate_items` docstring in `scripts/rag/ingestion/chunk_utils.py` so it names the paths the loop owns and states that the English sentence split is a separate rule (REQ-001), removing the claim that no other loop exists.

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_utils.py` — the `accumulate_items` docstring only.
- Related test file (not a Plan row, no new test here): `tests/rag/ingestion/test_chunk_utils.py` exercises this function and must pass unmodified.

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the docstring at `chunk_utils.py:39-50` states "no path re-implements the loop" (line 44-45) while `_split_sentences_en` (`chunk_english.py:105-118`) carries a separate greedy loop, reachable for oversized paragraphs.
- `check_evidence_freshness.py` flagged `tools/check_docstrings_baseline.txt` as changed since the evidence revision; re-verified: the checker covers module docstrings only (the file lists module-level entries such as "rag/ingestion/chunk_english.py missing separator"), and this Plan edits function docstrings, so the Plan claim that the baseline is unaffected still holds.
- Landing order: the chunkrev003 procedures (`implementations/20261218-225002_01/02/03_...`) already rewrite this docstring as part of the signature change; the Plan's Scope Dependency says this Plan "edits the same accumulate_items docstring" after that Plan. Edit against the post-chunkrev003 wording (Plan Dependency line).
- Cross-plan overlap: `chunk_utils.py` is also targeted by chunkrev013 (module split), whose Scope starts from this Plan's docstring. Sequencing dependency, not a conflict.

## Design decisions

- Docstring-only edit (Option 1, the Plan's taken recommendation): the loop's ownership claim is narrowed to the three paths that call it, and the English sentence split is named as a deliberate second rule rather than hidden (REQ-001, UNK-01).

## Alternatives considered

N/A: Option 2 (re-expressing the sentence split as callbacks) is recorded and rejected in the Plan (abstraction risk, boundary change would replace active generations).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_utils.py`

### Procedure
1. In the `accumulate_items` docstring, replace the "so no path re-implements the loop" clause: name the three paths that call it (code merge via `merge_text_items`, English paragraph merge via `ChunkEnglishMixin._merge_paragraphs_en`, Japanese sentence-pair merge via `ChunkJapaneseMixin._merge_ja_sentence_pairs`) and add that `ChunkEnglishMixin._split_sentences_en` deliberately keeps its own greedy rule (no overlap between pieces; an oversized sentence is kept whole).
2. Keep the rest of the docstring (callback axes, `T` explanation) intact; do not restate constants or signatures.

### Method
Docstring edit only; no executable statement changes (REQ-005).

### Details
The sentence-path wording must match the `_split_sentences_en` docstring written by the sibling procedure (seq 03) and the docs page (seq 04): one rule, three texts.

## Compatibility considerations

Function docstrings are not covered by `tools/check_docstrings.py` (module docstrings only); `git diff` of this file shows docstring lines only (AC-1). Chunk bytes are unchanged.

## Security considerations

N/A: docstring text only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_utils.py -q` — green, unmodified (Plan Validation plan).
- `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_docstrings.py` — clean (AC-4).

## Completion criteria

AC-1: the docstring names the three owning paths and the deliberate second rule, and the diff shows docstring lines only.

## Out of Scope

Option 2, loop bodies and callback semantics, the English sentence loop body (chunkrev003 out, this Plan out), module placement (chunkrev013), the docs page (seq 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | Docstring now names the three owning paths (code merge, English paragraph merge, Japanese sentence-pair merge) and states _split_sentences_en deliberately keeps its own greedy rule (no overlap between pieces, oversized sentence kept whole); the 'no path re-implements the loop' claim removed. Rest of the docstring intact. |
| 2 | Add or update tests per Validation plan | N/A | — | — | No new tests; the companion test file passes unmodified. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | check_docstrings clean (baseline is module-level only); git diff shows docstring lines only; mypy and ruff clean. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by sibling procedure seq 04. |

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
- **Requirement ID**: `REQ-001` (docstring names the paths and the second rule), `REQ-005` (no behavior change)
- **Source issue**: issues/20261215-004504_chunkrev004_english-loop-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185537_chunkrev004_english-loop-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-225520
- **Related target files**: `scripts/rag/ingestion/chunk_utils.py`
