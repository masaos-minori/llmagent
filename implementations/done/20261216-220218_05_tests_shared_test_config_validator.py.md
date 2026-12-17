## Goal
- Make the sign rule testable: the mirrored minimum dict gains the key so the three parametrized families generate its cases (REQ-005, REQ-006).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- Each of the eight rows names its own document here; no row is treated as a companion, because the plan lists no companion relationship (the check reports zero companion test rows for this plan).
- No drift guard is added against the source dict (UNK-06 recommendation taken, not owner-confirmed); the gap stays recorded for the owner.
- Cross-plan overlaps on this file are compatible (plan Assumptions): the two Frozen RRF and SQLite plans register different keys, and the existing rows edit other classes of this module, while this row edits the `TestNumericRanges` mirror dict at `tests/shared/test_config_validator.py:323`. Recorded line numbers shift once those plans land.

## Design decisions
- Update the mirror in the same change as the source dict, so the boundary, below-minimum, and non-integer families cover the new key without a new assertion style.

## Alternatives considered
- Adding an equality assertion between the mirror and the source dict; rejected by UNK-06's recommendation as outside this issue's scope.

## Implementation
### Target file
`tests/shared/test_config_validator.py`

### Procedure
- Add the depth key with value 0 to the mirrored dict at `tests/shared/test_config_validator.py:323`.

### Method
- No new test function: the three families at `:337`, `:342`, `:348` iterate the dict, so the entry generates the cases.

### Details
- Baseline re-verified in this cycle at HEAD: 81 passed, so 86 collected cases after the change.

## Compatibility considerations
- The generated cases are the boundary accepted, the value below the minimum rejected naming the key, and three non-integer rejections, which is the five-case delta the plan's AC-4 states.
- No existing assertion in this module changes; other classes in the file are untouched.

## Security considerations
- N/A: test file only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/test_config_validator.py -q` after row 4 lands: 86 collected cases, all green.
- `uv run python tools/check_test_taxonomy.py` per `rules/tool-gates.md`.

## Completion criteria
- The mirrored dict holds the key, the three families collect its cases, and the recorded baseline plus five cases passes.

## Out of Scope
- The source dict (row 4); the crawl-path negative case (row 6); any drift-guard assertion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the key to the mirrored dict | Completed | — | — | Verification findings: the mirrored dict cite :323 is :398-407 at HEAD with 8 keys, the three families cited at :337 :342 :348 are :413 :418 :424. Applied: the mirror gains max_depth 0 only; the two keys the source dict has and the mirror lacks are recorded as pre-existing drift from the same UNK-06 decision, and no guard was added |
| 2 | Run the module tests and the test gate (`rules/tool-gates.md`) | Completed | — | — | 98 passed, the recorded count 93 at HEAD plus the five collected cases the key adds; check_test_taxonomy reports no findings |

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
- **Requirement ID**: `REQ-005` (the rule stated once), `REQ-006` (the mirrored dict gains the key)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `tests/shared/test_config_validator.py`
