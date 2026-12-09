## Goal
Add the boolean, null, and huge-int rejection cases for `floats_to_blob` and confirm every existing message pin still passes.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 2 document. The pins at `tests/rag/test_rag_utils.py:56-100` and `tests/rag/test_rag_stages.py:341`, `:479` are not edited.

## Design decisions
- Add cases next to `test_non_numeric_mid_list_raises_value_error` (`:82`) using the same `match=` style.

## Alternatives considered
N/A: lightweight row.

## Implementation
### Target file
`tests/rag/test_rag_utils.py`
### Procedure
- In `tests/rag/test_rag_utils.py`, add tests: `floats_to_blob([True])` matches `element 0 must be numeric, got bool`; `[1.0, False]` matches `element 1`; `[None, 1.0]` matches `got NoneType`; `[10**400]` raises `ValueError` matching `out of float32 range`; a 1-element and a 384-element list still pack (no length rule).
### Method
- No fixture changes.
### Details
- Keep the existing `test_round_trip_*` tests as the proof that `floats_to_blob` has no length rule.

## Compatibility considerations
N/A: additive tests.

## Security considerations
N/A: tests.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_utils.py tests/rag/test_rag_stages.py`
- `uv run ruff format tests/rag/test_rag_utils.py`; `uv run ruff check tests/rag/test_rag_utils.py`

## Completion criteria
- Boolean, null, and huge-int cases pass; all pre-existing pins pass unchanged.

## Out of Scope
Message wording changes.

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
- **Requirement ID**: REQ-003 (`floats_to_blob` rejects bool/string/null)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/rag/test_rag_utils.py`
