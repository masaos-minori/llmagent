## Goal
- Create the audit store recovery drill as an integration test: append, back up, corrupt the live file, confirm the Writer refuses to start, restore, and verify the chain (REQ-011; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/integration/test_audit_recovery_drill.py` (new): the drill steps in one run under a temporary directory. No production path is touched.

## Assumptions
- The `integration` marker is applied with `pytestmark`, as in the other audit integration tests, so the drill stays out of the default suite (`rules/toolchain.md`).
- The Writer's refusal to start is observed as a process exit code, which is the pattern `tests/integration/test_audit_writer_roundtrip.py` already uses for the startup refusal.
- The drill does not call `scripts/db/recovery_drill.py`: that store map covers the eight production stores, and the audit drill is this test (row 14's compatibility note).
- Corruption is applied to a copy in the temporary directory, not to a fingerprint-protected path, so `tests/conftest.py`'s production isolation and the baseline check are not disturbed.

## Design decisions
- One test function for the drill with the steps in the runbook order, because the value is the sequence: a step-by-step set of functions would prove the modules, which rows 14 and 16 already do, not the documented runbook path.
- The chain is verified after restore through `scripts/audit_store/integrity.verify_all()`, the same authority row 14 uses, so the drill does not define its own verification rule.

## Alternatives considered
- A shell script runbook instead of a test: rejected by REQ-011, which names the drill as a test that doubles as the documented path.

## Implementation
### Target file
`tests/integration/test_audit_recovery_drill.py` (new)

### Procedure
- Model the harness on `tests/integration/test_audit_writer_roundtrip.py`: the Writer runs as a subprocess against a temporary store with the runtime and maintenance sockets in the same run directory.
- Steps in order: append events, run `backup`, corrupt the live store file, confirm the Writer refuses to start, run `restore`, then verify the chain and compare the stream heads with the values captured before corruption.
- Assert the manifest written before corruption names the generation that is restored.

### Method
- Use the CLI entry point as a subprocess for `backup` and `restore`, so the drill exercises the operator surface the runbook describes rather than the module functions.

### Details
- The refusal assertion is the process exit code and its error text, not a Python exception, because the runbook path is the operator's path.

## Compatibility considerations
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (row 28) records this drill in the drill inventory, so the test name and the steps must match the document.
- `tools/check_conftest_integrity.py` reads the test-path constants; this test resolves everything through a temporary directory.

## Security considerations
- N/A: test file only; the drill writes only inside its temporary directory.

## Rollback considerations
- N/A: revert the commit; the file is additive.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `tests/integration/test_audit_recovery_drill.py` | Integration | `uv run pytest tests/integration/test_audit_recovery_drill.py -q -m integration` | The drill passes, including the refusal and the post-restore verification |
| Conftest integrity | Static | `uv run python tools/check_conftest_integrity.py` | Pass |

## Completion criteria
- A corrupted live store is refused at Writer startup, the validated generation restores, and the chain and stream heads match the values recorded before corruption; the run leaves no file outside its temporary directory.

## Out of Scope
- The backup and restore modules (rows 14, 16), the runbook text (rows 28, 29), the `scripts/db/recovery_drill.py` store map.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 14, 16, 20 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This document is the test change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Docs row 28 records the drill; not this document's target |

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
- **Requirement ID**: `REQ-011` (the recovery drill as the documented runbook path)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `tests/integration/test_audit_recovery_drill.py`
