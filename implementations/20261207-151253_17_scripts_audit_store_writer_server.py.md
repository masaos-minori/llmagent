## Goal
- Add the maintenance listener to the Audit Writer server so maintenance requests are served by the same worker that owns the store, with its own allow-list and its own kind vocabulary (REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/audit_store/writer_server.py`: the second listener, the peer allow-list check for it, the maintenance dispatch route, and the startup verification call. The runtime dispatch's three kinds and the existing queue semantics are not changed.

## Assumptions
- The worker thread is the only thread that touches either connection, so the existing thread-bound connection rule holds for the maintenance connection as well.
- Maintenance jobs share the same bounded queue as appends, so a purge cannot be starved by appends and cannot overtake them.
- The file is 10246 B and stays well under the 32768 B gate; the maintenance execution lives in `scripts/audit_store/maintenance_store.py`, `scripts/audit_store/retention.py` and `scripts/audit_store/integrity.py`, so this file only routes.

## Design decisions
- Two listeners, one worker: a second asyncio server on the maintenance socket with its own allow-list, dispatching to the same worker. A separate worker would break the rule that one thread owns a SQLite connection and would let a purge run concurrently with an append.
- Kind separation is enforced at dispatch, not by two server classes: the runtime dispatch refuses a maintenance kind as `bad_request` and the maintenance dispatch refuses `append` as `bad_request`, which is what AC-2 states.
- The maintenance connection is opened inside the worker, after the runtime store connection, so a startup verification failure refuses before any socket accepts a request.

## Alternatives considered
- A separate maintenance process: rejected, ADR-018 fixes one write owner for the audit store, and a second process would create a second writer.
- Serving maintenance on the runtime socket with a kind flag: rejected, AC-2 requires refusal, and the pinned three-kind set is the runtime guarantee.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`
### Procedure
- Accept the maintenance socket path, the maintenance allow-list and the verification depth as constructor arguments.
- `start` (line 137): create the second Unix listener in the same run directory, created owner-only by the entry point.
- `_run_worker` (line 109): open the maintenance connection through `scripts/audit_store/maintenance_store.py`, run the bounded startup verification through `scripts/audit_store/integrity.py`, then serve jobs; a verification failure sets the typed refusal before the listener accepts.
- `_handle_connection` (line 195): check the peer uid against the maintenance allow-list when the connection came from the maintenance listener; a peer outside it is refused.
- `_dispatch` (line 229): keep `hello`, `status` and `append`; add `maintenance_dispatch` (new) for the four maintenance kinds, which puts the job on the same queue and answers with the reply fields the protocol defines.
- `stop` (line 156): close the maintenance connection and remove the maintenance socket.
### Method
- The route is a lookup in `scripts/audit_store/maintenance_protocol.py`'s kind set; the worker executes the job by calling `scripts/audit_store/retention.py` or `scripts/audit_store/integrity.py`, so no execution logic is added to this file beyond the call.
- `status_snapshot` (line 179) keeps its fields; the maintenance counters are not added to it, which keeps the runtime status contract unchanged for the capacity plan.
### Details
- The maintenance socket file is created 0600 like the runtime socket, in the same owner-only run directory.
- A full queue answers `queue_full` for a maintenance job exactly as it does for an append: fail closed, no waiting.

## Compatibility considerations
- `tests/audit_store/test_ipc_protocol.py` pins the runtime request set and must keep passing unchanged.
- The entry point passes the new arguments, so this row and `scripts/audit_store/writer_main.py` land together.

## Security considerations
- The maintenance allow-list is checked before any request is read, so an unauthorized peer cannot probe the kind vocabulary.
- The authorizer, not this file, decides what the maintenance connection may do.

## Rollback considerations
- Revert the commit; the second listener disappears and the runtime path returns to the single-socket shape.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -q` — a maintenance kind on the runtime socket and an `append` on the maintenance socket are each refused as `bad_request`, a peer outside the maintenance allow-list is refused, and startup verification failure refuses before serving.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file; `uv run bandit -r scripts/ -c pyproject.toml` reports no new finding.
- `wc -c scripts/audit_store/writer_server.py` stays below 32768.

## Completion criteria
- Both sockets serve only their own kinds, the maintenance connection is used only by the worker, the startup verification runs before the first request is answered, and the runtime contract is unchanged (AC-1, AC-2, AC-4).

## Out of Scope
- The purge and verification algorithms, the operator commands, the configuration keys, and the health mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (the second, maintenance-only socket), `REQ-001` (the connection its requests use), `REQ-004` (startup verification before serving)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `scripts/audit_store/writer_server.py`, `tests/audit_store/test_writer_server.py`

### Companion test files
- `tests/audit_store/test_writer_server.py`
  - Procedure: model the new cases on the existing ones that drive the server over a real socket with an injected peer reader; cover the two cross-socket refusals, the maintenance allow-list refusal, the startup verification refusal, and that one worker thread touches both connections.
  - Validation: `uv run pytest tests/audit_store/test_writer_server.py -q` passes.
