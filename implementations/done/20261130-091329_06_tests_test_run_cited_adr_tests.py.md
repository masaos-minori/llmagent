## Goal

Re-pin the unique cited-node count in `tests/test_run_cited_adr_tests.py` from 110 to the count the CI runner's
extractor reports after procedure 04 rewrites the `ADR-008 INV-19` matrix row (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 03, 04, 05, 07, 08 and after procedure 04: the pin measures the index's
citation set, so it can only be re-measured after that row is rewritten. This row has no design decision of its
own: the runner's behaviour and the test's structure are unchanged, only the pinned number and its comment.

## Assumptions

- Line citations re-verified 2026-11-30 at `eb8797995` after procedure 04 was applied. Stale values corrected
  before editing, in the direction this row's Compatibility section predicts: adrr008 procedure
  `20261130-075437_05` landed first and re-pinned the count to 114, so the assertion being replaced is
  `== 114` at `:169-170` (not `== 110` at `:165-166`) and the measured-value comment history runs `:136-168`,
  ending with the adrr008 entry. The measured count after procedure 04 is 119, not the predicted 115, because
  114 already included the adrr008 citations; procedure 04's five new node ids are the only ones this Plan adds.
- The measured 119 came from the test's own failing assertion (`assert 119 == 114`), not a manual count.
- `tools/detect_stale_references.py` reported "Procedure is not stale — all referenced constructs found."; the
  module is 7937 B after the change and test modules are not size-gated, so no ceiling work applies.
- Line citations as generated: the pin is
  `tests/test_run_cited_adr_tests.py:165-166` — `lines = helper.ADR_INDEX.read_text(...)` then
  `assert len(helper.extract_cited_node_ids(lines)) == 110` — inside
  `TestRealMatrixRegression::test_matrix_has_expected_unique_citation_count` (`:134`), whose measured-value
  comment history is `:136-164` (last entry: "110 after 2026-11-29: adrr013 procedure 20261129-193507_01 …").
- As generated, the value 110 was current then (re-measured 2026-11-30 at `db652d4d4`), and the fixture `helper` (`:33-35`) loads `.github/run_cited_adr_tests.py` by file path through
  `_load_helper()` (`:24-30`), so the test pins the runner's own extractor rather than a copy of it.
- `extract_cited_node_ids()` (`.github/run_cited_adr_tests.py:60-72`) walks every line of the index, matches
  `` `file.py::node` `` with the matrix checker's regex (reused at `:47`), and drops duplicates keeping first
  appearance, so only `::`-bearing tokens count. Procedure 04 adds five new node ids and removes none, which
  predicts 115.
- The predicted 115 is a prediction, not the value to write: three sibling Plans
  (`plans/20261128-223708_adrr010_agent-memory-schema.md`, `plans/20261128-230626_adrr011_adr-stable-decision-ids.md`,
  and the adrr012 plan) also target `docs/10_adr/adr_01_index.md` and may add citations before this Plan's
  commit. The written value must be the count the extractor reports at implementation time.
- `tests/tools/test_run_cited_adr_tests.py` is a second, separate module that tests the runner's classification
  behaviour with canned `(rc, output)` pairs. It holds no citation-count pin and is not this row's target.
- The file is 7615 B and test modules are not size-gated: `tools/check_module_size.py` collects sizes from the
  scripts directory only (`:45-52`), and `tools/check_test_taxonomy.py:66` classifies only `tests/agent` and
  `tests/shared`, so no taxonomy or baseline work applies.
- This row is not a companion: no other row of the Plan's `Implementation Target Files` table names
  `tests/test_run_cited_adr_tests.py` in its `Related Tests` cell, so condition (2) of
  `skills/plan-to-implementation-procedure/SKILL.md:50-58` fails and the row gets a document of its own
  (precedent: `implementations/done/20261129-193507_05_tests_test_run_cited_adr_tests.py.md`).
  `tools/check_plan_target_rows.py` reports `companion: seq 6 tests/test_run_cited_adr_tests.py <- row 6` and
  `documents to generate: 7` because row 6's own cell names the file, while 8 documents exist: one per frozen
  row.

## Design decisions

- Update the assertion and append one dated comment line to the `:136-164` history, rather than rewriting the
  history: that comment block is the record of which procedure moved the count and why, and the existing entries
  name their plan and procedure id in the same shape.
- Re-measure through the test itself (`uv run pytest tests/test_run_cited_adr_tests.py`) and read the count from
  the failing assertion, rather than counting citations by hand: the extractor's dedup and ordering rules are
  what the pin asserts, and a manual count can differ from them.

## Alternatives considered

- Change the assertion to a range or remove the pin: rejected, the pin is the gate that notices matrix citation
  drift (Plan Change Impact row 6), and the module's docstring (`:2-7`) records citation extraction as one of
  the two behaviours these tests pin.
- Cite the new fixtures without re-pinning: rejected, `test_matrix_has_expected_unique_citation_count` fails on
  the next CI run, which is the intended failure but leaves the commit red.
- Edit `tests/tools/test_run_cited_adr_tests.py` as well: rejected, that module pins classification outcomes, not
  the citation count, and it is not a row of this Plan's `Implementation Target Files`.

## Implementation
### Target file
`tests/test_run_cited_adr_tests.py`

### Procedure

1. Apply procedure 04 to `docs/10_adr/adr_01_index.md` first, then run
   `uv run pytest tests/test_run_cited_adr_tests.py -q` and record the count the failing assertion reports.
2. Replace `110` at `:166` with that measured count.
3. Append one comment line after `:164` in the shape of the existing entries, naming this Plan, the procedure id
   (`20261130-091329_06`), the date, and the node ids that entered the count.
4. Leave every other test in the module byte-identical, then run the gate set (AC-7).

### Method

```python
# :165-166. Before:
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == 110
# After (measured value shown as the predicted 115; write what step 1 reports):
        lines = helper.ADR_INDEX.read_text(encoding="utf-8").splitlines()
        assert len(helper.extract_cited_node_ids(lines)) == 115

# After :164, appended to the measured-value history:
        # 115 after 2026-11-30: adrr009 procedure 20261130-091329_04 turned the ADR-008 INV-19 row into
        # six-store Partial coverage with the five MDQ fixture node ids in
        # tests/tools/test_check_db_separation.py (5 newly counted node ids).
```

### Details

- The new comment line must state the counted node ids only for this Plan's change; if a sibling Plan's
  citations are already in the count, this Plan's comment names only its own five, and the measured total
  reflects both.
- `ADR_INDEX` is the runner's path to `docs/10_adr/adr_01_index.md`; the test reads the live file, so the pin is
  re-measured against the index as committed, not against a fixture.
- The five counted ids are exactly procedure 04's five new citations
  (`test_detects_mdq_shared_physical_path`, `test_detects_qualified_mdq_table_access`,
  `test_detects_attach_of_mdq_store`, `test_detects_cross_store_foreign_key_into_mdq`,
  `test_table_name_overlap_outside_allowlist_reported`); `test_live_repository_has_no_violations` was already in
  the 110 and is not counted twice because the extractor drops duplicates.

## Compatibility considerations

- Procedure 04 must land in the same commit: an unrewritten index with the new pin fails this test, and a
  rewritten index with the old pin fails it in CI.
- Sibling Plans that also edit the matrix row's citations (adrr010, adrr011, adrr012) each re-pin this value in
  their own procedures; whoever commits last writes the count for the then-current index. Do not carry a
  predicted number across Plans.
- `.github/run_cited_adr_tests.py` needs no change: it reads the index at runtime and executes whatever the row
  cites (`:119-141`), and integration-only citations are reported as `integration-deselected` (`:135-139`).

## Security considerations

`N/A: pin update. The gate this keeps intact is the CI citation-drift check that catches a matrix row citing a
node that no longer exists or a citation added without review.`

## Rollback considerations

`N/A: revert the commit`, which restores the `== 110` assertion and drops the appended history line together
with the matrix row whose citations changed the count.

## Validation plan

1. `uv run pytest tests/test_run_cited_adr_tests.py -q` -> exit 0 at the written count (AC-7).
2. `uv run python .github/run_cited_adr_tests.py` -> exit 0 with the six
   `tests/tools/test_check_db_separation.py` nodes the rewritten row cites reporting PASS (`AC-7`).
3. `uv run pytest tests/tools/test_run_cited_adr_tests.py -q` -> exit 0, proving the runner's classification
   tests are untouched.
4. `git diff -- tests/test_run_cited_adr_tests.py` review: only the assertion value and one appended comment
   line changed.

## Completion criteria

- The asserted count equals the number `extract_cited_node_ids()` reports for the committed index, and the test
  passes.
- The measured-value history names this Plan, this procedure id, the date, and the counted node ids.
- No other test, fixture, or import in the module changed.

## Out of Scope

- Any change to `.github/run_cited_adr_tests.py` or to `tests/tools/test_run_cited_adr_tests.py`.
- The matrix row itself, the ADR body row, the manifest entry, the ceilings, and the tool-description row
  (procedures 04, 03, 07, 05, 08).
- Adding or removing citations in any other matrix row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply procedure 04, run the test, and record the reported count | Completed | 2026-11-30 | 2026-11-30 | Measured from the failing assertion: `assert 119 == 114` |
| 2 | Replace `110` at `:166` with the measured count | Completed | 2026-11-30 | 2026-11-30 | REQ-008; replaced `== 114` at `:169-170` with `== 119` |
| 3 | Append the dated measured-value comment after `:164` | Completed | 2026-11-30 | 2026-11-30 | Appended after the adrr008 entry; names adrr009, `20261130-091329_04`, the date, and the five counted ids |
| 4 | Run the cited-test gates | Completed | 2026-11-30 | 2026-11-30 | AC-7; `tests/test_run_cited_adr_tests.py` 11 passed, `tests/tools/test_run_cited_adr_tests.py` 13 passed, `.github/run_cited_adr_tests.py` exit 0 with "All 119 cited ADR invariant tests passed" (119 [PASS], 0 [FAIL]) and all six `tests/tools/test_check_db_separation.py` nodes PASS; `git diff` shows only the assertion and the appended comment. ruff format/check and mypy clean. Changed files: `tests/test_run_cited_adr_tests.py` |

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
- **Requirement ID**: `REQ-008` (existing gates continue to pass after the extension)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `tests/test_run_cited_adr_tests.py`
