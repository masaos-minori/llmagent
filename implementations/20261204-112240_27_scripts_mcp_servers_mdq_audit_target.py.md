## Goal

Make the mdq target builder use the contract shape and the client.

## Scope
**Release unit**: D MCP consumers

Phase 6 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 27): Modify: the target value builder emits the contract shape through the client.

## Assumptions

- Vocabulary decision lands through Plan row 26 in the same phase.

## Design decisions

- The value builder must not build its own record fields.

## Alternatives considered

N/A: a local shape is the state the Plan removes.

## Implementation
### Target file
`scripts/mcp_servers/mdq/audit_target.py`

### Procedure
Emit the contract shape through the client instead of building record fields.

### Method
Keep the target value computation; replace the record build and write.

### Details
radon C (13.0) at HEAD; the complexity is pre-existing and this row does not add branches.

### Companion test files
- `tests/mcp_servers/mdq/test_audit_target.py`
  - Procedure: Assert the contract shape and the registered vocabulary.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_audit_target.py -q`.

## Compatibility considerations

Value builder for one server.

## Security considerations

N/A: record shape.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_audit_target.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The builder writes only through the client with the contract shape.

## Out of Scope

`scripts/mcp_servers/mdq/search.py` and `index_decision.py`, reference rows only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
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
- **Requirement ID**: REQ-005 (one record shape), REQ-006 (closed error vocabulary)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/mcp_servers/mdq/audit_target.py`, `tests/mcp_servers/mdq/test_audit_target.py`
