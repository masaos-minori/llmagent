## Goal
- Create the audit store recovery drill as an integration test: append, back up, corrupt the live file, confirm the Writer refuses to start, restore, and verify the chain (REQ-011; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/integration/test_audit_recovery_drill.py` (new): the drill steps in one run under a temporary directory. No production path is touched.
- `scripts/audit_store/maintenance_cli.py` and `scripts/audit_store/maintenance_restore.py` (rows 20 and 16), with their companion tests: changed by this cycle for the two divergences the drill found, recorded in the Blocker Log.

## Assumptions
- The `integration` marker is applied with `pytestmark`, as in the other audit integration tests, so the drill stays out of the default suite (`rules/toolchain.md`).
- The Writer's refusal to start is observed as a process exit code, which is the pattern `tests/integration/test_audit_writer_roundtrip.py` already uses for the startup refusal.
- The drill does not call `scripts/db/recovery_drill.py`: that store map covers the eight production stores, and the audit drill is this test (row 14's compatibility note).
- Corruption is applied to a copy in the temporary directory, not to a fingerprint-protected path, so `tests/conftest.py`'s production isolation and the baseline check are not disturbed.
- Corrected (this cycle, owner decision of 2026-12-08): the corruption is a stored `record_hash` the startup window cannot reproduce, not the file bytes. `maintenance_cli.main()` catches only `mp.ProtocolError`, `WriterConfigError`, `RestoreError` and `MaintenanceUnreachableError`, so a byte-corrupted file raises `sqlite3.Error` inside `AuditStore()` before any documented step runs, and the drill's restore step could not complete. Reproduced by `/tmp/opencode/debug_drill_corrupt.py` (exit 1 with a traceback inside `run_offline()`). The CLI's offline path is not changed to catch it: the documented runbook path runs against a damaged hash value, which the offline restore can still read.
- The tampered row must be inside `startup_verify_events` and have a preceding row inside that window, because `integrity.verify_recent()` walks only the steps inside the window; the finding it reports is the tampered row itself. The refusal exit code is `writer_main.EXIT_INTEGRITY_FAILURE` (4).
- `AUDIT_WRITER_CONFIG_PATH` is the only route the CLI subprocess has to the test configuration: `maintenance_cli` has no `--config` option, so the harness sets it with `PYTHONPATH` and the socket path in the child environment.
- `backup_dir` must be named in the test configuration. `tests/conftest.py`'s production isolation rewrites only the paths it knows (`/opt/llm/(db|storage|offsets|deadletter|rag-src|logs|memory)`), which does not cover the run's backup root.
- A read connection to a WAL-mode store leaves a `-wal`/`-shm` sibling, so the drill cannot read the live store between the corruption and the restore: the restore refuses a sidecar that predates the run. The stream heads are captured before the Writer is stopped, and the damaged value is confirmed on the file the restore moved aside.
- The restore run appends its own completion record, so the activated store holds the generation's rows plus one; that record belongs to the maintenance stream, so it does not move the drill stream's head.

## Design decisions
- One test function for the drill with the steps in the runbook order, because the value is the sequence: a step-by-step set of functions would prove the modules, which rows 14 and 16 already do, not the documented runbook path.
- The chain is verified after restore through `scripts/audit_store/integrity.verify_all()`, the same authority row 14 uses, so the drill does not define its own verification rule.
- The completion record is appended through a connection opened when the record is written, which is after activation (owner decision of 2026-12-08). A connection opened before the swap keeps writing to the file that was moved aside, so the record landed on the store being replaced.
- The `-wal` rule stays on `maintenance_restore.refuse_open_wal()` as the authority, and the offline command applies it as its pre-open step (owner decision of 2026-12-08), which closes row 16's Needs-Confirmation marker.

## Alternatives considered
- A shell script runbook instead of a test: rejected by REQ-011, which names the drill as a test that doubles as the documented path.
- Corrupting the file bytes: rejected by this cycle's finding, because the offline restore opens the live store to compare its identity row before any filesystem change, so a file it cannot read stops the run before the documented refusal.

## Implementation
### Target file
`tests/integration/test_audit_recovery_drill.py` (new)

### Procedure
- Model the harness on `tests/integration/test_audit_maintenance_roundtrip.py`: the Writer runs as a subprocess against a temporary store with the runtime and maintenance sockets in the same run directory.
- Steps in order: append events, run `backup`, corrupt a stored `record_hash`, confirm the Writer refuses to start, run `restore`, then verify the chain and compare the stream heads with the values captured before corruption.
- Assert the manifest written before corruption names the generation that is restored.

### Method
- Use the CLI entry point as a subprocess for `backup` and `restore`, so the drill exercises the operator surface the runbook describes rather than the module functions.
- The refusal is asserted as the process exit code plus the error text naming the stream, the sequence and `hash_mismatch`; the store is compared by inode, so a refused run is shown not to recreate or repair it.

### Details
- The Writer is stopped after the heads are captured, because the offline restore refuses while the maintenance socket answers.
- No read touches the live store between the corruption and the restore, so the run does not create the sidecar the restore rule refuses.
- Each file's completion record is asserted by its `op`: the activated store carries `restore`, the moved-aside file carries `backup`, which is the pin for the record landing on the right store.

### Companion test files
- `tests/audit_store/test_maintenance_cli.py`
  - Validation: the pre-open `-wal` refusal, and the append order `activate` → `open` → `appended`.
- `tests/audit_store/test_maintenance_restore.py`
  - Validation: the `-wal` rule applied through `refuse_open_wal()` as the caller's pre-open step, and a sidecar the caller created not being this run's refusal.

## Compatibility considerations
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (row 28) records this drill in the drill inventory, so the test name and the steps must match the document; the steps row 28 writes are the ones above, including that the corruption is a stored hash.
- `docs/41_db/db_10_audit_store.md` (row 26) states the restore policy; the two statements this cycle changes are the sidecar refusal as a pre-open step and the completion record appended through the connection opened after activation.
- `tools/check_conftest_integrity.py` reads the test-path constants; this test resolves everything through a temporary directory.

## Security considerations
- N/A: test file only; the drill writes only inside its temporary directory.

## Rollback considerations
- N/A: revert the commit; the file is additive.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/integration/test_audit_recovery_drill.py` | Integration | `uv run pytest tests/integration/test_audit_recovery_drill.py -q -m integration` | The drill passes, including the refusal and the post-restore verification |
| `tests/audit_store/test_maintenance_cli.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_cli.py -q` | The pre-open refusal and the append order pass |
| `tests/audit_store/test_maintenance_restore.py` | Unit | `uv run pytest tests/audit_store/test_maintenance_restore.py -q` | The `-wal` rule as the caller's pre-open step passes |
| Conftest integrity | Static | `uv run python tools/check_conftest_integrity.py` | Pass |

## Completion criteria
- A corrupted live store is refused at Writer startup, the validated generation restores, the chain and stream heads match the values recorded before corruption, each file carries its own completion record, and the run leaves no file outside its temporary directory.

## Out of Scope
- The backup module (row 14), the runbook text (rows 28, 29), the `scripts/db/recovery_drill.py` store map, catching `sqlite3.Error` in the CLI's offline path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-044800 | 20261208-045416 | tests/integration/test_audit_recovery_drill.py (new); the drill's two source divergences recorded in the Blocker Log: maintenance_cli.py (pre-open -wal step, append connection opened after activation) and maintenance_restore.py (refuse_open_wal as the rule authority, no longer applied by run_restore). |
| 2 | Add or update tests per Validation plan | Completed | 20261208-044800 | 20261208-045416 | drill 1 case passes; new pins: test_maintenance_cli.py TestOfflineRestore append order activate->open->appended and the pre-open -wal refusal; test_maintenance_restore.py sidecar via refuse_open_wal() and that run_restore does not apply the refusal itself. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-044800 | 20261208-045416 | targeted run 50 passed (drill + 36 CLI + 13 restore). Gates clean: ruff format/check, mypy CI invocation, bandit on the two changed modules, check_docstrings, check_mock_patch_targets, check_conftest_integrity. Full suite deferred to the end of the batch per the batch rule. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | documentation out of scope for this procedure; rows 26 and 28 carry the two statements this cycle changes. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Byte corruption cannot be used by the drill: the offline restore opens the live store to read its identity row before any filesystem change, and `main()` does not catch `sqlite3.Error`, so a file it cannot read stops the run before the documented refusal. | Confirmed by the owner: the drill corrupts a stored `record_hash`, not the file bytes. The CLI's offline path is not changed to catch `sqlite3.Error`; this is the reason the documented restore path can run. | 2026-12-08 |
| 1 | `run_restore()` appended the completion record through the connection the CLI opened before the swap, so the record was written to the file that had been moved aside; the drill's post-activation check could not see it. The unit tests could not show this because `append` was a recorder stand-in. | Confirmed by the owner: the CLI passes an append callable that opens the store at append time, after activation. Pins: `test_maintenance_cli.py` asserts the order `activate` → `open` → `appended`; the drill asserts each file carries its own record's `op`. | 2026-12-08 |
| 1 | A read connection to the live store leaves a `-wal`/`-shm` sibling, so a read between the corruption and the restore made the restore refuse its own caller's sidecar. | Resolved in the drill's step order: no read of the live store between the corruption and the restore; the damaged value is confirmed on the moved-aside file after activation. Row 16's Needs-Confirmation marker for this rule is closed by the same decision, which places the rule as the offline command's pre-open step. | 2026-12-08 |
| 1 | `detect_stale_references.py` reports `new_target_exists` for the target file. | Not a defect: the file was declared new by this procedure and now exists, which is the state a completed procedure is in. Recorded here rather than rewritten. | 2026-12-08 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-011` (the recovery drill as the documented runbook path)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `tests/integration/test_audit_recovery_drill.py`
