# Record a completed maintenance job for /session purge argument errors that did no work

## Priority
Medium

## Summary
`/session purge` with an invalid argument writes a usage error and still records a completed maintenance job: `DbSessionOps.purge` catches `CommandValidationError`, returns a zero-count `DbPurgeResult`, and the maintenance-job framework cannot distinguish that from a real run, so it finishes with `JobState.COMPLETED` and prints a `job <id> completed` line with result fields that were never measured.

## Background
Observed by running `uv run pytest tests/agent/commands/test_agent_cmd_session.py -k purge -s -q` (11 passed): every parametrized invalid form (`--max-sessions not-a-number`, a bare `--max-sessions`, a bare `--max-age-days`, negative values) prints `[usage] /session purge …`, then `job <id> completed`, then `sessions_removed : 0`, `kept_active_session : None`, `rows_before : 0`, `rows_after : 0`. In `scripts/agent/commands/db_session_ops.py`, `DbSessionOps.purge` catches `CommandValidationError`, calls `self._out.write_validation_error("/session purge …")`, and `return DbPurgeResult(sessions_removed=0)`. In `scripts/agent/commands/cmd_session.py`, `_SessionMixin._run_maintenance_job` derives the job state only from `interrupted` (`JobState.CANCELLED if getattr(outcome, "interrupted", False) else JobState.COMPLETED`) and `finish`es the registry entry with it; `_report_job` prints the completed line and result fields, deliberately excluding `verified` and `interrupted` from the printed pairs. `profile_for("purge")` in `scripts/agent/services/maintenance_jobs.py` declares `ApprovalLevel.CONFIRM` and `Cancelability.COOPERATIVE`, so the job is registered and confirmed before the invalid argument is ever seen. `CommandRegistry._emit_command_error` is the established `[usage]` boundary for rejections that precede a job.

## Problem
A usage error becomes a durable completed-job record that `/jobs status <id>` still reports, carrying row-count fields never measured, and takes the Session-store writer slot for a run that did no work. The operator sees both a usage error and a success line for one command.

## Reason for Change
A run that did not measure its postcondition must not read as a success; the repository already routes argument rejections through the command-error boundary (`_emit_command_error`), so the purge path is the outlier.

## Implementation Intent
Reject invalid `/session purge` arguments before the job exists: either validate in the `_cmd_session` dispatcher before `registry.register`, or let `DbSessionOps.purge` propagate `CommandValidationError` so the dispatcher rejects through `CommandRegistry._emit_command_error`, keeping the existing `[usage]` output shape.

## Target Files or Areas
- `scripts/agent/commands/cmd_session.py` (dispatcher and `_run_maintenance_job`)
- `scripts/agent/commands/db_session_ops.py` (`purge`)
- `tests/agent/commands/test_agent_cmd_session.py`

## Required Changes
- No completed `JobRecord` is created when the purge arguments are invalid.
- The `[usage]` line remains the user-visible rejection.
- A test asserts the job registry gains no completed entry for the invalid parametrized forms.

## Constraints
- The maintenance-job framework plan is closed; do not restructure it. Where the usage boundary sits (dispatcher vs propagation) is the owner's choice — see Unresolved Questions; both must satisfy "no job record on invalid args".
- Valid-path purge behavior and cancellation semantics unchanged.

## Acceptance Criteria
- Running the parametrized invalid-arg tests with `-s` shows `[usage]` and no `job <id> completed` line.
- `/jobs status` for such a command shows no entry (because none is created).

## Testing Expectations
Targeted pytest on `tests/agent/commands/test_agent_cmd_session.py`. No full-suite run.

## Documentation Impact
If session-command documentation describes purge usage errors, confirm one sentence reflects "rejected before a job is recorded". No new page.

## Out of Scope
The maintenance-job framework itself; `DbPurgeResult` shape changes beyond the chosen route; other maintenance commands' argument handling (verify they share the pattern only as a check, fix here only if the same dispatcher seam applies).

## Dependencies
- `plans/done/20261124-001800_cliplc003_maintenance-job-framework.md` (landed) — the closed maintenance-job framework this works within.

## Unresolved Questions
- Dispatcher-side validation vs letting `CommandValidationError` propagate: owner choice of where the command-layer usage boundary sits (`Needs confirmation`).
- Whether `DbPurgeResult` should carry an explicit "not run" marker if propagation is rejected (`Needs confirmation`).

## AI Implementation Instruction
Prefer dispatcher-side validation or propagation, whichever the current dispatcher shape supports without touching the registry internals. Update tests to assert no completed job record.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-031935
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py`
