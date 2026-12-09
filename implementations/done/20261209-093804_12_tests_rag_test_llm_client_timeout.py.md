## Goal
Update the response-boundary fixtures to the configured length and add the short, long, and boolean-element rejection tests.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Depends on the row 3 document. `_EMBED_BODY` (`tests/rag/test_llm_client_timeout.py:74`) is a two-element vector pinned as valid at `:159-163`; `_OVER_RANGE_EMBED_BODY` and `_INF_EMBED_BODY` (`:139-140`) are two-element vectors whose `index 1` pins would now fail on length first, so they must be made full length with the bad element at index 1.

## Design decisions
- Build bodies with `get_embedding_dims()`: `[0.1] * dims`, and `[0.1, 1e300] + [0.1] * (dims - 2)`; keep `match="index 1"`.

## Alternatives considered
Checking elements before length in the source would keep the old fixtures but was rejected in the row 3 document.

## Implementation
### Target file
`tests/rag/test_llm_client_timeout.py`
### Procedure
- Replace the three module-level bodies with full-length ones; keep `test_get_embedding_returns_valid_embedding_unchanged` asserting the returned list equals the body.
- Add tests: a short response (`[0.1, 0.2]`) and a long response (`dims + 1`) raise `ValueError` matching `does not match the configured dimension`; a body `[true] + [0.1] * (dims - 1)` raises matching `index 0`; a body with `null` at index 2 matches `index 2`.
### Method
- Reuse `_make_fake_client`.
### Details
- `orjson` serializes `inf` as `null`; the existing comment at `:137-138` stays true.

## Compatibility considerations
Fixtures change in the same release unit as the source row.

## Security considerations
N/A: tests.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_llm_client_timeout.py`
- `uv run ruff format tests/rag/test_llm_client_timeout.py`; `uv run ruff check tests/rag/test_llm_client_timeout.py`

## Completion criteria
- The boundary rejects short, long, boolean, and null-element responses; the finite/range pins pass with full-length fixtures.

## Out of Scope
Live endpoint testing (UNK-01).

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
- **Requirement ID**: REQ-002 (response boundary length and element type)
- **Source issue**: `issues/20261125-093154_ragrem009_rag-embedding-validation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-065349_ragrem009_rag-embedding-validation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-093804
- **Related target files**: `tests/rag/test_llm_client_timeout.py`
