## Goal

Move the Agent shape red line from logger assertions to client assertions.

## Scope
**Release unit**: E tests

Phase 7 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 40): Modify: the test-first red line for the Agent unit, asserted against the client rather than a logger.

## Assumptions

- 28 audit assertions today; `tests/agent/` has no audit fixture, so the shared fixture of Plan row 1 is the assertion target.
- Baseline measured on 2026-12-04: `tests/agent/` per-file totals are the reference; the recorded assertion counts are not reproducible from retained scan evidence.

## Design decisions

- Assertions are moved as a unit, not deleted, so the shape contract stays covered.

## Alternatives considered

N/A: deleting assertions would weaken coverage, which the Plan forbids.

## Implementation
### Target file
`tests/agent/test_audit_log_format.py`

### Procedure
Assert the contract shape through the client for approval, request, execution, and readiness records.

### Method
Replace logger-capture assertions with client-append assertions using the shared fixture; keep the field-meaning assertions.

### Details
The production shape definition is Plan row 7, which is not modified by this row.



## Compatibility considerations

The shape red line for the Agent unit; other Agent tests read the same fixture.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_audit_log_format.py -q`.
- Full validation per `rules/toolchain.md`; migrated assertions are `contract` tests against the closed vocabularies.

## Completion criteria

The file passes against the client model with no assertion removed.

## Out of Scope

The production shape definition (Plan row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-231325 | 20261205-231325 | `TestMcpAuditLogFormat` is now `TestMcpAuditRecordShape` and reads the event the client records through `build_event()` plus the shared fixture; the retired `_audit_log()` / `_build_audit_record()` imports are gone. Field meanings kept: `event`→`event_type`, `action`→`tool_name`, `target`→`target_id`, `ts`→`occurred_at`, `error_type`→`error_code`, `server_key`→ the client-stamped `service`. |
| 2 | Move the assertions as a unit per Validation plan | Completed | 20261205-231325 | 20261205-231325 | 18 MCP assertions moved as a unit, none removed (32 tests in the file: 18 MCP + 14 Agent). Two rewrites recorded: the dash spelling for an absent `session_id`/`request_id` has no contract carrier, so the pair now asserts the empty string; `detail="..."` is not in `DETAILS_ALLOW_LIST["mcp_tool_exec"]`, so the failure-kind assertion reads `error_code` and the free text is asserted as absent. Path-shaped detail values are compared as the sha256 hex `carry_value()` produces, and key ordering is asserted on the canonical `OPT_SORT_KEYS` serialization the store hashes. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | Targeted run passes (32 passed); ruff format + check clean. Full suite and coverage run once at batch close. |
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
- **Requirement ID**: REQ-014 (test-first pairing per release unit), REQ-007 (field meanings)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/agent/test_audit_log_format.py`
