## Goal
A record retained by the `getpgid()` failure path is re-terminated by the next `start()` (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/http_lifecycle_subprocess_launcher.py`.
- Out of scope: Stderr release, log tracking, poll timings and outcome classification.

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
`scripts/agent/http_lifecycle_subprocess_launcher.py`

### Procedure
Set `failed_start=True` on the record `handle_getpgid_failure()` creates, before the termination attempt.

### Method
Edit the file.

### Details
- In the `ManagedProcessRecord(...)` call of `handle_getpgid_failure` add `failed_start=True`.
- Extend the docstring: the record is flagged a failed start so a later `start()` re-terminates it instead of reusing it; a confirmed exit still removes the record.
- Termination, stderr release and `raise error` are unchanged.

## Compatibility considerations
A confirmed exit removes the record, so the flag has no effect there.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_shutdown_coordinator.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_integration.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/http_lifecycle_subprocess_launcher.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-4`: every retaining path is flagged; the original `OSError` still propagates.

## Out of Scope
- Stderr release, log tracking, poll timings and outcome classification.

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-144714_startref015_getpgid-failure-process-reuse.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-150127_startref015_getpgid-failure-process-reuse.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170234
- **Related target files**: `scripts/agent/http_lifecycle_subprocess_launcher.py`
