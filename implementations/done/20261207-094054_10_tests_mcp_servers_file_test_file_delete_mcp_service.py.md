## Goal
Remove the removed `audit_log_path` constructor argument from the delete MCP service tests (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
`tests/mcp_servers/file/test_file_delete_mcp_service.py` only.

## Assumptions
- Phase 2 rows apply in sequence: the contract, the delete service, the delete server and the write service first, then the test rows, so the file-server tests are run after the code rows are applied.
- The three constructions (the `service` fixture and two inline tests) build `DeleteFileService` with `allowed_dirs` and an unused audit path; nothing asserts the path.

## Design decisions
- Remove the keyword argument at each construction and change nothing else.

## Alternatives considered
N/A: mechanical removal of an argument that no longer exists.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_delete_mcp_service.py`
### Procedure
1. Remove `audit_log_path=str(tmp_path / "audit.log")` from the `DeleteFileService(...)` calls in the `service` fixture and in the two inline constructions.
2. Run ruff and remove imports left unused.

### Method
Mechanical edit at three call sites.

### Details
- The allowed-root tests that use the inline constructions still assert `FileAuthorizationError` with `match="allowed root"`; only their setup changes.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit together with the code rows.

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on `tests/mcp_servers/file/test_file_delete_mcp_service.py`.
- `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py -q` with at least one collected test, after the code rows are applied.
- `rg -n "audit_log_path" tests/mcp_servers/file/test_file_delete_mcp_service.py` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No construction passes an audit path and the module passes (REQ-003).

## Out of Scope
- `DeleteFileService` production code (its own row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-103731 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Three construction sites verified before editing and all edited (fixture + two inline). No imports became unused. No procedure correction needed. |
| 2 | Add or update tests per Validation plan | Completed | — | 20261207-103731 | This row is itself the test row. pytest tests/mcp_servers/file/test_file_delete_mcp_service.py: 21 passed; the allowed-root tests still assert FileAuthorizationError with match='allowed root'. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261207-103731 | ruff format/check pass. mypy: 3 findings, all pre-existing on unchanged lines. rg for audit_log_path: no match. Gates pass except generate_reference_table_check pending drift (Plan row 20). Docs steps N/A. |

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
- **Requirement ID**: REQ-003 (delete MCP service tests follow the removed audit path parameter)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `tests/mcp_servers/file/test_file_delete_mcp_service.py`
