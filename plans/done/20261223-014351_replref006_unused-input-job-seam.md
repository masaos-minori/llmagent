## Goal
- Ctrl-C during a maintenance job requests cancellation of that job, as the documented Ctrl-C contract states, instead of cancelling the command that awaits it.

## Priority
Medium

## Scope
- **In-Scope**: Wire `begin_job`/`end_job` around the worker run, define the `not_cancelable` behavior, correct the `set_state` and seam docstrings and the two sentences of the REPL I/O document, and add interrupt tests.
- **Out-of-Scope**: The job registry state model, new job commands, the shutdown (SIGTERM) path, and deleting the job seam.
- **Dependencies**: The session jobs mixin split (cmdref004) edits the same code and runs after this Plan; the usage-string change (cmdref003) edits other statements of the same file.

## Background
`ReplInputController.begin_job` was added as a seam for the maintenance-job framework, which added the job registry but never wired it. The REPL I/O document already describes job cancellation by Ctrl-C.

## Problem
Only tests call `begin_job` and `end_job`. A maintenance job runs in the turn state, so Ctrl-C cancels the dispatch task; `_run_maintenance_job` records `outcome_unknown` without setting `job.stop_event`, and the `asyncio.to_thread` worker keeps writing. `/jobs cancel` cannot be typed while the foreground command blocks the prompt.

## Reason for Change
The documented way to stop a maintenance job does not work, and the SQLite writer continues after the operator believes the command was interrupted.

## Implementation Intent
Around the worker run, enter the job state with a callback that calls `MaintenanceJobRegistry.cancel(job_id)` and states the result, and leave the job state in `finally`. The awaiting command is not cancelled, so it receives the worker's own `cancelled` or completed result.

## Requirements
- `REQ-001`: `_run_maintenance_job` calls `begin_job` before the worker starts and `end_job` on every exit path.
- `REQ-002`: Ctrl-C during a cooperative job sets the job's stop event, leaves the awaiting command running, and the job ends `cancelled`, never as success.
- `REQ-003`: Ctrl-C during a `not_cancelable` job prints the registry's refusal reason for the job id and leaves the job and the awaiting command running to their real result.
- `REQ-004`: The `set_state` and `begin_job` docstrings describe their actual callers.
- `REQ-005`: The REPL I/O document states that the job seam is wired and what Ctrl-C does for a `not_cancelable` job.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify `_run_maintenance_job` to enter the job state around the `asyncio.to_thread` call with a cancel callback, leave it in `finally`, and correct the docstring sentence about `/jobs cancel`. | Nothing wires the job seam. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `scripts/agent/commands/cmd_session.py` `outcome = await asyncio.to_thread(run, job.stop_event)`, `so `/jobs cancel <id>` is the only way it stops` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/repl_input_controller.py` | Modify the `set_state` and `begin_job` docstrings. | They name a shutdown-path caller that does not exist and call the wired method a seam. | `REQ-004` / `AC-4` | `scripts/agent/repl_input_controller.py` `Set the interrupt state directly (used by tests and the shutdown path).`, `request job cancellation (seam).` (checked in Step 2) | `tests/agent/test_repl_input_controller.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Add cases that interrupt a running cooperative job and a `not_cancelable` job through `handle_interrupt()` and check the job record and the controller state. | No test covers Ctrl-C during a job. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `tests/agent/commands/test_agent_cmd_session.py` `def _make_cmd(`, `def _reported_job(` (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify the Ctrl-C bullet to drop the sentence that the seam is wired by later work and to state the `not_cancelable` behavior. | The text describes the wiring as pending and is silent on `not_cancelable` jobs. | `REQ-005` / `AC-5` | `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` `the job seam is wired by the maintenance-job work` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/maintenance_jobs.py` | `cancel()` refuses terminal and `not_cancelable` jobs and `OPERATION_PROFILES` declares cancelability. | `REQ-002`, `REQ-003` |
| `scripts/agent/signal_handler.py` | `_sigint_handler` calls `handle_interrupt()` on the loop thread. | `REQ-002` |
| `scripts/agent/services/db_maintenance_service.py` | Each cooperative result carries `interrupted`, so a stopped run is reported `cancelled`. | `REQ-002` |
| `tests/agent/test_repl_input_controller.py` | Already pins the job-state interrupt and state restore. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-002`): Ctrl-C (`handle_interrupt()`) during a cooperative job returns `cancel_job`, sets `job.stop_event`, the command returns normally, and the job record reads `cancelled` and not verified.
- `AC-2` (`REQ-001`): After the job ends by completion, cancellation, or exception, the controller is in the state it had before the job.
- `AC-3` (`REQ-003`): Ctrl-C during a `not_cancelable` job prints the job id with `operation cannot be interrupted`, and the job ends with its own result.
- `AC-4` (`REQ-004`): Neither docstring names a caller that does not exist.
- `AC-5` (`REQ-005`): The document matches the behavior, including `not_cancelable` jobs, and the documentation gates pass.

