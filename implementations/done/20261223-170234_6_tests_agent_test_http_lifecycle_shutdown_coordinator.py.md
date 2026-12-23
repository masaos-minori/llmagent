## Goal
A record without a pgid is reported with the pid command (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tests/agent/test_http_lifecycle_shutdown_coordinator.py`.
- Out of scope: Existing coordinator tests.

## Assumptions
- `os.getpgid()` failing for an unreaped child is very rare on Linux; the change does not depend on how often it occurs (UNK-01, non-blocking).
- A confirmed exit on the `getpgid()` failure path removes the record, so setting `failed_start` at creation has no effect there (AC-4).
- `ensure_ready()` does not consult `failed_start` for a live process; that applies to every failed start and is out of scope.

## Design decisions
- Set `failed_start` once, when the record is created, and put the manual-command text in one method on the record used by both log sites.

## Alternatives considered
Rejected: setting `failed_start` in each failure branch, because a branch is easy to miss (Plan Design).

## Implementation
### Target file
`tests/agent/test_http_lifecycle_shutdown_coordinator.py`

### Procedure
Add a test that the unconfirmed-exit log of a record without `pgid` names `kill -TERM <pid>`.

### Method
Edit the file.

### Details
Next to `test_unconfirmed_exit_retains_record_and_keeps_other_tracking` add `test_unconfirmed_exit_without_pgid_logs_the_pid_command` (new): build the manager with `_records_manager`, set `manager.records[key].pgid = None`, run `shutdown_all` with an `EXIT_UNCONFIRMED` terminator, and assert `f"kill -TERM {pid}"` is in `caplog.text` and `kill -TERM -None` is not. The existing pgid assertion stays.

## Compatibility considerations
Test only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_http_lifecycle_shutdown_coordinator.py -q -p no:randomly`: pass; the new test fails on the unchanged source.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`.

## Out of Scope
- Existing coordinator tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-144714_startref015_getpgid-failure-process-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-150127_startref015_getpgid-failure-process-reuse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170234
- **Related target files**: `tests/agent/test_http_lifecycle_shutdown_coordinator.py`
