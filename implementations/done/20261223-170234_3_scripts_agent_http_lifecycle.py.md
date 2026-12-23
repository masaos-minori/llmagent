## Goal
The startup-failure log names a command that works without a pgid (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/http_lifecycle.py`.
- Out of scope: Re-termination in `start()` and `teardown_failed_start`.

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
`scripts/agent/http_lifecycle.py`

### Procedure
Make `_raise_startup_failure_unconfirmed()` log the command from `manual_stop_command()`.

### Method
Edit the file.

### Details
- Replace `kill -TERM -%s` and the trailing `pgid` argument: the message ends `stop it manually with: %s`; the argument is `record.manual_stop_command()` when `record` is not None and `"no process record is available"` otherwise.
- The `pid` and `pgid` fields of the same message keep their values.

## Compatibility considerations
With a pgid the text stays `kill -TERM -<pgid>`.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_shutdown_coordinator.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/http_lifecycle.py`: no issue.
- `uv run python tools/check_module_size.py`: ok.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: no log reads `kill -TERM -None`.

## Out of Scope
- Re-termination in `start()` and `teardown_failed_start`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171139 | 20261223-171139 | Implemented; verified |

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
- **Related target files**: `scripts/agent/http_lifecycle.py`
