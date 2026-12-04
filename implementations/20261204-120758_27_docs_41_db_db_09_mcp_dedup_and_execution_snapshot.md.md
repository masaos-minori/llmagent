## Goal

Record the two-store boundary: execution state versus audit evidence.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 27): Modify: record that `tool_call_state` is execution state correlated with audit events by the logical call id, not audit evidence.

## Assumptions

- Lines 25-35 name the two stores and their owners; the store is never opened by the agent.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Update the documentation text per Procedure | Pending | — | — | |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Pending | — | — | |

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
