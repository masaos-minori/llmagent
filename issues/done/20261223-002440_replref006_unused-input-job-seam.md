# Wire the job interrupt state so Ctrl-C cancels a maintenance job

## Priority
Medium

## Summary
The `JOB` interrupt state is never entered in production, although the Ctrl-C contract says that during a maintenance job Ctrl-C requests job cancellation. Wire `begin_job`/`end_job` around the maintenance job run.

## Background
`ReplInputController.begin_job` was added as a seam by plans/done/20261122-210208_cliplc001_repl-input-controller.md (REQ-008), to be wired by the maintenance-job work. plans/done/20261124-001800_cliplc003_maintenance-job-framework.md added the job registry but did not wire the seam. docs/23_agent/agent_07_05_cli-and-commands-repl-io.md describes the behavior as existing.

Verification (2026-12-23, adversarial re-check): Corrected. The missing callers are confirmed, but deleting the seam would reverse a documented requirement. The issue was rewritten from "remove or wire" to "wire".

## Problem
`Explicit in code`: only tests call `begin_job` and `end_job`. A maintenance job runs inside the turn state (`_dispatch_line` under `_guarded_turn`), so Ctrl-C cancels the dispatch task; `_run_job` in `cmd_session.py` then records `outcome_unknown` without setting `job.stop_event`, and the `asyncio.to_thread` worker keeps writing. `/jobs cancel` cannot be typed while the foreground command blocks the prompt. Not reproduced at runtime; derived from the code path. `set_state` is documented as used by the shutdown path but only tests call it.

## Reason for Change
The documented way to stop a maintenance job does not work, and the SQLite writer continues after the operator believes the command was interrupted.

## Implementation Intent
Around the job run, register a cancel callback that calls `MaintenanceJobRegistry.cancel(job_id)`, and always leave the job state in `finally`. The awaiting command must then receive the worker's `cancelled` result instead of being cancelled.

## Target Files or Areas
- scripts/agent/commands/cmd_session.py
- scripts/agent/repl_input_controller.py
- tests/agent/commands/test_agent_cmd_session.py
- tests/agent/test_repl_input_controller.py
- docs/23_agent/agent_07_05_cli-and-commands-repl-io.md

## Required Changes
- Call `begin_job` before the worker starts and `end_job` on every exit path.
- Decide and state what Ctrl-C does for a `not_cancelable` job.
- Fix the `set_state` docstring.

## Constraints
Turn cancellation and prompt discard behavior are unchanged. A cancelled job must not be reported as success.

## Acceptance Criteria
- Ctrl-C during a cancellable job sets its stop event and the job ends `cancelled`.
- After the job, the controller is back in its previous state.
- agent_07_05 matches the behavior, including `not_cancelable` jobs.

## Testing Expectations
A test that interrupts a running job through `handle_interrupt()` and checks the job state. `uv run pytest` on the affected test modules, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Required if behavior for `not_cancelable` jobs differs from the current text in agent_07_05.

## Out of Scope
The job registry state model and new job commands.

## Dependencies
cmdref004 (split of the session jobs mixin) touches the same code; order the two.

## Unresolved Questions
Ctrl-C behavior for `not_cancelable` jobs is `Needs confirmation`.

## AI Implementation Instruction
Do not delete the job seam. Write the failing interrupt test first.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-002440
- **Related target files**: scripts/agent/commands/cmd_session.py, scripts/agent/repl_input_controller.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/test_repl_input_controller.py, docs/23_agent/agent_07_05_cli-and-commands-repl-io.md
