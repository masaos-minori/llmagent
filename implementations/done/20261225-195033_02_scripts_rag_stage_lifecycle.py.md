## Goal
Remove RAG pipeline state that only tests use.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: remove the three attributes and the `SearchDiagnostics` import.

## Assumptions
N/A: none

## Design decisions
- Make the four connection values the only inputs and the run result the only output.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/rag/stage_lifecycle.py`
### Procedure
Modify: remove the three attributes and the `SearchDiagnostics` import.
### Method
Edit in place; no behavior change.
### Details
Unread state.

### Companion test files
- `tests/rag/test_stage_lifecycle.py`
  - Procedure: Modify: assert on the run result.
  - Validation: `uv run pytest tests/rag/test_stage_lifecycle.py -q`
- `tests/rag/test_stage_observability.py`
  - Procedure: Modify: fix the module docstring.
  - Validation: `uv run pytest tests/rag/test_stage_observability.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Each one is re-expressed on `PipelineRunResult`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/rag tests/mcp_servers/rag_pipeline -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n db_config scripts/rag/db_connection.py` and `rg -n 'last_stage_results|last_fetch_result|last_search_diagnostics' scripts/rag` return nothing. `tests/rag` and `tests/mcp_servers/rag_pipeline` pass.

## Out of Scope
Stage order, stage statuses and the MCP service.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-195125 | 20261225-195125 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-195125 | 20261225-195125 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-195125 | 20261225-195125 | Implemented and verified |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-170229_ragsurface001_remove-test-only-pipeline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-195026_ragsurface001_remove-test-only-pipeline.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-195033
- **Related target files**: `scripts/rag/stage_lifecycle.py`, `tests/rag/test_stage_lifecycle.py`, `tests/rag/test_stage_observability.py`
