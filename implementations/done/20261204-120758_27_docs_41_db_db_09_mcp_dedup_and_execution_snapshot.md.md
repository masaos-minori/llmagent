## Goal

Record the two-store boundary: execution state versus audit evidence.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 27): Modify: record that `tool_call_state` is execution state correlated with audit events by the logical call id, not audit evidence.

## Assumptions

- Lines 25-35 name the two stores and their owners; the store is never opened by the agent.
- Correction (verified 2026-12-06): the "never opened by the agent" clause is about `mcp_dedup.sqlite` and still holds. The doc has no correlation statement today: the only cross-store match it states is the `idempotency_key` bullet in `Purpose and ownership`, so the boundary sentence is added there as a new bullet rather than replacing an existing one.
- Correction (verified 2026-12-06): the audit-store write owner is recorded in `docs/41_db/db_10_audit_store.md` (ADR-018); there is no `docs/41_db/db_04_audit-tables-and-retention.md`, so the link points to `db_10` only and no claim is made that the audit destination is implemented.
- Correction (verified 2026-12-06): the join key is the logical call id plus `args_hash`; `call` is `operation_id` in the contract (`scripts/audit_store/events.py`) and the logical call id is the sole key of the `tool_call_state` row. The cross-layer reading procedure is owned by `mcp_06_06`, so the correlation is stated by link there rather than restated as a query procedure.
- Correction (verified 2026-12-06): the link form follows this doc's existing cross-doc style, a bare filename in the same directory for `db_08` and a `../22_mcp/` path for MCP docs.
- Correction (2026-12-06): the doc must not state that the audit destination is implemented. `db_10` records that the Audit Writer process, its IPC surface, and the query interface are not implemented and no deployed store file exists yet, so the boundary sentence says the event is recorded under the event contract that `db_10` owns, not that it lands in a store.

## Design decisions

- The doc owns the two-store contract and the column contract, so the boundary statement belongs here.

## Alternatives considered

N/A: calling `tool_call_state` audit evidence contradicts the single audit-store rule.

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure
State that `tool_call_state` is execution state correlated with audit events by the logical call id.

### Method
Keep the column contract; add the boundary sentence.

### Details
Lightweight docs row.



## Compatibility considerations

The DB docs are read by the docs ownership gate.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the execution-state boundary and the correlation key.

## Out of Scope

The audit query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-182519 | 20261206-182519 | Documentation-only cycle. Changed file: docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md, one new bullet in Purpose and ownership. |
| 2 | Update the documentation text per Procedure | Completed | 20261206-182519 | 20261206-182519 | Column contract left unchanged; the execution-state boundary and the correlation key added, the correlation stated by link to mcp_06_06, audit store by link to db_10 without claiming the destination is implemented. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-182519 | 20261206-182519 | Docs gates pass; tests/docs/test_db_ownership_boundaries.py 6/6 pass. Full suite deferred to the single end-of-batch run for unit F. |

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
- **Requirement ID**: REQ-006, REQ-012; AC-5, AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
