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
- Amendment 2026-12-07 (owner decision, recorded in the Plan's Blocker Log): only the maintenance socket path is a constructor argument, because the allow-list and the verification depth are already `WriterConfig` fields and the configuration is the single source for them. The maintenance allow-list is resolved by `writer_config.effective_uids`, the rule an empty allow-list already has, so the two lists are not resolved by two policies. `run_purge` gained the optional `stream_id` restriction that the purge argument implies, so this file calls and does not filter results.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-07 | 2026-12-07 | Implemented in scripts/audit_store/writer_server.py: `start` creates the second Unix listener in the same run directory and chmods it 0600; the maintenance handler checks the peer uid against the maintenance allow-list before the first request is read; `maintenance_dispatch` parses the request and puts the job on the same bounded queue; `_run_worker` opens the maintenance connection after the store connection and runs the bounded startup verification before serving, so a verification failure is re-raised by `start` before any socket exists; `stop` closes both listeners, drains the queue, closes the maintenance connection and removes the maintenance socket file. Only the call is added here: `_execute` calls `retention.run_purge`, `retention.create_hold`, `retention.release_hold` and `integrity.verify_stream` or `verify_all`, and builds the reply with `maintenance_protocol.maintenance_reply`. Verification findings written into the procedure: (1) The Plan assigned the execution of `hold` and `release` to no target row; see the Blocker Log row. (2) `MAINTENANCE_ARGS` allows `stream_id` for `purge`, which `run_purge` could not honour because it walked every stream; owner decision of 2026-12-07: `run_purge` takes an optional `stream_id`, so this file still only calls. (3) `effective_allowed_uids` resolved only the runtime list, so `scripts/audit_store/writer_config.py` gained `effective_uids` and `effective_allowed_uids` is now a thin wrapper that calls it; the rule for an empty list stays in one place. (4) The Procedure lists the allow-list and the verification depth as constructor arguments, but both are already `WriterConfig` fields, so only the socket path is an argument (owner decision of 2026-12-07) and the other two are read from the configuration. (5) The default maintenance path is the runtime path with `MAINTENANCE_SOCKET_SUFFIX`, the same rule the entry point applies to `--maintenance-socket`, kept as a module constant so the two do not state it differently. (6) The protocol requires only `scope` for `hold`, so a hold that names no identifier takes the job identifier, which is also the purge `run_id`. (7) The runtime dispatch already refuses a maintenance kind through its default `bad_request` branch; the comment names it as the AC-2 refusal, and `append` is refused here because `parse_maintenance_request` rejects a kind outside the maintenance vocabulary. (8) `request_timeout_seconds` is the only timeout, so a purge longer than it answers `store_refused` while the worker continues; no maintenance timeout exists in the configuration, so none was invented. (9) `stop` removes the maintenance socket file, while the runtime socket file is removed by the entry point: the asymmetry is this procedure's own `stop` line, recorded rather than changed. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-07 | 2026-12-07 | Added to tests/audit_store/test_writer_server.py, modelled on the cases that drive the server over a real socket: a maintenance kind on the runtime socket is refused, `append` on the maintenance socket is refused, a peer outside the maintenance allow-list is refused while the same peer is served on the runtime socket, `queue_full` for a maintenance job on a saturated queue, a broken row inside the window refuses `start` before either socket exists, a row outside the configured window is not checked at startup but is reported by `verify`, hold then purge then release through the maintenance socket, and one worker thread owns both connections. Added at the end of the batch, for the error branches of the maintenance handler: unreadable peer credentials close the connection, an oversized frame answers `frame_too_large`, a garbage frame answers `bad_request`, and a maintenance connection that fails when it is asked to run a job answers `store_refused`. 33 tests pass. Two further findings: (1) the worker-loop guard that skips a job whose requester gave up before the job started has no public path that cancels the job, so covering it would require asserting on an internal future and it stays uncovered; (2) `max_frame_bytes` accepts a value smaller than an error reply (about 40 bytes), and `_send` encodes the reply with the same limit, so such a configuration closes the connection instead of answering `frame_too_large`; recorded, not changed, and the test uses a limit that fits the reply. The test-file mypy scope note from procedure 2 still applies, and this file already reported the `type: ignore` findings on its `_event` helper before this change. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | ruff format and check pass on the module and on this test file; mypy clean on the module, `retention.py` and `writer_config.py`; bandit reports no finding on this file; `wc -c` 18308 B, below the 32768 B gate. `uv run lint-imports` keeps the layer contract, `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0. pytest: 33 passed for this file, 311 passed for tests/audit_store, 16 passed for the two audit roundtrip files. The end-of-batch diff coverage is 97% (`writer_server.py` 97.1%: the worker-loop guard line and the maintenance handler's peer-closed lines are uncovered). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | No frozen row assigns the execution of `hold` and `release`: row 7 defines the kinds and arguments, row 8 grants `INSERT` and `DELETE` on `audit_legal_holds` without a function, row 9 reads the scopes for coverage, row 19 sends the request, and `tests/audit_store/test_retention.py` inserted holds with raw SQL, so no test showed that no module writes the table. `REPLY_FIELDS` also had no field that could carry the result of those two kinds. Resolution: the owner decided on 2026-12-07 that `create_hold` and `release_hold` live in `scripts/audit_store/retention.py` (row 9), that `created` and `released` are added to `REPLY_FIELDS` (row 7), that the `legal_hold` flag is not written, and that `run_purge` gains the optional stream restriction the purge argument implies. Recorded in the Plan's Blocker Log and in procedures 7 and 9; this dispatch calls those functions. | Yes | 2026-12-07 |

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
