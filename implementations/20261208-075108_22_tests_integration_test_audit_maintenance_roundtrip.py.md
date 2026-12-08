## Goal
- Extend the maintenance roundtrip with query, export and backup run against a real Writer, so the reply shapes, the export file, and the audited records are proven end to end (REQ-002, REQ-004, REQ-008; AC-4, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/integration/test_audit_maintenance_roundtrip.py`: new cases for the three commands. The existing cases, the subprocess harness, and the `integration` marker are not changed.

## Assumptions
- The harness already starts the Writer as a subprocess on a temporary store with both sockets in the same run directory (`tests/integration/test_audit_maintenance_roundtrip.py:1-7`), and one operator command is one subprocess (`tests/integration/test_audit_maintenance_roundtrip.py:100-105`); the new cases use that harness, not an in-process client.
- The records are read back from the store through the test's existing read helper, so AC-6 is checked as stored data, not as the printed reply.
- The configured values come from a test configuration written into the temporary run directory; the shipped /opt/llm paths are not touched (the session isolation fixture in `tests/conftest.py`).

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on rows 10, 12, 14, 18 |
| 2 | Add or update tests per Validation plan | Pending | — | — | This document is the test change |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Not in scope |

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
- **Requirement ID**: `REQ-002` (the query run), `REQ-004` (the export writer), `REQ-008` (the audited run)
- **Source issue**: issues/20261207-100130_auditops003_audit-backup-restore-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-065410_auditops003_audit-backup-restore-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-075108
- **Related target files**: `tests/integration/test_audit_maintenance_roundtrip.py`
