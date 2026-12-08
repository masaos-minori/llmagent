## Goal
- Extend the maintenance roundtrip with query, export and backup run against a real Writer, so the reply shapes, the export file, and the audited records are proven end to end (REQ-002, REQ-004, REQ-008; AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/integration/test_audit_maintenance_roundtrip.py`: new cases for the three commands. The existing cases, the subprocess harness, and the `integration` marker are not changed.

## Assumptions
- The harness already starts the Writer as a subprocess on a temporary store with both sockets in the same run directory (`tests/integration/test_audit_maintenance_roundtrip.py:1-7`), and one operator command is one subprocess (`tests/integration/test_audit_maintenance_roundtrip.py:100-105`); the new cases use that harness, not an in-process client.
- The records are read back from the store through the test's existing read helper, so AC-6 is checked as stored data, not as the printed reply.
- The configured values come from a test configuration written into the temporary run directory; the shipped /opt/llm paths are not touched (the session isolation fixture in `tests/conftest.py`).

### Verification findings (2026-12-08)
- The harness writes only `store_path`, `retention_days`, `batch_rows` and `startup_verify_events`, so a query, export or backup run would use the shipped defaults for the export and backup roots. `tests/conftest.py`'s `_WRITABLE_STATE_RE` rewrites `/opt/llm/(db|storage|offsets|deadletter|rag-src|logs|memory)` only, so the isolation guard cannot catch the export root or the backup root: the test configuration names both roots inside the workdir.
- The CLI has no `--config` option, so the test configuration reaches the subprocess only through `AUDIT_WRITER_CONFIG_PATH` (`scripts/audit_store/writer_config.py:27`); `_env_for()` sets it, otherwise the operator command reads the shipped configuration file.
- The existing read helper selects `event_seq` only, so AC-6 is checked with a separate read of `event_type`, `source`, `outcome` and `details_json`. Maintenance records are read by event type because the modules stamp no stream.
- Two source gaps were found by these cases and fixed with owner decisions of 2026-12-08 (see the Blocker Log): the maintenance reply send side, and the stored chain pointer.

## Design decisions
- One case per command plus one case that reads the appended record, rather than one combined run, so a failure names which reply shape broke.
- The largest-reply case (AC-4) uses the configured row cap, which the test sets to the shipped value so the assertion measures the real cap, not a smaller test value.

## Alternatives considered
- Asserting the printed CLI output only: rejected, the reply shape and the stored record are the contract; the printed line is covered by row 21's unit cases.

## Implementation
### Target file
`tests/integration/test_audit_maintenance_roundtrip.py`

### Procedure
- Add a query case that asserts the reply field set, the row count, `truncated`, and the refusal of a filter column outside the whitelist through the CLI's error path.
- Add an export case that asserts the file is inside the configured export root with `0600` permissions and that the root is `0700`.
- Add a backup case that asserts the generation is in the backup root and that its manifest describes a verified generation.
- Add one case that reads the three `maintenance_op` records from the store.
- Add the largest-reply case, which asserts that a full-cap reply is delivered on the maintenance socket
  at the configured limit and that the runtime default cannot read it. This is the case that exposed the
  send-side gap recorded in the Blocker Log.
- Harness changes required by the findings above: `_env_for()` sets `AUDIT_WRITER_CONFIG_PATH`, `_start()`
  names the export and backup roots inside the workdir and the read bounds the cases assert, `_rows()` stays
  unchanged and a new `_records()` read covers the record fields, and `_reply()` takes the frame limit the
  reply is read with.

### Method
- Reuse the existing subprocess helper and the existing fixture-scoped store; do not add a new fixture.

### Details
- The cases keep the `pytestmark = pytest.mark.integration` at `tests/integration/test_audit_maintenance_roundtrip.py:36`, so they stay out of the default suite.

## Compatibility considerations
- `tools/check_conftest_integrity.py` and the integration marker list in `pyproject.toml` are unchanged.

## Security considerations
- N/A: test file only; the run stays inside a temporary directory.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/integration/test_audit_maintenance_roundtrip.py` | Integration | `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q -m integration` | The query, export, backup and record cases pass |
| Conftest integrity | Static | `uv run python tools/check_conftest_integrity.py` | Pass |

## Completion criteria
- A query, an export and a backup each complete through a real Writer, the export file carries the asserted permissions, the manifest describes a verified generation, and one `maintenance_op` record exists per run with the contract fields.

## Out of Scope
- The recovery drill (row 23), the modules themselves (rows 10, 12, 14), the CLI printing (row 20).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-124654 | 20261208-124654 | tests/integration/test_audit_maintenance_roundtrip.py. Harness findings applied: AUDIT_WRITER_CONFIG_PATH in _env_for(), export and backup roots named inside the workdir, _records() read for the record fields. Two source gaps fixed by owner decision of 2026-12-08 (Blocker Log): writer_server _send() uses the limit of the socket it writes to, store append stores the pointer resolved from the head. |
| 2 | Add or update tests per Validation plan | Completed | 20261208-124654 | 20261208-124654 | 11 cases pass, 6 new (query reply shape, whitelist refusal through the CLI error path, export file and root modes, backup generation and manifest, full-cap reply delivered at the configured limit, three maintenance_op records). Companion pins added in tests/audit_store/test_writer_server.py and tests/audit_store/test_store.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-124654 | 20261208-124654 | Targeted integration run and check_conftest_integrity pass; gates clean (ruff format/check, mypy CI invocation, bandit, check_docstrings, check_mock_patch_targets, check_workitem_structure, check_evidence_freshness, lint-imports, run_validation_gates fast). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261208-124654 | 20261208-124654 | docs/41_db/db_10_audit_store.md: maintenance socket states the configured limit in both directions, append section states the stored pointer, verification reference names the roundtrip cases. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The maintenance reply send side encoded with `max_frame_bytes`, so a full-cap reply inside the configured maintenance limit could not be delivered: the handler raised on the send side and the connection closed inside the frame. Owner decision of 2026-12-08: `_send()` encodes with the limit of the socket it is written to, and only the maintenance handler passes `maintenance_frame_bytes`; the runtime socket keeps `max_frame_bytes` (AC-3). Pinned by `tests/audit_store/test_writer_server.py::TestMaintenanceSocket::test_a_reply_above_the_runtime_limit_is_sent_on_the_maintenance_socket`. | Yes (owner decision of 2026-12-08) | 2026-12-08 |
| 1 | `append()` computed `record_hash` from the head pointer but stored the event's carried `previous_hash`, so a maintenance record that carries no pointer is not verifiable from the chain and a backup refused its own copy (`/2/hash_mismatch`). Owner decision of 2026-12-08: `append()` stores the pointer it resolves from the head, so the stored row and the hash input agree. Pinned by `tests/audit_store/test_store.py::TestAppend::test_previous_hash_is_the_resolved_pointer`; `tests/audit_store/test_writer_server.py::TestStartupVerification::test_startup_checks_only_the_configured_window` now expects the tampered row and the row whose pointer no longer matches it. `scripts/audit_store/store.py` is not a row of the frozen Implementation Target Files table, so this is recorded as a divergence from that table. | Yes (owner decision of 2026-12-08) | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the query run), `REQ-004` (the export writer), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `tests/integration/test_audit_maintenance_roundtrip.py`
