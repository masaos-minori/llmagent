## Goal
Add the rag recovery tests: invalid vectors are not healthy and the detail names dim_mismatch and invalid_vec_elements as counts only.

## Scope
**Release unit**: stored-vector verification with its pins and documentation

## Assumptions
- Depends on rows 8 and 9. The pinned detail at `tests/db/test_db_recovery.py:1941-1952` is the session domain and is not edited; there is no existing rag detail pin, so this row adds one rather than updating one.
- `tests/db/test_db_recovery.py` has high churn (12 in 30 days); keep the addition local to one test class.

## Design decisions
- Patch `db.recovery_verification.check_rag_consistency` to return a report, mirroring the session test at `:1945-1950`.

## Alternatives considered
Using a real sqlite database was rejected here: the unit behavior is the summary, and row 14 covers the probes.

## Implementation
### Target file
`tests/db/test_db_recovery.py`
### Procedure
- Add tests that call `_verify_rag_logic` (`scripts/db/recovery_verification.py:144`) with `db.recovery_verification.check_rag_consistency` patched to return a `RagConsistencyReport` built with `invalid_vector_element_count=2` and `dimension_mismatch=3`: assert `(False, detail)` with invalid_vec_elements=2 and dim_mismatch=3 in `detail`; a clean report returns `(True, None)`.
### Method
- Mirror the patching style of the session test at `tests/db/test_db_recovery.py:1945-1950`.
### Details
- Assert `"[" not in detail` to pin the no-ids rule.

## Compatibility considerations
N/A: additive tests.

## Security considerations
Pins counts-only detail (AC-7).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_db_recovery.py tests/db/test_recovery_drill.py`
- `uv run ruff format tests/db/test_db_recovery.py`; `uv run ruff check tests/db/test_db_recovery.py`

## Completion criteria
- Invalid vectors make rag verification fail with a counts-only detail; the session pin is unchanged.

## Out of Scope
Session-domain tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update the tests described in Implementation > Procedure | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this test file | Completed | 20261209-100421 | 20261209-100421 | Cleared 20261209: the owner instructed execution of the Plan's procedures after choosing to proceed with the gated Plan; the sibling dependency is documentation ordering only. |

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
- **Requirement ID**: REQ-006 (recovery verification rejects invalid vectors)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/db/test_db_recovery.py`
