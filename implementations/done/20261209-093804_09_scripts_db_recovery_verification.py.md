## Goal
Name the all-row dimension mismatch and the stored-vector element finding in the rag recovery detail so the operator-facing summary explains a failed verification.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- `_verify_rag_logic` already fails closed on `rag_is_consistent` (`scripts/db/recovery_verification.py:144-155`), so row 8's new check already makes verification fail; what is missing is the summary: `_rag_inconsistency_detail` (`:33-76`) names neither `dimension_mismatch` nor any element count, and an inconsistency from a check it does not name yields an empty string (documented in its docstring).
- The Plan's earlier claim that a pinned rag detail line exists was wrong: `tests/db/test_db_recovery.py:1941-1952` pins the session detail only; no rag detail pin exists (Plan corrected 20261209).
- Depends on rows 6 and 8.

## Design decisions
- Add `(report.dimension_mismatch > 0, f"dim_mismatch={report.dimension_mismatch}")` and `(report.invalid_vector_element_count > 0, f"invalid_vec_elements={report.invalid_vector_element_count}")` immediately after the `vec=/chunks=` entry (`:50`).
- Entries stay counts only (AC-7); no ids and no contents in the recovery detail.

## Alternatives considered
Reporting through a new artifact contract was rejected: the dependency on the artifact generations plan was verified as documentation-only (Plan corrected 20261209).

## Implementation
### Target file
`scripts/db/recovery_verification.py`
### Procedure
- In `scripts/db/recovery_verification.py`, add the two entries to `entries` in `_rag_inconsistency_detail` and update its docstring order sentence.
### Method
- Entries render only when the count is above zero, so a clean database adds no output.
### Details
- Keep the unverified names first; the two new entries are count-based.

## Compatibility considerations
The detail string of a database with invalid vectors changes (previously empty or partial); a consistent database is unchanged.

## Security considerations
Counts only.

## Rollback considerations
Revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_recovery.py tests/db/test_recovery_drill.py`
- `uv run ruff format scripts/db/recovery_verification.py`; `uv run ruff check scripts/db/recovery_verification.py`; `uv run mypy scripts/db/recovery_verification.py`

## Completion criteria
- A rag report with invalid vectors yields `(False, detail)` where `detail` contains invalid_vec_elements=N; a clean report yields `(True, None)`.

## Out of Scope
Session-domain verification; the recovery flow stages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Tests: Covered by the row 15 document. | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 3 | Run the validation sequence (`rules/toolchain.md`) for this file and its tests | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 4 | Documentation: N/A: recovery documentation is outside this Plan's target rows. | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-006 (recovery verification does not report invalid vectors as healthy)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `scripts/db/recovery_verification.py`
