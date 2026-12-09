## Goal
Create the rejection-class tests for the shared helper: wrong length, `bool`, string, null, non-finite, out-of-range, huge int, the accepted case, and the BLOB forms.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 1 document; the helper API names used here are the ones that document marks (new).

## Design decisions
- Parametrize one case table over `first_element_violation` and a second over `blob_violation`; assert the fault class and index, never the repr of a vector.

## Alternatives considered
N/A: a new pure-function test file has one reasonable shape.

## Implementation
### Target file
`tests/shared/test_vector_validation.py` (new)
### Procedure
- Create `tests/shared/test_vector_validation.py` (new) with parametrized cases: `[True]`, `[1.0, False]`, `["a"]`, `[None]`, `[nan]`, `[inf]`, `[-inf]`, `[1e300]`, `[10**400]` (`OUT_OF_RANGE`, no `OverflowError`), `[3.4e38]` accepted, `[1, 2.5]` accepted, wrong length with `expected_dims=3`, and `expected_dims=None` accepting any non-empty length.
- BLOB cases: `b""`, 3 bytes, 4093 bytes, correct length accepted, a correct-length blob holding NaN (`NON_FINITE` only with `check_finite=True`), `str` input as `NOT_BYTES`.
### Method
- Use `struct.pack` to build blobs; no database.
### Details
- Pin that a `bool` violation reports `type_name == "bool"`.

## Compatibility considerations
N/A: new file.

## Security considerations
N/A: pure tests.

## Rollback considerations
N/A: delete the new file.

## Validation plan
- `uv run pytest tests/shared/test_vector_validation.py`
- `uv run ruff format tests/shared/test_vector_validation.py`; `uv run ruff check tests/shared/test_vector_validation.py`

## Completion criteria
- Every rejection class and the accepted case have at least one passing test.

## Out of Scope
Call-site tests (rows 11-15, 26, 27).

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
- **Requirement ID**: REQ-001 (helper rejection classes), REQ-008
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/shared/test_vector_validation.py`
