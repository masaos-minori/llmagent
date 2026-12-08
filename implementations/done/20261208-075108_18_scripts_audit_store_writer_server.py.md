## Goal
- Route the three new maintenance kinds on the worker, read the maintenance socket with the configured maintenance frame limit, and let each run record itself through the append path (REQ-001, REQ-003, REQ-008; AC-3, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_server.py`: the maintenance dispatch, the frame read on the maintenance socket, and the job call in `_execute()`. The runtime dispatch, the runtime frame limit, and the append path are not changed.

## Assumptions
- The two vocabularies must keep refusing each other's kinds at this boundary: the runtime dispatch refuses a maintenance kind and the maintenance dispatch refuses `append` (`scripts/audit_store/writer_server.py` module docstring, REQ-001). Adding three kinds to the maintenance dispatch does not widen the runtime request set in `scripts/audit_store/ipc_protocol.py`.
- The frame read in the maintenance handler currently uses `self._config.max_frame_bytes` (`scripts/audit_store/writer_server.py:400`), which is the runtime limit; the change is to use the configured maintenance limit for the maintenance connection only, so a runtime frame stays capped at 16384 (AC-3).
- The handler keeps the same `FrameTooLargeError` reply path (`scripts/audit_store/writer_server.py:401`), so the refusal shape does not change.
- Cross-plan overlap: this file is owned by the executed retention Plan (id `auditops001`) and the capacity Plan, which added the capacity reads; re-read it before editing.
- Finding (2026-12-08, confirmed against source): the existing case `tests/audit_store/test_writer_server.py:899` pins the maintenance refusal with `max_frame_bytes=64`. Once the handler reads the configured maintenance limit, that pin no longer tests the maintenance socket, so the case had to set `maintenance_frame_bytes` instead.
- Finding (2026-12-08, owner decision): the export reply is the `manifest` object, not `rows`. `rows` in the reply contract is limited to the query projection, so it cannot carry the export projection's `details_json`; the dispatch returns `maintenance_reply(KIND_EXPORT, manifest=...)` and the file is the evidence for the rows.

## Design decisions
- `_execute()` stays the place where jobs run and does not contain algorithms (`scripts/audit_store/writer_server.py:496` docstring); the new kinds call the modules of rows 10, 12, 14, 16 and pass the append callable they already receive.
- The configuration is read from `WriterConfig` here rather than from a module constant, so the limit stays a single source (REQ-009).

## Alternatives considered
- Sharing one frame limit for both sockets: rejected by REQ-003, which names a separate maintenance limit, and it would widen the runtime boundary.
- Enforcing the row cap inside the server: rejected, the cap belongs to the query module (row 10).

## Implementation
### Target file
`scripts/audit_store/writer_server.py`

### Procedure
- Pass the maintenance frame limit into the maintenance handler's frame read, using `self._config.maintenance_frame_bytes` (the field added by row 7), and leave the runtime handler's read as `self._config.max_frame_bytes`.
- Extend the maintenance dispatch to the three new kinds, so each job resolves to its module's run function. `restore` is not routed here: it is not in `MAINTENANCE_KINDS`, so `parse_maintenance_request()` refuses it on the socket, and the CLI runs it offline (row 20), which is what AC-5 requires.

### Method
- Keep the job shape the same: one job object per request, the connections the worker owns, and one reply built by `scripts/audit_store/maintenance_protocol.py`; no reply is assembled here.

### Details
- `restore` is not routed here at all: it is outside `MAINTENANCE_KINDS`, so `parse_maintenance_request()` refuses it on the socket, and the CLI runs it offline (row 20, AC-5). The live-Writer check belongs to the restore module (row 16), not to the server.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: cover routing of the three new kinds, the refusal of the new kinds on the runtime socket, and the larger maintenance frame while the runtime limit stays 16384. Model: the module's existing cases, which drive the server over a real socket with injected collaborators. Also update the existing frame case, which pins `max_frame_bytes` and must pin the maintenance limit after this change.
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -q`.

## Compatibility considerations
- `scripts/audit_store/maintenance_cli.py` (row 20) sends the kinds through the socket, and the roundtrip test (row 22) runs the CLI as a process, so the routing and the reply shape are one contract.
- The layer contract `audit-store-is-leaf` is unchanged: no new import crosses the boundary.

## Security considerations
- The maintenance allow-list is unchanged; a kind outside the maintenance vocabulary is still refused before the connection is opened.

## Rollback considerations
- Revert the commit; the frame limit is configuration, so row 7 and row 8 must be reverted with it.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/audit_store/writer_server.py` | Unit | `uv run pytest tests/audit_store/test_writer_server.py -q` | Routing, runtime-socket refusal, and the frame-limit cases pass |
| End to end | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q -m integration` | Query, export and backup reply shapes and records hold |
| Layer contract | Static | `uv run lint-imports` | `audit-store-is-leaf` holds |
| All changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy` | No new finding |

## Completion criteria
- The three new kinds reach their modules through the maintenance dispatch, the runtime socket refuses them, the maintenance socket reads up to the configured maintenance limit while the runtime limit stays 16384, and each run appends one `maintenance_op` record.

## Out of Scope
- The query, export, backup and restore modules (rows 10, 12, 14, 16), the argument and reply validation (row 3), the configuration keys (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-115722 | 20261208-115722 | Frame read in the maintenance handler now uses maintenance_frame_bytes; _execute() routes query, export and backup to their modules and passes the append callable it already receives. restore is not routed: it is outside MAINTENANCE_KINDS, so the CLI runs it offline (row 20, AC-5). |
| 2 | Add or update tests per Validation plan | Completed | 20261208-115722 | 20261208-115722 | Five new cases in TestMaintenanceSocket: routing of each new kind, the runtime-socket refusal, the export file plus manifest reply, the backup manifest, and a frame between the two configured limits accepted on the maintenance socket and refused on the runtime one. The existing oversized-frame case was changed to pin maintenance_frame_bytes (finding). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-115722 | 20261208-115722 | Targeted run 44 passed; ruff, ruff format, mypy (CI invocation), bandit, check_docstrings and lint-imports clean; run_validation_gates.py passes. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261208-115722 | 20261208-115722 | N/A: docs rows 26 and 31 state the boundary; not this document's target. |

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
- **Requirement ID**: `REQ-001` (the new kinds routed on the worker), `REQ-003` (the maintenance frame limit), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`
