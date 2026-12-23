## Goal
- Ctrl-C during a maintenance job requests cancellation of that job through the controller job state instead of cancelling the awaiting command (REQ-001 enter and leave the job state around the worker; REQ-002 a cooperative job stops and records cancelled; REQ-003 a not_cancelable job prints the refusal and keeps running).

## Scope
**Release unit**: job interrupt wiring
- In-Scope: wire `begin_job`/`end_job` around the `asyncio.to_thread` worker run in `_run_maintenance_job` with a cancel callback, and correct the docstring sentence about the /jobs cancel command.
- Out-of-Scope: the controller docstrings (document `20261223-093838_02_scripts_agent_repl_input_controller.py.md`), the REPL I/O document (`20261223-093838_04_docs_23_agent_agent_07_05_cli-and-commands-repl-io.md.md`), the job registry state model, and the SIGTERM shutdown path.

## Assumptions
- `MaintenanceJobRegistry.cancel` is synchronous and safe to call from the loop-thread signal handler (Plan Assumptions).
- The later cmdref003 and cmdref004 Plans are compatible: cmdref004 moves the wired method as it is; this document runs before them.

## Design decisions
- Owner decision Option B adopted under the standing owner instruction: enter the job state for every job, cooperative or `not_cancelable`; the callback prints the refusal reason for `not_cancelable` jobs and the command keeps awaiting (matches the /jobs cancel command, never reports an interrupted run that did not stop).
- The `except asyncio.CancelledError` branch is unchanged: it still covers shutdown.
- The approval prompt stays in the turn state; `begin_job` follows `registry.start(job)`.

## Alternatives considered
- Recorded in the Plan's Design section: not entering the job state (rejected, keeps the defect) and cancelling the awaiter on a second Ctrl-C (rejected, adds state and abandons the writer).

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`

### Procedure
1. Write the failing interrupt tests in the companion first (Plan Phase 1) and confirm they fail.
2. In `_run_maintenance_job`, after the job starts, call `begin_job` with a callback that calls `MaintenanceJobRegistry.cancel(job.job_id)` and, on a refusal, writes `job {job_id} {reason}` through the command's output port in the /jobs cancel command wording.
3. Run the worker with `asyncio.to_thread` unchanged; in `finally`, call `end_job`.
4. Keep the existing `except asyncio.CancelledError` branch for the shutdown path.
5. Correct the docstring sentence whose text quotes "/jobs cancel <id> is the only way the job stops": Ctrl-C now requests the job's cancellation.

### Method
- The callback reaches the registry by job id; the controller routes a job-state Ctrl-C to it. The awaiting command is not cancelled, so it receives the worker's own `cancelled` or completed result.

### Details
- A cooperative worker observes `job.stop_event` and its result carries `interrupted`, so the record reads `cancelled` and not verified (`scripts/agent/services/db_maintenance_service.py`).
- For `not_cancelable` jobs the registry refuses with `operation cannot be interrupted` (`scripts/agent/services/maintenance_jobs.py`); print the job id with that reason and let the job run to its real result.
- `end_job` in `finally` prevents a leaked job state from routing later Ctrl-C to a finished job (Plan Risks).
- Module size after the change stays under the 32768 B gate (Plan Design).

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: add cases that interrupt a running cooperative job and a blocked `not_cancelable` stub (`vacuum` or `checkpoint`) through `get_input_controller().handle_interrupt()`, assert the controller returns the job-cancel action, the job record reads `cancelled` and not verified for the cooperative case, the refusal line is printed for the `not_cancelable` case, and the controller state is restored after completion and after a raising operation; reset the shared controller with `reset_input_controller()` around each case.
  - Validation: `uv run pytest tests/agent/commands tests/agent/test_repl_input_controller.py`; the cases must fail before step 2 lands and pass after it.

## Compatibility considerations
- `begin_job` and `end_job` have no other production caller and their signatures do not change (Plan consumer scan).
- The /jobs cancel command behavior is unchanged.

## Security considerations
- N/A: no new input surface; the callback only calls an existing registry method.

## Rollback considerations
- Revert the commit; the interrupt tests revert with it (release unit: tests fail without the wiring, so land tests and wiring in one unit).

## Validation plan
- `uv run pytest tests/agent/commands tests/agent/test_repl_input_controller.py`
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`

## Completion criteria
- Ctrl-C during a cooperative job sets `job.stop_event`, the command returns normally, and the record reads cancelled (Plan AC-1); the controller state is restored on every exit path (AC-2); a `not_cancelable` interrupt prints the job id with `operation cannot be interrupted` and the job ends with its own result (AC-3).

## Out of Scope
- The job registry state model, new job commands, the SIGTERM shutdown path, and deleting the job seam.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing interrupt cases (companion) | Completed | 20261223-114739 | 20261223-114739 | Release unit: tests and wiring land together 4 interrupt cases added; all 4 failed before the wiring (DISCARD_INPUT, state stayed PROMPT); all 4 pass after it |
| 2 | Wire begin_job/end_job with the cancel callback and fix the docstring sentence | Completed | 20261223-114739 | 20261223-114739 | begin_job follows registry.start with a closure calling registry.cancel(job_id); a refusal prints job <id>: <reason> through write_error in the /jobs cancel wording; a cooperative request prints nothing, so _reported_job still parses one job line; end_job runs in finally on completion, failure, and cancellation |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-120505 | 20261223-120646 | fast gates pass; ruff and mypy clean; targeted run tests/agent/commands plus tests/agent/test_repl_input_controller.py = 504 passed; full suite and diff-cover run once at the end of the plan batch end-of-batch full run for the plan batch: pytest Pass (uv run pytest tests/ -n logical --cov=scripts --cov-report= -m not integration and not production_paths_allowed and not repo_scan, then tests/mcp_servers/mdq/test_mdq_rag_boundary.py) and diff-cover Pass (100 percent of the 7 measured added lines in scripts/agent/commands/cmd_session.py); Files: scripts/agent/commands/cmd_session.py, tests/agent/commands/test_agent_cmd_session.py |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-002440_replref006_unused-input-job-seam.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014351_replref006_unused-input-job-seam.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093838
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`
