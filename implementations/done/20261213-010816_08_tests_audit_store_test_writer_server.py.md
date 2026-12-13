## Goal
- Prove the Writer answers `resolve` with its own branch: one record appended, the `resolved` field returned, and no
  backup run (REQ-004; AC-5, AC-6).

## Scope
**Release unit**: kind-dispatch

- In scope: one new test in the maintenance dispatch class of `tests/audit_store/test_writer_server.py`.
- Out of scope: the `store_refused` pins at lines 366, 583, 1042 (owned by the audit append uncertainty Plan), the
  reply-row projection assertion at line 807.

## Assumptions
- Follow the existing dispatch pattern at lines 851-883 (`test_backup_answers_its_manifest_through_the_maintenance_socket`):
  start the server, append one event through the runtime socket, then call the maintenance socket.
- The absence of a backup is asserted through the backup root staying empty, which is the observable form of "the
  default branch did not run"; a spy on the backup module would pass even if the default ran.

## Design decisions
- Assert the reply's `resolved` count and the appended record's `op` value in the same test, since the branch is the
  thing under test and the append is its effect.

## Alternatives considered
- N/A: this row only adds one test for row 7.

## Implementation
### Target file
`tests/audit_store/test_writer_server.py`

### Procedure
- Add `test_resolve_appends_one_record_and_never_runs_a_backup` (new) in the maintenance dispatch class, after the
  backup test at lines 851-883:
  - build the instance with `backup_dir=str(workdir / "backups")` so a backup would leave a file;
  - append one event through the runtime socket with an `operation_id`;
  - call the maintenance socket with `{"kind": mp.KIND_RESOLVE, "arguments": {"operation_id": <the seeded id>}}`;
  - assert `reply["ok"] is True`, `reply["kind"] == "resolve"`, `reply["resolved"] == 1`;
  - assert the rows through `_rows(workdir)` are `["turn_start", "maintenance_op"]`, i.e. exactly one appended
    record, and that the record's `details_json` carries `op` `resolve` and the link key;
  - assert the backup root holds no file.
- Add `test_resolve_for_an_unknown_operation_is_refused_and_writes_nothing` (new): the same setup with an
  `operation_id` that was never recorded, assert `reply["ok"] is False` with the `bad_request` code and that no row
  was appended.

### Method
- Reuse the module's `_config`, `_socket`, `_maintenance_socket`, `_call`, `_append_payload`, `_event`, and `_rows`
  helpers; no new fixture.

### Details
- Import `scripts/audit_store/maintenance_resolve.py` as `mr` only if the test needs its constants; the assertions
  read the reply and the rows, so the import is not required.

## Compatibility considerations
- Row 5 (the kind) must be in place for the request to parse at all.
- The other test module that touches this file adds append and timeout cases; run the whole module to confirm no
  interaction.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -v`
- `uv run ruff format --check tests/audit_store/test_writer_server.py`, `uv run ruff check tests/audit_store/test_writer_server.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- Both new tests pass: the resolve reply carries `resolved`, one record is appended, no backup file exists, and an
  unknown operation is refused with no append.

## Out of Scope
- The append implementation tests (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the dispatch test and the refusal test | Completed | — | 20261213-110440 | Files: tests/audit_store/test_writer_server.py; stale check clean; two tests added in TestMaintenanceSocket after the backup test |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-110440 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Procedure 07 Assumption 3 says the unknown-operation refusal answers `bad_request`; the maintenance dispatch classifies an execution-time `ProtocolError` as `store_refused` (socket probe). The audack001 Plan owns that classification and the procedure forbids writing it, so the test pins the actual code. Needs owner confirmation; recommendation: keep `store_refused` until the audack001 classification lands, then revisit | Yes | 20261213-110440 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the Writer's dispatch branch, no backup for `resolve`)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `tests/audit_store/test_writer_server.py`
