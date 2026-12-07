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
| 1 | Write the five cases against a real Writer subprocess | Pending | — | — | |
| 2 | Run the integration run and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
