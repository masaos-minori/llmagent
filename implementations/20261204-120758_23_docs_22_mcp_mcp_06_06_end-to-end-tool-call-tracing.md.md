## Goal

Record the correlation key that joins one operation's two records.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 23): Modify: record the correlation key for the intent and completion records.

## Assumptions

- Lines 17-36 describe correlation through the agent-side audit log and name the identifiers; the change records the logical call id as the join key.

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
- **Requirement ID**: REQ-006, REQ-012; AC-5
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
