## Goal
Make the pipeline fixture answer embed requests with a full-length vector so the observability assertions keep testing stage status and not the new boundary rejection.

## Scope
**Release unit**: contract helper with its pinned call sites

## Assumptions
- Added to the Plan as a fallout row (20261209): `tests/rag/test_stage_observability.py:50` sets the response body to `{"embedding": [0.1]}` for every request.
- Depends on the row 3 document.

## Design decisions
- Build the body with `orjson.dumps({"embedding": [0.1] * get_embedding_dims()})` (or the file's existing JSON helper).

## Alternatives considered
N/A: fixture-only row.

## Implementation
### Target file
`tests/rag/test_stage_observability.py`
### Procedure
- Update `_make_pipeline` (`tests/rag/test_stage_observability.py:47-52`) as above.
### Method
- Run the whole file; if a stage status assertion depended on the failure path, keep the assertion and fix the fixture, never the reverse.
### Details
- Check for other short bodies with `rg '"embedding"' tests/rag`.

## Compatibility considerations
Same release unit as row 3.

## Security considerations
N/A: tests.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/test_stage_observability.py`
- `uv run ruff format tests/rag/test_stage_observability.py`; `uv run ruff check tests/rag/test_stage_observability.py`

## Completion criteria
- The file passes with the response-boundary length rule active and no assertion weakened.

## Out of Scope
Stage behavior changes.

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
- **Related target files**: `tests/rag/test_stage_observability.py`