## Tests
- `REQ-002`: Write the failing interrupt test first: a purge stub that waits for `stop`, interrupted through `get_input_controller().handle_interrupt()` (reset the shared controller around the case).
- `REQ-001`: State restored after completion and after a raising operation.
- `REQ-003`: Interrupt a blocked `vacuum` or `checkpoint` stub.
- `REQ-004`, `REQ-005`: Review and documentation gates.

## Documentation Impact
Update `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` (`REQ-005`), in English.

## Assumptions
- `registry.cancel()` is synchronous and safe to call from the loop-thread signal handler.
- The later Plans for cmdref003 and cmdref004 are compatible: cmdref004 moves the wired method as it is.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 15 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/repl_input_controller.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: four files, runtime-facing Ctrl-C behavior.

### Owner decision: Ctrl-C for a `not_cancelable` job (`stats`, `health`, `consistency`, `checkpoint`, `vacuum`)
- The Issue marks it `Needs confirmation`. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A: do not enter the job state, so Ctrl-C keeps cancelling the turn. Rejected: it keeps the reported defect for these operations (the writer continues while the prompt returns and the record reads `outcome_unknown`).
- Option B (chosen): enter the job state for every job; the callback prints the refusal reason from `registry.cancel()` and the command keeps awaiting. It matches `/jobs cancel`, never reports an interrupted run that did not stop, and needs no new state. Cost: the prompt returns only when the statement ends; SIGTERM still starts shutdown.
- Option C: cancel the awaiter only on a second Ctrl-C. Rejected: it adds state and still abandons the writer.

### Change
- The callback calls `registry.cancel(job.job_id)` and writes `job {id} {reason}` through the output port (the `/jobs cancel` wording).
- `begin_job` follows `registry.start(job)`; the approval prompt stays in the turn state.
- The `except asyncio.CancelledError` branch is unchanged: it still covers shutdown.
- Consumer scan: `begin_job`/`end_job` have no production caller and their signatures do not change.
- Predictable fallout check: `cmd_session.py` is 22236 B and stays under 32768 B; no public symbol changes.

## Implementation steps
1. **Phase 1: Tests first**
   - [ ] Add the cooperative, state-restore, and `not_cancelable` cases and confirm they fail (`REQ-001`, `REQ-002`, `REQ-003`; `tests/agent/commands/test_agent_cmd_session.py`).
2. **Phase 2: Wiring**
   - [ ] Implement `begin_job`/`end_job` with the cancel callback in `_run_maintenance_job` (`REQ-001`, `REQ-002`, `REQ-003`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Fix the two docstrings (`REQ-004`; `scripts/agent/repl_input_controller.py`).
3. **Phase 3: Documentation**
   - [ ] Update the Ctrl-C bullet (`REQ-005`; `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-002`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/cmd_session.py`).

### Release units
**Unit**: job interrupt wiring | **Phases**: 1, 2 | **Reason**: the added tests fail until the wiring lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Command and controller tests | Unit / Integration | `uv run pytest tests/agent/commands tests/agent/test_repl_input_controller.py` | All pass | Pass (all existing cases; included in a 1735-case batch run) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A SIGTERM during a job still abandons the worker after the graceful window. → **Mitigation**: Unchanged shutdown behavior, out of scope; the `outcome_unknown` record is kept.
- **Risk**: A leaked job state would route later Ctrl-C to a finished job. → **Mitigation**: `end_job` is in `finally`, and `cancel()` refuses a finished job.
- **Risk**: A test leaves the shared controller changed for later cases. → **Mitigation**: Reset it with `reset_input_controller()` around the new cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add failing interrupt cases | Completed | — | 20261223-120808 |  |
| 2 | Wire the job state and fix docstrings | Completed | — | 20261223-120808 |  |
| 3 | Update the REPL I/O document | Completed | — | 20261223-120808 |  |
| 4 | Validate and hand off | Completed | 20261223-122649 | 20261223-122649 | Validation plan commands ran in the end-of-batch full run: pytest Pass and diff-cover Pass (100 percent of the 7 measured added lines in scripts/agent/commands/cmd_session.py); deployment hand-off to skills/deploy/SKILL.md is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093838_01_scripts_agent_commands_cmd_session.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-093838_02_scripts_agent_repl_input_controller.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093838_04_docs_23_agent_agent_07_05_cli-and-commands-repl-io.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002440_replref006_unused-input-job-seam.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014351
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `scripts/agent/repl_input_controller.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 2, 4 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `scripts/agent/commands/cmd_session.py` | 2, 4 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Unresolved Questions | `scripts/agent/commands/cmd_session.py` | 2, 4 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes | `scripts/agent/repl_input_controller.py` | 2 | AC-4 | `tests/agent/test_repl_input_controller.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-003 | Unresolved Questions | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1, AC-2, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_05_cli-and-commands-repl-io.md` | 3 | AC-5 | Documentation gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093838 -->
