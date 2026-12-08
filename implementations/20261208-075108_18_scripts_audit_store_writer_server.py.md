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
- Extend the maintenance dispatch to the three new kinds and the offline `restore` kind, so each job resolves to its module's run function.

### Method
- Keep the job shape the same: one job object per request, the connections the worker owns, and one reply built by `scripts/audit_store/maintenance_protocol.py`; no reply is assembled here.

### Details
- `restore` is routed only when the live-Writer refusal has already passed in the restore module (row 16), so the server does not implement that check twice.

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: cover routing of the three new kinds, the refusal of the new kinds on the runtime socket, and the larger maintenance frame while the runtime limit stays 16384. Model: the module's existing cases, which drive the server over a real socket with injected collaborators.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on row 7's field names |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion row 19 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs rows 26, 31 state the boundary; not this document's target |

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
