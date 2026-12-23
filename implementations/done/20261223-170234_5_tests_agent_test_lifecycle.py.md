## Goal
The retained flag, the following `start()` and the pid command are pinned (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tests/agent/test_lifecycle.py`.
- Out of scope: Existing tests of the module.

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
`tests/agent/test_lifecycle.py`

### Procedure
Add tests for the flag, both following-start outcomes, the pid-form log, and the confirmed-exit case.

### Method
Edit the file.

### Details
In the class that holds `test_getpgid_failure_undeliverable_signal_retains_record`, using its `_ServerLifecycleRouter`, `_make_mock_proc` and `patch("os.getpgid", side_effect=OSError(...))` pattern, add:
- `test_getpgid_failure_flags_the_retained_record` (new): the unconfirmed case, the undeliverable-signal case, and a case where `_process_terminator.terminate_with_timeout` is replaced by an `AsyncMock(side_effect=RuntimeError("boom"))` (expect that `RuntimeError`) each leave `failed_start is True`.
- `test_start_after_getpgid_failure_launches_only_after_a_confirmed_exit` (new): after a retained record, a second `start_http_subprocess` with a terminator returning `TerminationOutcome.EXITED` launches a second process (`Popen` called twice).
- `test_start_after_getpgid_failure_raises_when_exit_stays_unconfirmed` (new): the terminator returns `EXIT_UNCONFIRMED`; expect `HttpStartupError`, one `Popen` call, and `kill -TERM <pid>` (and no `kill -TERM -None`) in `caplog.text`.
- `test_getpgid_failure_with_confirmed_exit_leaves_no_record` (new): confirmed exit removes the record and the `OSError` propagates.
Name the new tests (new) in `rg` checks as they are added.

## Compatibility considerations
Test only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py -q -p no:randomly`: pass; the flag and following-start tests fail on the unchanged source.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-3`, `AC-4`.

## Out of Scope
- Existing tests of the module.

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-144714_startref015_getpgid-failure-process-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-150127_startref015_getpgid-failure-process-reuse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170234
- **Related target files**: `tests/agent/test_lifecycle.py`
