## Goal
- Prove the maintenance path end to end in a real Writer process: append, purge across the retention boundary, verify from the anchor, detect a tampered row, and refuse startup when verification fails (REQ-002, REQ-003, REQ-004; AC-2, AC-3, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit

- The new file `tests/integration/test_audit_maintenance_roundtrip.py` (new). No production module is changed by this row.

## Assumptions
- The `integration` marker keeps this run out of the default suite, as in `tests/integration/test_audit_writer_roundtrip.py`; the Plan's validation sequence runs it explicitly.
- The Writer runs as a subprocess with a temporary store and two sockets in a temporary run directory, so the peer-credential check is the Writer's own effective uid.
- Tampering is done through a direct `sqlite3` connection in the test only, which is not a production path; the test asserts the store's own verification detects it.

## Design decisions
- Real sockets, not an injected reader: the point of this row is the two-socket separation and the process boundary, which a stand-in server cannot show.
- The test drives the maintenance path through the operator commands rather than by calling the modules directly, so the CLI, the protocol, the connection and the algorithm are covered in one run.
- Startup verification failure is tested by starting a second Writer against a store whose chain is broken, so the refusal is observed as a process exit code, which is the operator-visible contract.

## Alternatives considered
- Extend `tests/integration/test_audit_writer_roundtrip.py`: rejected, that file is the append-path evidence and mixing the maintenance path into it makes a failure ambiguous between the two paths.

## Implementation
### Target file
`tests/integration/test_audit_maintenance_roundtrip.py` (new)
### Procedure
- Module docstring: what the run proves and why the `integration` marker applies.
- A fixture that starts the Writer subprocess with a config carrying the retention values, and yields the two socket paths.
- `test_append_then_purge_stops_at_a_hold` (new): append rows past the cutoff, hold the stream, run `purge`, assert nothing was deleted, release, run `purge` again, assert the prefix was deleted and the anchor recorded.
- `test_verify_walks_from_the_anchor` (new): after a purge, run `verify` and assert no finding; then tamper one retained row through the direct connection and assert the finding names the stream and sequence.
- `test_startup_verification_refuses` (new): break a chain in a store that already has an anchor, start a Writer, assert the refusal and exit code 4.
- `test_maintenance_kind_on_runtime_socket_is_refused` (new): send `purge` to the runtime socket and assert `bad_request`; send `append` to the maintenance socket and assert `bad_request`.
### Method
- The subprocess uses the entry point with explicit `--config`, `--socket` and `--maintenance-socket` paths, so no production path is touched.
- Events are built with the same helpers the store tests use, so the appended rows are valid under `validate_event`.
- Cleanup closes the subprocess and removes the temporary directory in the fixture's `finally` block, so no leaked socket or store remains between runs.
### Details
- The cutoff is set through the test config with a small `retention_days`, so the test does not depend on the shipped value of 365.
- `occurred_at` values are set explicitly on the built events, since the store stamps `recorded_at` separately.

## Compatibility considerations
- The default suite must keep passing with this file added: the `integration` marker excludes it from the parallel run the Plan's full-suite command uses.
- The coverage gate counts only the production lines the test exercises, so the test must reach the purge, verification and CLI paths, not only the server.

## Security considerations
- No security claim is tested beyond the two cross-socket refusals, which are the AC-2 surface.

## Rollback considerations
- Revert the commit; the file is new, so removal is a single file deletion.

## Validation plan
- `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py tests/integration/test_audit_writer_roundtrip.py -q` — both roundtrips pass.
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on this file.
- `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` — no new failure, at least 90%.

## Completion criteria
- The five cases pass against a real Writer process, the purge stops at a hold, verification detects a tampered retained row, and startup refuses with the integrity exit code.

## Out of Scope
- Backup, restore, query and export, and the capacity and health mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the five cases against a real Writer subprocess | Completed | 2026-12-07 | 2026-12-07 | Implemented as `tests/integration/test_audit_maintenance_roundtrip.py` (new): the Writer subprocess is started with a test config carrying `retention_days = 1`, `batch_rows = 50`, `startup_verify_events = 5`, and both socket paths in the run directory; the operator commands run as their own processes so the CLI, the protocol, the connection and the algorithm are all in the run. Verification findings: (1) the store does not stamp the chain pointer (`scripts/audit_store/store.py` `append` stores the caller-supplied `previous_hash` as given), so the test carries the pointer from each append; without it the walk names the first retained row as unprovable and the run proves nothing. (2) `emit_purge_event` sets no `stream_id`, which `tests/audit_store/test_retention.py:457` pins, so the purge event lands in its own chain and the walk of the purged stream reports no finding: the procedure's "assert no finding" holds after a purge. (3) The CLI has no socket option (procedure 19), so the run sets `proto.SOCKET_ENV_VAR` to the runtime path and the maintenance path is the derived one, runtime path plus `writer_server.MAINTENANCE_SOCKET_SUFFIX` (`writer_server.py:62`); a Writer started with a non-default `--maintenance-socket` is not reachable from the CLI, so the test uses the derived path. (4) Exit code 4 comes only from the start path (procedure 18), so the startup case starts a second process without `--check`. (5) `run_purge` breaks at the first protected row (`retention.py:267-269`), so the stop case asserts `blocked=1` for three held rows, not 3. |
| 2 | Run the integration run and the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-07 | 2026-12-07 | 5 passed for this file; 16 passed for `tests/integration/test_audit_maintenance_roundtrip.py tests/integration/test_audit_writer_roundtrip.py`. ruff format and check pass, mypy clean on this file. `check_test_taxonomy.py` reports no findings, `check_db_separation.py` exits 0 (the test-only direct connection is the documented tamper path, not a production read path), `check_docstrings.py` reports no new violation, `uv run lint-imports` keeps the layer contract. Coverage note: the CLI runs as a subprocess, so its lines are not counted by `--cov`; the CLI is covered by `tests/audit_store/test_maintenance_cli.py` (procedure 19). diff-cover runs once at the end of the batch. |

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
- **Requirement ID**: `REQ-002` (the two sockets refuse each other's requests), `REQ-003` (a real purge run), `REQ-004` (verification detects a modified row and refuses startup)
- **Source issue**: `issues/20261207-100130_auditops001_audit-retention-integrity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-112218_auditops001_audit-retention-integrity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151253
- **Related target files**: `tests/integration/test_audit_maintenance_roundtrip.py`
