## Goal
Make the out-of-range embedding test return full-length vectors so it still proves that one bad query embedding degrades the run while valid queries return results.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Added to the Plan as a fallout row (20261209): `tests/rag/test_rag_stages.py:371` builds `[0.1, 0.2]` for valid queries and `[1e300]` for the bad one and calls the real `get_embedding`.
- Depends on the row 3 document. The message pins at `:341` and `:479` are not edited.

## Design decisions
- Use `[0.1] * get_embedding_dims()` for valid queries and `[1e300] + [0.1] * (dims - 1)` for the bad one, so the failure is the element rule and not the length rule.

## Alternatives considered
N/A: fixture-only row.

## Implementation
### Target file
`tests/rag/test_rag_stages.py`
### Procedure
- Update `_embed_response` in the test at `tests/rag/test_rag_stages.py:371` as above; import `get_embedding_dims` from `db.store_protocols` if not already imported.
### Method
- Run the whole file: other tests may hold short embeddings that reach the real `get_embedding`; fix any found in the same way and record them.
### Details
- Do not weaken any assertion.

## Compatibility considerations
Same release unit as row 3.

## Security considerations
N/A: tests.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_rag_stages.py`
- `uv run ruff format tests/rag/test_rag_stages.py`; `uv run ruff check tests/rag/test_rag_stages.py`

## Completion criteria
- The file passes with the response-boundary length rule active and no assertion weakened.

## Out of Scope
Message wording.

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
- **Requirement ID**: REQ-002 (fixtures conform to the response-boundary length)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/rag/test_rag_stages.py`
