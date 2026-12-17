## Goal
- Add the crawl-path case that a negative depth is rejected at construction, which is the check the rule needs to be observable (REQ-005).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- Each of the eight rows names its own document here; no row is treated as a companion, because the plan lists no companion relationship.
- The four existing test functions pass unmodified after the validator call is added, because `_complete_config` at `tests/rag/ingestion/test_crawler_config_validation.py:15-26` supplies in-range values (plan target row, re-read in this cycle).
- Cross-plan overlap on this file is compatible (plan Assumptions): crawlrev003 adds the negative construction case that asserts `TypeError` from a missing required argument; this row adds the range case that asserts `ValueError` naming the key, so the two cases assert different failure modes and do not duplicate each other. Recorded line numbers shift once that plan lands.
- Baseline re-verified in this cycle at HEAD: 11 passed.

## Design decisions
- The case asserts the shared validator's error through the crawler constructor, so the crawl path's use of the validator is what gets pinned, not the validator in isolation.
- The module docstring's scope line at `tests/rag/ingestion/test_crawler_config_validation.py:3-5` is updated to name the added case, because it currently names only missing-key validation.

## Alternatives considered
- Writing the negative case only in `tests/shared/test_config_validator.py`; rejected, that pins the dict entry but not the crawl path that must execute it.

## Implementation
### Target file
`tests/rag/ingestion/test_crawler_config_validation.py`

### Procedure
- Add one case that builds the crawler with a config whose depth value is -1 and asserts `ValueError` naming the key (REQ-005 / AC-4).
- Update the module docstring scope line to name the added case.

### Method
- Reuse `_complete_config` as the fixture, so the required-key set stays the single source of values; the existing four functions at `:30`, `:38`, `:50`, `:56` pass unmodified.

### Details
- The def lines of the four existing functions were re-read in this cycle: `:30`, `:38`, `:50`, `:56`.

## Compatibility considerations
- The recorded baseline (11 passed) stays green as a subset of the new count; the added case is new coverage, not a repair.
- `check_test_taxonomy.py` reports no findings for this module at HEAD.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_config_validation.py -q` after row 3 lands: the existing cases pass unmodified and the new case fails if the validator call is removed, which is the mutation check for the rule.
- `uv run python tools/check_test_taxonomy.py` for this module per `rules/tool-gates.md`.

## Completion criteria
- The negative-value case exists and asserts `ValueError` naming the key, the four existing functions are unmodified, and the docstring names the added scope.

## Out of Scope
- The validator call in `scripts/rag/ingestion/crawler.py` (row 3); the mirrored dict (row 5); the boundary cases other rows add.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the negative-value case | Completed | — | — | Verification findings: the four functions cited at :29 :38 :50 :56 are :37 :45 :57 and the fourth is now the shipped-toml case at :71, because crawlrev003 added the construction-boundary and effective-value families after this procedure was written; the helper cite :15-26 is :22-33. Applied: the negative case asserts one ValueError naming max_depth, the missing-key part first. Finding beyond the procedure: the existing orchestrator effective-value case asserted crawler.orchestrator._max_depth, which row 2 deletes, so that assertion is gone and the case now covers one required key; the procedure's claim that all four functions pass unmodified cannot hold while row 2 removes the copy |
| 2 | Update the module docstring scope line | Completed | — | — | Scope line names the range case for the shared numeric minimum set. Recorded count 16 passed is 17 with the added case; check_test_taxonomy reports no findings |
| 3 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | — | — | 17 passed; mutation check run in this cycle: replacing the validator call with an empty error list makes this module's negative case fail, then reverted, so the case pins the rule rather than the record |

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
- **Requirement ID**: `REQ-005` (the crawl path executes the stated minimum)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `tests/rag/ingestion/test_crawler_config_validation.py`
