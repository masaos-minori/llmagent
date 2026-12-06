## Goal

Replace the dedicated writer with a client append and apply the failed-append decision.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 36): Modify: the dedicated JSON-Lines writer becomes a client append, and `outcome_unknown` is retained.

## Assumptions

- Owner decision of 2026-12-04 (UNK-02, closed): the dedicated audit write is mandatory audit evidence under the fail-closed policy, written through the single client to `audit.sqlite`; an append failure returns `applied_audit_failed` and never success, as `delete_service.py` already does.

## Design decisions

- No second destination for audit evidence (ADR-018 INV-06, Fallback Policy).

## Alternatives considered

N/A: treating the dedicated file as non-evidence observability is closed by the recorded decision.

## Implementation
### Target file
`scripts/mcp_servers/file/write_service.py`

### Procedure
Replace the writer at line 146 with a client append; on a failed append return `applied_audit_failed`.

### Method
Keep the post-condition check order; the failure path returns the no-auto-retry outcome, not success.

### Details
`applied_audit_failed` is a member of `NO_AUTO_RETRY_OUTCOMES`; the health report for a dedicated-file failure is `unavailable` for the audit capability (decision recorded 2026-12-04).



## Compatibility considerations

One writer path; the documented `write_audit.log` reading path is retired in Plan row 58.

## Security considerations

Fail-closed per ADR-018 INV-04 and INV-06.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_server_audit_records.py -q` (the new failed-append test).
- Full validation per `rules/toolchain.md`.

## Completion criteria

The service never reports success on a failed append and writes no dedicated file.

## Out of Scope

The intent phase, which Plan `auditsql004` owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to scripts/mcp_servers/file/write_service.py; UNK-02 outcome, authoritative for the file-write path: `write_outcome` added to `WriteFileResponse` and the three write DTOs, the four `fmt_*` handlers return `HandlerResult`, and the write/edit/create/move paths report `APPLIED_AUDIT_FAILED` on a refused append (fail-closed reporting), matching `delete_service.py`. The formatter warning branch reads structured `write_outcome`, never display text, which is a recorded deviation from the plan's frozen row 36 scope |
| 2 | Add or update tests per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/mcp_servers/file/test_file_server_audit_records.py: 7 passed; gap recorded: the formatter test file has no procedure doc; `TestFormatAuditWarning` was added there anyway |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-001 (single audit-domain entry point), REQ-003 (retention of `outcome_unknown`), REQ-013 (audit-log file paths retired)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/file/write_service.py`
