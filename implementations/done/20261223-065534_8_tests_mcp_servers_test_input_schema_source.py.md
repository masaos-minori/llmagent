## Goal
- Remove the exception record for `rag_pipeline_tools.py` so the input-schema-source check passes with no record (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tests/mcp_servers/test_input_schema_source.py` only.
- Not in scope: the scan or record logic; other tests.

## Assumptions
- The module exists (created and committed by the mcpconv004 Plan) with a one-record `EXCEPTIONS` tuple, a test `test_exactly_one_exception_record_exists`, and synthetic record tests that use their own source text, so they stay valid with an empty tuple.
- This procedure runs after the tools procedure (seq 4): while a literal remained the check would fail without the record.
- Overlap judgment: no other open Plan targets this file.

## Design decisions
- Keep the record machinery (`ExceptionRecord`, `record_problem`, `scan_problems`) for future records; only the shipped tuple becomes empty.

## Alternatives considered
- Delete the record machinery: rejected, its negative tests still prove the expiry and completeness rules for the next exception.

## Implementation
### Target file
`tests/mcp_servers/test_input_schema_source.py`

### Procedure
1. Set `EXCEPTIONS` to an empty tuple and update its comment.
2. Replace the one-record test with a no-record test.
3. Update the module docstring sentence about the exception.

### Method
- `EXCEPTIONS` (`tests/mcp_servers/test_input_schema_source.py`): `EXCEPTIONS: tuple[ExceptionRecord, ...] = ()` with a comment that no module is excepted and a record is added only with an owner and an expiry.
- `test_exactly_one_exception_record_exists`: rename to `test_no_exception_record_remains` (new) and assert `EXCEPTIONS == ()`.
- Docstring: change "One module is covered by a dated exception record" to say a module may be covered by a dated record and that none is held now.

### Details
- Confirm `test_shipped_tools_modules_follow_the_rule` passes with the empty tuple; it then proves no `rag_pipeline_tools.py` literal remains.

## Compatibility considerations
- Test-only change.

## Security considerations
- N/A.

## Rollback considerations
- Revert the commit (the check then fails until the record returns or the tools are reverted).

## Validation plan
| Target File/Module | Testing Strategy | Command | Expected Outcome |
|---|---|---|---|
| `tests/mcp_servers/test_input_schema_source.py` | The check on the migrated tree | `uv run pytest tests/mcp_servers/test_input_schema_source.py tests/mcp_servers/test_tool_schema_contract.py -q` | Passes with no exception record |
| Static | ruff, mypy, taxonomy | `uv run ruff check tests/mcp_servers/test_input_schema_source.py`, `uv run mypy tests/mcp_servers/test_input_schema_source.py`, `uv run python tools/check_test_taxonomy.py` | Clean |

## Completion criteria
- The check passes with no exception record (AC-5).

## Out of Scope
- The scan and record logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Empty `EXCEPTIONS` and update the no-record test and the docstring | Completed | 20261223-074134 | 20261223-074134 | EXCEPTIONS emptied; no-record test and docstring updated |
| 2 | Run the check and the static commands | Completed | 20261223-074134 | 20261223-074134 | guard and schema contract tests pass with no record |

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
- **Requirement ID**: REQ-005 (the exception record is removed and the check passes with none)
- **Source issue**: issues/20261222-100232_mcpconv005_rag-pipeline-schema-models.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-221956_mcpconv005_rag-pipeline-schema-models.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065534
- **Related target files**: `tests/mcp_servers/test_input_schema_source.py`
