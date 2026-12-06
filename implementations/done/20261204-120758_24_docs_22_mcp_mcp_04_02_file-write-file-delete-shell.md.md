## Goal

Correct the File delete reference and the stale line numbers.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 24): Modify: record that the preserved File intent-before-`unlink()` behavior is the reference implementation, with the corrected line numbers.

## Assumptions

- `docs/00_index.md` MCP server spec row maps the per-server docs; the doc states the File behavior as current, and the issue's cited lines no longer match.
- Correction (re-measured 2026-12-06, HEAD `7df285b9c3aa`): the doc cites no line numbers today; it names the functions. `docs/22_mcp/mcp_02_03` and this doc's File delete section already state the order, and line 58 states the intent-record → delete → `_verify_deleted()` → completion-record order, while line 34 states that the dedicated write record is written after the postcondition check. So this row's change is to state that order as the reference implementation and add corrected line numbers, not to replace a stale citation. Measured: `scripts/mcp_servers/file/delete_service.py::_write_audit_log` is at line 100 (`fail_closed=True` on the intent phase); `write_service.py::write_file` appends after `_verify_written_size()`.
- Correction (2026-12-06): the corrected line numbers are recorded here, not written into the doc. `docs/00_governance/governance_02_documentation-metadata.md` "Information to be Deleted or Compressed Normally" puts implementation details at the file path or line number level in the removable category, so the doc keeps function names and the measurements stay in this procedure. Re-measured against current source: `delete_service.py::_write_audit_log` at line 100 with `phase` defaulting to `completion` and `fail_closed` defaulting to `False`; `delete_file` calls it fail-closed with `phase="intent"` before `target.unlink()`, then `_verify_deleted()`, then the completion record. `delete_directory` uses the same order. `write_service.py::write_file` is at line 198 and calls `_verify_written_size()` at line 211 before the append; its writer takes no `phase` argument and its record is the completion record. The doc's stated order matches the source, so no citation is stale.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-181830 | 20261206-181830 | Documentation-only cycle. Changed file: docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md (Postcondition verification bullet). |
| 2 | Update the documentation text per Procedure | Completed | 20261206-181830 | 20261206-181830 | Order stated as the reference implementation with the phase-model link; line numbers kept in this procedure per governance_02, where the doc names functions only. No stale citation found. |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-181830 | 20261206-181830 | Docs gates pass; tests/docs/test_db_ownership_boundaries.py 6/6 pass. |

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
