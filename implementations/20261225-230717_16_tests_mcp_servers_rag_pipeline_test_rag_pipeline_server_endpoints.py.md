## Goal
- Remove the duplicated test_unknown_tool_returns_error_result copy.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- REQ-003 purpose and frozen acceptance criteria from the source Plan define done; this document only operationalizes it.

- Cross-plan overlap (Step 2 finding): rows of this Plan are also rows of the Frozen Plans tmmcp001/tmmcp003 (mcp files), tmshared001 (shared files), and tmagent005 (agent policy file). Judged compatible / sequencing-only: implement this Plan before those Plans (the memo batch order), and the tm Plans re-measure their error counts at their own implementation time. The new helper modules land under `tests/mcp_servers/`, which the frozen tmmcp003 slice gates as a whole directory: write them with type annotations so the future directory gate passes without new fixes.

## Design decisions
Keep the copy in the github file (its home), delete the rag_pipeline copy.

## Alternatives considered

## Implementation
### Target file
`tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`

### Procedure
- Delete this file's `test_unknown_tool_returns_error_result` (AST-identical copy of the github endpoints test, hash-verified 2026-12-25); the github original stays.

### Method
- Removal only; no replacement needed because the server-agnostic contract remains asserted in `tests/mcp_servers/github/test_github_server_endpoints.py`.

### Details
- `REQ-003` (remove the byte-identical endpoint copy).

## Compatibility considerations
N/A: test-only change; pinned contracts preserved per the Plan's acceptance criteria.

## Security considerations

## Rollback considerations

## Validation plan
- `uv run pytest tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py tests/mcp_servers/github/test_github_server_endpoints.py -q`.

## Completion criteria
- The duplicated name exists exactly once across the two endpoint files; rag_pipeline-only tests still pass.

## Out of Scope
- No change under `scripts/`; other test files named in the Plan's rows are handled by their own documents (one file per document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Verify pinned test contracts unchanged (Validation plan) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | |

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
- **Requirement ID**: `REQ-003` (source Plan)
- **Source issue**: issues/20261225-194707_testdup001_consolidate-duplicated-test-bodies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200320_testdup001_consolidate-duplicated-test-bodies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-230717
- **Related target files**: `tests/mcp_servers/rag_pipeline/test_rag_pipeline_server_endpoints.py`
