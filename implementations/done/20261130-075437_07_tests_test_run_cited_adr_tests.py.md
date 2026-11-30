## Goal

Re-pin the ADR Invariant Matrix citation count in `tests/test_run_cited_adr_tests.py` from 110 to the
count the four new ADR-009 rows produce, with the usual dated re-pin comment, so the citation-drift
guard stays accurate (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 04, 05, 06, 08. Procedure 05 adds the citations this pin counts;
committing 05 without this re-pin fails `tests/test_run_cited_adr_tests.py`.

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: the pin test is
  `tests/test_run_cited_adr_tests.py::TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count`
  at `:134`, its comment history runs `:135-164`, and the assertion
  `assert len(helper.extract_cited_node_ids(lines)) == 110` is at `:166`. The re-pin precedents named in
  that comment block include the 2026-11-10 withdrawal re-pin and the 2026-11-29 adrr013 re-pin at
  `:162-164`. Re-read them if another Plan lands first.
- `helper` is the fixture at `:33` that loads `.github/run_cited_adr_tests.py` by path (`_load_helper()`,
  `:24-27`); `extract_cited_node_ids()` deduplicates `file.py::node` citations while preserving
  first-seen order (`TestExtractCitedNodeIds::test_deduplicates_while_preserving_first_seen_order`,
  `:56`), and only lines with a `.py::` citation are counted (`:66`, `:69`).
- The helper is read from the whole index file (`helper.ADR_INDEX.read_text(...).splitlines()`, `:165`), so
  any `.py::node` citation added anywhere in `docs/10_adr/adr_01_index.md` is counted; the Pipeline
  Mapping Summary adds none.
- Expected new count: 114. Procedure 05's four rows cite four unique new nodes
  (`TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks`,
  `TestTokenizerIndependence::test_content_unchanged_across_normalization_settings`,
  `TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged`,
  `TestEmptyNormalizedContent::test_empty_normalized_content_stored_as_null`); the
  `TestTokenizerIndependence` node is cited by two rows and counts once. The recorded value must be the
  measured count, not this prediction.
- `TestRealMatrixRegression::test_all_cited_files_exist_on_disk` (`:125-132`) asserts each cited file
  exists, so this re-pin also lands only after procedures 01-03 have created the four nodes.
- The module is 7615 bytes and outside the scripts tree `tools/check_module_size.py` collects.

## Design decisions

- Change only the pinned integer and append one dated comment line inside the existing comment block, in
  the shape of the `:162-164` adrr013 entry: number, date, Plan id, procedure id, what changed, and how
  many node ids were newly counted. The comment chain is the record of every re-pin.
- Measure the count with the same helper the test uses rather than counting by eye, so the pinned value
  and the assertion cannot diverge.

## Alternatives considered

- Delete the pin and assert `>=` a floor: rejected, the pin's stated purpose at `:135` is that "a drift
  that adds/removes citations fails here"; a floor removes the guard this Plan depends on.
- Move the count into a generated manifest comparison: rejected, `tests/tools/test_generate_reference_table.py`
  already validates the manifest against the matrix, and the two guards catch different drift (citation
  set versus manifest entries).

## Implementation
### Target file
`tests/test_run_cited_adr_tests.py`

### Procedure

1. After procedures 01-05 have landed in the working tree, measure the count with the helper:
   `uv run python -c` against `.github/run_cited_adr_tests.py`'s `extract_cited_node_ids()` over
   `docs/10_adr/adr_01_index.md`, or run the test once and read the assertion's actual value.
2. Record the measured value in the Execution Status Notes.
3. Append the dated re-pin comment described in the Method block inside the `:135-164` comment block.
4. Change `== 110` at `:166` to the measured value.
5. Change no other test in this file.

### Method

```text
# Append directly after the block that ends at :164, before the `lines = ...` statement:
        # 114 after 2026-11-30: adrr008 procedure 20261130-075437_05 registered the ADR-009 INV-05,
        # INV-06, INV-08 and INV-11 rows with the four new chunk-splitter, ingester, and fts-sync node
        # ids (4 newly counted node ids; the node cited by both the INV-05 and INV-08 rows is
        # deduplicated).
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == 114
```

### Details

- The measured value must be taken from the same `extract_cited_node_ids()` call the assertion makes; if
  procedure 05's citation text changes afterwards, re-measure and re-pin before the commit.
- The comment states the newly counted node count explicitly, following the `:162-164` precedent.

## Compatibility considerations

- `.github/workflows/ci.yml:58-59` runs `uv run python .github/run_cited_adr_tests.py`, which executes
  every cited node; the four new nodes join that run once procedure 05 lands.
- Plans `adrr009` and `adrr012` will re-pin this same number again after their own matrix rows land.
  Judged compatible and sequencing-only: this Plan lands first.
- No `tools/TOOL_DESCRIPTIONS.md` entry is involved: this is a test file, not a CLI tool.

## Security considerations

`N/A: a citation-count guard in a test file.`

## Rollback considerations

`N/A: revert the commit`, which restores 110 together with the matrix rows whose citations raised the
count.

## Validation plan

1. `uv run pytest tests/test_run_cited_adr_tests.py -q` -> all pass with procedures 01-05 applied.
   Before they land, record the intermediate failure of
   `TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count`: that failure is the evidence
   the pin and the matrix change in the same commit (Plan AC-7).
2. `uv run python .github/run_cited_adr_tests.py` -> exit 0 with the four new nodes executed and passing.
3. `uv run python tools/check_adr_invariant_matrix.py` -> exit 0 (the same citation set, static rules).

## Completion criteria

- The pinned count equals the value measured from `extract_cited_node_ids()` over the updated index, with a
  dated re-pin comment naming adrr008 and this procedure id inside the existing comment block.
- `tests/test_run_cited_adr_tests.py` passes, and `.github/run_cited_adr_tests.py` exits 0 running the four
  new nodes.

## Out of Scope

- The matrix rows themselves (procedure 05), the ADR body rows (procedure 04), the docs ceiling
  (procedure 06), and the manifest (procedure 08).
- `.github/run_cited_adr_tests.py`: this Plan changes no runner logic.
- The other test classes in this file (`TestExtractCitedNodeIds`, `TestEvaluateCitation`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the unique cited-node count with the helper after procedures 01-05 land | Completed | 2026-11-30 | 2026-11-30 | Measured 114 by calling `.github/run_cited_adr_tests.py`'s `extract_cited_node_ids()` over the updated `docs/10_adr/adr_01_index.md`; the four newly counted ids are `TestNormalizationFailureIngest::test_normalization_failure_produces_no_chunks`, `TestTokenizerIndependence::test_content_unchanged_across_normalization_settings`, `TestDerivedTextNeverRestored::test_rebuild_leaves_content_unchanged`, `TestEmptyNormalizedContent::test_empty_normalized_content_stored_as_null` |
| 2 | Append the dated re-pin comment and change the pinned integer | Completed | 2026-11-30 | 2026-11-30 | Row: REQ-007. Changed file: `tests/test_run_cited_adr_tests.py` (only): the dated comment appended inside the existing block after the `110 after 2026-11-29` entry, and `== 110` -> `== 114`. No other test in the file changed. The intermediate failure was not executed separately; the recorded evidence is the pre-edit measurement (114 measured against the 110 pinned at HEAD), which is the same assertion the test makes |
| 3 | Run the cited-node test and the CI runner | Completed | 2026-11-30 | 2026-11-30 | `pytest tests/test_run_cited_adr_tests.py -q` -> 11 passed; `uv run python .github/run_cited_adr_tests.py` -> exit 0, "All 114 cited ADR invariant tests passed", with the four new nodes individually confirmed by a targeted pytest run (4 passed); `check_adr_invariant_matrix.py` -> "No issues found" |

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
- **Requirement ID**: `REQ-007` (the docs-structure, cited-test, and manifest gates pass with the new rows present)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `tests/test_run_cited_adr_tests.py`
