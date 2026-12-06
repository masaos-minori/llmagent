## Goal

Record the correlation key that joins one operation's two records.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 23): Modify: record the correlation key for the intent and completion records.

## Assumptions

- Lines 17-36 describe correlation through the agent-side audit log and name the identifiers; the change records the logical call id as the join key.
- Correction (verified 2026-12-06): `build_write_audit_fields()` emits `call` as its fifth field (`scripts/shared/write_outcome.py`), and the events comment reads `call` as `operation_id` (`scripts/audit_store/events.py`); the GitHub writer passes the logical call id as `operation_id` (`scripts/mcp_servers/github/github_service_security.py`), so the doc's line 36 reading of `call` as the logical call id holds for that writer. The join key is therefore the logical call id, `args_hash` (a contract field, `AuditEvent.args_hash`), and `call`.
- Correction (verified 2026-12-06): `phase` is an `mcp_tool_exec` key of `DETAILS_ALLOW_LIST`, not a `tool_exec` one (owner decision of 2026-12-06), so the Agent-side pair of one operation is told apart by `outcome` — `allowed` for the intent record, `ok` for the completion record — while the GitHub dedicated records carry `phase` directly. This is the phase convention the doc must state, and it is what the File delete reference implementation uses.
- Correction (verified 2026-12-06): line 76 reads `dedup_unreplayable` as an interrupted call refused for a `non_retryable` tool. The gate now refuses a member of `NO_AUTO_RETRY_OUTCOMES` for every retry class (`scripts/mcp_servers/dedup_gate.py`, rule recorded by Plan row 22 in `mcp_03_01`), so this doc's clause is incomplete and is corrected here by link rather than restating the routing rule.

## Design decisions

- The doc owns cross-layer correlation and the reading procedure.

## Alternatives considered

N/A: no join key is stated for the intent side today.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Procedure
State the correlation key: the logical call id, `args_hash`, and the audit `call` field.

### Method
Name the key as the join between the intent and completion records of one operation.

### Details
Lightweight docs row.



## Compatibility considerations

The reading docs reference this section; `NC-004` keeps the query interface open in the governance doc.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the correlation key for both phases.

## Out of Scope

The canonical audit query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-181621 | 20261206-181621 | Documentation-only cycle. Changed file: docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md. Join key stated in the Idempotency and Dedup Fields section; the dedup_unreplayable clause corrected by link to mcp_03_01. |
| 2 | Update the documentation text per Procedure | Completed | 20261206-181621 | 20261206-181621 | Join key: logical call id, args_hash, and call (operation_id). Phase distinction recorded as outcome for the Agent pair, phase carried by the GitHub records. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-181621 | 20261206-181621 | Docs gates pass; tests/docs/test_db_ownership_boundaries.py 6/6 pass. |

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
- **Requirement ID**: REQ-006, REQ-012; AC-5
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
