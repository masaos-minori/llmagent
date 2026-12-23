# A process left unconfirmed after a getpgid() failure must not be reused as running

## Priority
High

## Summary
When `os.getpgid()` fails right after an HTTP MCP subprocess is spawned and the process's exit cannot be confirmed, the retained record is not marked as a failed start. The next `start()` treats the process as already running and reports success. Mark the record so that the next `start()` re-terminates it before launching a new process, and stop printing an unusable manual stop command for a record without a pgid.

## Background
An unconfirmed startup failure is handled by retaining the process record with `failed_start` set, so `start()` re-terminates the process first (`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, lifecycle paragraph). The `getpgid()` failure path was listed as out of scope by `plans/done/` startref004 and left to a separate issue.

## Problem
All items are `Explicit in code`; the behavior was not reproduced.

- `SubprocessLauncher.handle_getpgid_failure()` retains an unconfirmed record (`pgid=None`) without setting `failed_start`, both when the outcome is unconfirmed and when the terminator raises.
- `HttpServerLifecycleManager.start()` reuses a live record whose `failed_start` is false, without launching or polling `/health`.
- `McpServerStarter` catches the `OSError` and retries once. The retry calls `start()`, which reuses the retained process, so the attempt is counted as a success. The later health verification step rejects the process only if it does not answer `/health`.
- `ShutdownCoordinator` and `_raise_startup_failure_unconfirmed()` build the manual command as `kill -TERM -<pgid>`, which reads `kill -TERM -None` for such a record.

## Reason for Change
A process that agent code tried to terminate can be treated as a healthy start, and the documented rule for unconfirmed startup failures does not hold on this path. No known production occurrence.

## Implementation Intent
Keep the existing ownership rules: the record is released only on a confirmed exit, and stderr resources are released on this path as they are today. Make this path follow the same failed-start contract as the other startup failures. When no pgid is known, the manual instruction must name the pid and must not suggest a process-group kill.

## Target Files or Areas
- `scripts/agent/http_lifecycle_subprocess_launcher.py`
- `scripts/agent/http_lifecycle.py`
- `scripts/agent/http_lifecycle_shutdown_coordinator.py`
- `tests/agent/test_lifecycle.py`

## Required Changes
- Set `failed_start` on the record retained by `handle_getpgid_failure()`, including the path where the terminator raises.
- Print a pid-based manual stop command when the record has no pgid.
- Add tests for both changes.

## Constraints
- The original `OSError` must still propagate from the failing start.
- Re-termination on the next `start()` must launch a new process only after a confirmed exit.

## Acceptance Criteria
- After an unconfirmed `getpgid()` failure, the retained record has `failed_start` set.
- A following `start()` does not return success by reusing that process: it launches a new process after a confirmed exit, or raises `HttpStartupError`.
- No log message contains `kill -TERM -None`.
- After a confirmed exit on this path, the record is released as before.

## Testing Expectations
Unit tests for the retained record, the following `start()` in both outcomes, and the manual command text. Existing `getpgid` failure tests keep passing. Run type check, lint and the agent test suite.

## Documentation Impact
None expected: the lifecycle paragraph in `mcp_03_04` already states the intended behavior. Update it only if the manual-command wording there no longer matches.

## Out of Scope
- Release of the stderr handle and log tracking on this path.
- Poll timings, readiness rules and termination semantics.
- Startup retry policy.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: how often `os.getpgid()` can fail for a child that has not been reaped. On Linux this is expected to be very rare, so the practical likelihood of this defect is low.

## AI Implementation Instruction
Change only the failed-start marking and the manual-command text. Do not alter the outcome classification or add a new termination path; reuse the existing re-termination in `start()`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-144714
- **Related target files**: `scripts/agent/http_lifecycle_subprocess_launcher.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_lifecycle.py`
