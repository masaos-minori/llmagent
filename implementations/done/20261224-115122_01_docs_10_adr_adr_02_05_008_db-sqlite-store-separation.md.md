## Goal
Cite the two alias-coverage tests in the Verification Automated Tests row for INV-19 (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The Verification section Automated Tests row whose last cell lists `tests/tools/test_check_db_separation.py::test_detects_attach_and_qualified_access` (line 331).

## Assumptions
- No other row of the Automated Tests table cites these two tests.

- The two new tests are `tests/tools/test_check_db_separation.py::test_detects_qualified_dedup_and_audit_table_access` and `tests/tools/test_check_db_separation.py::test_qualified_check_ignores_similar_names`; both exist (lines 290 and 303).

## Design decisions
- Append the two node ids to the end of that cell, in the same backtick and comma style.

## Alternatives considered
- Reconciling the body and index test lists: rejected in the Plan Design (larger change, no stated need).

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
- Append `, tests/tools/test_check_db_separation.py::test_detects_qualified_dedup_and_audit_table_access, tests/tools/test_check_db_separation.py::test_qualified_check_ignores_similar_names` (each id in backticks) directly after the final cited id `tests/tools/test_check_db_separation.py::test_detects_attach_and_qualified_access` of that cell, before the closing table pipe.

### Method
- Use Edit; the old text is the final cell fragment, which occurs once.

### Details
- Do not edit any Approval Record bullet or the INV-19 sentence.

## Compatibility considerations
- Documentation only. The status stays `Partial`; the matrix checker resolves each cited node id.

## Security considerations
N/A: documentation only; the Approval Record and the INV-19 sentence are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_invariant_matrix.py`
- `uv run python tools/check_adr_structure.py`

## Completion criteria
- The row cites both node ids and the matrix checker resolves them.

## Out of Scope
- The pending bullets of AAL-044, AAL-046, and AAL-050.

- Checker code and tests, the INV-19 statement, the `Partial` status, and any Approval Record bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-115431 | 20261224-115431 | Documentation edits applied; ADR checkers and validation gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261224-115431 | 20261224-115431 | Documentation edits applied; ADR checkers and validation gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-113004_adrfu003_adr008-inv19-citations.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114013_adrfu003_adr008-inv19-citations.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115122
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
