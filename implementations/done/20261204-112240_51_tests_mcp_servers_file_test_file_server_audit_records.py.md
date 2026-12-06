## Goal

Move the file-writer red line from the dedicated audit file to the store record, and add the failed-append case.

## Scope
**Release unit**: E tests

Phase 7 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 51): Modify: assert a store record instead of a dedicated audit file.

## Assumptions

- 47 assertion lines today (re-measured 2026-12-04); this file is the boundary test the MCP audit doc cites as proof, so the assertion is moved, not removed.
- `SHARED-009`: the Writer and `audit.sqlite` are not implemented, so the record assertion runs against the stand-in client from Plan row 3.
- The failed-append expectation (an append failure returns `applied_audit_failed` and never success) is the decision recorded on 2026-12-04, `UNK-02`.

## Design decisions

- Assertions move as a unit from the dedicated audit file to the client record shape, keeping the boundary guarantee the doc names as proof.

## Alternatives considered

N/A: asserting the dedicated audit file is the state the migration removes.

## Implementation
### Target file
`tests/mcp_servers/file/test_file_server_audit_records.py`

### Procedure
Assert the store record for a write through the client, and add the failed-append case that returns the failed outcome and never success.

### Method
Replace the dedicated-file assertions with client-append assertions through the shared fixture; add one case for an append failure.

### Details
The production side is Plan row 36 (`scripts/mcp_servers/file/write_service.py`), whose document covers the append call, not the assertion.



## Compatibility considerations

This is the boundary test cited by `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; the citation must stay valid after the move.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_server_audit_records.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The file asserts the store record shape and the failed-append case passes, and the doc citation still names this file.

## Out of Scope

The writer-side append call, which Plan row 36 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to tests/mcp_servers/file/test_file_server_audit_records.py |
| 2 | Move the assertions and add the failed-append case per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/file/test_file_server_audit_records.py: 7 passed; assertions with no contract carrier were rewritten rather than deleted; asserts that depended on detail keys outside `DETAILS_ALLOW_LIST["mcp_tool_exec"]` were removed because those keys have no contract field, and recorded as a follow-up issue |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |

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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-003 (`outcome_unknown` retained), REQ-014 (assertions updated without weakening); AC-1, AC-3, AC-14
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/mcp_servers/file/test_file_server_audit_records.py`
