## Goal

Correct the File delete reference and the stale line numbers.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 24): Modify: record that the preserved File intent-before-`unlink()` behavior is the reference implementation, with the corrected line numbers.

## Assumptions

- `docs/00_index.md` MCP server spec row maps the per-server docs; the doc states the File behavior as current, and the issue's cited lines no longer match.

## Design decisions

- The preserved intent-before-`unlink()` order in `scripts/mcp_servers/file/delete_service.py` is the reference implementation the plan records.

## Alternatives considered

N/A: leaving stale line numbers documents a path that no longer matches the source.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure
State the behavior as the reference implementation and correct the cited line numbers.

### Method
Re-measure the cited lines against HEAD before writing them.

### Details
Lightweight docs row.



## Compatibility considerations

The per-server docs are read together with the audit doc.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The reference implementation and the line numbers match the current source.

## Out of Scope

The write path implementation, which Plan `auditsql003` row 36 owns.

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
- **Requirement ID**: REQ-010, REQ-012; AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
