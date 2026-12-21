## Goal
- Reject an invalid `/session purge` argument before any maintenance job is registered, so a usage error never produces a completed job record, a confirmation prompt, or a result line that was never measured.

## Priority
Medium

## Scope
- **In-Scope**: Parse and validate the purge arguments in the `/session` dispatcher before `_run_maintenance_job`; split the argument parsing out of `DbSessionOps.purge`; keep the `[usage] /session purge …` output; tests that assert no job is registered for the invalid forms; the one docs sentence for the purge usage rule.
- **Out-of-Scope**: The maintenance-job framework and registry internals; `DbPurgeResult` shape; other maintenance commands' argument handling; valid-path purge behavior and cancellation.
- **Dependencies**: Works inside the landed maintenance-job framework Plan (`cliplc003`); nothing open blocks this Plan.

## Background
`DbSessionOps.purge` in `scripts/agent/commands/db_session_ops.py` parses `--max-sessions` and `--max-age-days`; on `CommandValidationError` it writes `[usage] /session purge …` and returns `DbPurgeResult(sessions_removed=0)`. It runs inside `_SessionMixin._run_maintenance_job` in `scripts/agent/commands/cmd_session.py`, which first registers the job, asks for the `CONFIRM` approval, and starts it; the zero result then ends as `JobState.COMPLETED`, and `_report_job` prints `job <id> completed` and the unmeasured fields.

## Problem
- A rejected command is recorded as a completed job (visible to `/jobs status <id>`), takes the Session-store writer slot while it runs, and shows the operator both a usage error and a success line.
- The operator is asked to confirm a job whose arguments are invalid.

## Reason for Change
A run that did not measure its postcondition must not read as success; argument rejections already surface through the usage boundary before any work, and `/session list` validates in the dispatcher the same way.

## Implementation Intent
Validate in the dispatcher, before registration. The Issue left the boundary open between dispatcher validation and letting `CommandValidationError` propagate from `purge`; the code decides it: an exception raised inside `run` passes through `_run_maintenance_job`'s `except Exception`, which finishes the registered job as `JobState.FAILED` and re-raises, so propagation would still create a job record and the confirmation prompt. Only validation before `registry.register` satisfies the acceptance criterion, so the zero-result `DbPurgeResult` return path is removed and no "not run" marker is needed.

## Requirements
- `REQ-001`: `/session purge` validates `--max-sessions` and `--max-age-days` before `registry.register` is called; an invalid form registers no job and shows no approval prompt.
- `REQ-002`: The user-visible rejection stays `[usage] /session purge …`.
- `REQ-003`: `DbSessionOps` exposes one parse step for the purge arguments and `purge` takes the parsed values; the swallowed-error branch returning a zero `DbPurgeResult` no longer exists.
- `REQ-004`: Valid purge behavior is unchanged: the same service call with the same `max_sessions`, `max_age_days`, `current_session_id`, and `stop`, the same job states, and the same cancellation.
- `REQ-005`: The session-command documentation says an invalid purge argument is rejected before a job is recorded.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/db_session_ops.py` | Modify `purge` into a parse method (raises `CommandValidationError`) and a `purge(max_sessions, max_age_days, *, stop)` that only calls the service. | `purge` catches the validation error and returns a zero result that the job framework records as completed. | REQ-003, REQ-004; AC-3, AC-4 | `scripts/agent/commands/db_session_ops.py` `purge` lines 61-83 (`except CommandValidationError` at line 75 returning `DbPurgeResult(sessions_removed=0)`) (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the `purge` entry of `db_dispatch` to validate through the new parse step before `_run_maintenance_job`, writing `[usage] /session purge …` and returning on error. | The `purge` entry calls `_run_maintenance_job` unconditionally, so registration and approval precede the argument check. | REQ-001, REQ-002, REQ-004; AC-1, AC-2, AC-4 | `scripts/agent/commands/cmd_session.py` `_run_maintenance_job` lines 279-340 (`registry.register`, `_confirm_for_job`, `except Exception` finishing `JobState.FAILED`), `db_dispatch["purge"]` line 410-414; `_session_list` lines 110-113 is the in-file precedent (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify the invalid-argument purge tests to assert `registry.register` is not called, no `job` line is printed, and `[usage]` is printed. | The tests assert only that the service is not called and that "usage" appears. | REQ-001, REQ-002; AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` lines 1041-1096 (the non-numeric and bare-flag and negative cases), `_reported_job` line 175 (checked in Step 2) | itself | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the `/session purge` table row to state that an invalid argument is rejected before a job is recorded. | The row says an invalid value "is an error" without the job consequence. | REQ-005; AC-5 | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` line 66 (checked in Step 2) | N/A: documentation row | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/maintenance_jobs.py` | `MaintenanceJobRegistry.register` and `profile_for("purge")` (`CONFIRM`, `COOPERATIVE`); unchanged. | REQ-001 |
| `scripts/agent/commands/registry.py` | `_emit_command_error` renders `CommandValidationError` as `[usage]`; the route is not used (see Design). | REQ-002 |
| `scripts/agent/commands/exceptions.py` | `CommandValidationError`. | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): For each invalid form (`--max-sessions not-a-number`, bare `--max-sessions`, bare `--max-age-days`, negative values), `registry.register` is not called and no approval prompt is requested.
- AC-2 (REQ-002): The output contains `[usage] /session purge …` and no `  job ` line.
- AC-3 (REQ-003): `DbSessionOps.purge` has no `except CommandValidationError` and no zero-result return.
- AC-4 (REQ-004): The existing valid-path purge tests (`test_purge_success`, `test_purge_with_max_sessions`, `test_purge_with_max_age_days`, the active-session case, and the service error case) pass unchanged.
- AC-5 (REQ-005): The purge table row states the rejection happens before a job is recorded.

## Tests
- `REQ-001`, `REQ-002`: extend the two invalid-argument tests in `tests/agent/commands/test_agent_cmd_session.py` with `patch.object(registry, "register")` (or a wrapper) asserting it is not called, and assert no `  job ` line in the captured output.
- `REQ-004`: the existing valid-path tests stay green; `tests/agent/commands/test_command_blocking_offload.py` (constructs `DbSessionOps`) is run as a regression check.
- Targeted pytest on `tests/agent/commands/test_agent_cmd_session.py`; no full-suite run.

## Documentation Impact
`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (line 66, the `/session purge` row; found with `rg "session purge" docs`) gets the sentence for REQ-005.

## Assumptions
- Dispatcher-side validation is chosen on repository evidence (the propagation route would create a `FAILED` job record), not as an owner preference.
- Moving the parsing out of `purge` changes `purge`'s parameters; its only production caller is the `purge` entry of `db_dispatch` and the tests call it through `_cmd_session`.
- The other `/session` maintenance subcommands that take an argument do not share the defect: `checkpoint` passes `rest.strip().upper() or None` to the service (`DbSessionOps.checkpoint`, line 49) and `recover` passes `rest.strip() or None`; neither swallows a validation error into a zero result, so a rejected value there ends through the framework's `FAILED` path, which is outside this Plan (checked in Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a `DbPurgeResult` "not run" marker is wanted. | The Issue asked it only for the propagation route. | Moot: the zero-result path is removed, so no marker is needed; revisit only if the owner overrules REQ-003. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/db_session_ops.py` | Modify | Low: one caller | 4 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Medium: dispatcher of /session | 13 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: test only | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low: documentation | 9 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 rows). `lint-imports` shows 10 contracts kept; `cmd_session.py` already imports `CommandValidationError` (line 25) and `DbSessionOps`, so no import is added.
- Consumer scan (`tools/scan_change_consumers.py --seed DbSessionOps`): production references are only `cmd_session.py` (import and construction); the generated reference lists the class, not `purge`'s parameters, so it is not affected; `tests/agent/commands/test_agent_cmd_session.py` and `tests/agent/commands/test_command_blocking_offload.py` construct `DbSessionOps` and reach `purge` through `_cmd_session` (`rg "\.purge\(" scripts` shows only the dispatcher call at `cmd_session.py` line 413 (checked in Step 3)).
- Shape: `DbSessionOps.parse_purge_args(rest) -> tuple[int | None, int | None]` (the existing two `parse_int_arg` calls, raising); `purge(max_sessions, max_age_days, *, stop)`; `cmd_session._session_purge(rest)` is a coroutine that calls the parse step, writes the usage error and returns on `CommandValidationError`, otherwise `await self._run_maintenance_job("purge", StoreTarget.SESSION, lambda stop: self._db_session_ops.purge(*opts, stop=stop))`. The `db_dispatch["purge"]` entry points at it.
- Alternative rejected: let the error propagate to `CommandRegistry._emit_command_error`; it fails the acceptance criterion because the job is already registered (it would end `FAILED`) and approval was already asked.
- Predictable fallout: `cmd_session.py` and `db_session_ops.py` are far below the 32768 B gate (`cmd_session.py` 21837 B, `db_session_ops.py` 4301 B; checked in Step 3); no covered instruction file, pinned count, tool inventory, or generated block changes.
- Historical churn (30 days): `test_agent_cmd_session.py` 14, `cmd_session.py` 13, `db_session_ops.py` 4.
- diff-cover baseline: not run; the tree is clean against `master`, so there are no changed lines; the 90% threshold of `rules/toolchain.md` section 7 applies at implementation.

## Implementation steps
1. **Phase 1: Core logic**
   - [ ] Split the argument parsing out of `purge` and remove the swallowed-error branch (`REQ-003`, `REQ-004`; `scripts/agent/commands/db_session_ops.py`).
   - [ ] Add the pre-registration validation and point the `purge` dispatch entry at it (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/commands/cmd_session.py`).
2. **Phase 2: Tests**
   - [ ] Assert no registration, no job line, and the usage line for the invalid forms (`REQ-001`, `REQ-002`; `tests/agent/commands/test_agent_cmd_session.py`).
3. **Phase 3: Documentation, deployment, and verification**
   - [ ] Add the rejection-before-job sentence to the purge row (`REQ-005`; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`).
   - [ ] Run the targeted pytest modules and `uv run python tools/run_validation_gates.py` (`REQ-004`; `scripts/agent/commands/cmd_session.py`).
   - [ ] Hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (`REQ-001`; `scripts/agent/commands/cmd_session.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` and `db_session_ops.py` | Unit | `uv run pytest tests/agent/commands/test_agent_cmd_session.py tests/agent/commands/test_command_blocking_offload.py` | Invalid forms register no job; valid-path tests pass. |
| The purge docs row | Documentation gates | `uv run python tools/run_validation_gates.py` | The selected docs checkers pass. |
| Changed `scripts/` lines | Coverage | `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` | diff-cover at or above 90% on changed lines. |

## Risks
- **Risk**: A caller of `DbSessionOps.purge(rest, ...)` other than the dispatcher breaks on the signature change. → **Mitigation**: Step 3's `rg` found none; the targeted pytest run covers the test modules that construct it.
- **Risk**: Validation moves ahead of the approval prompt, so the prompt order differs for valid input. → **Mitigation**: A valid input passes validation and then follows the unchanged register, approve, run order (REQ-004).
- **Risk**: The usage text diverges from the earlier output. → **Mitigation**: REQ-002 keeps the same `/session purge …` string and the tests assert it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Core logic: parse step and dispatcher validation | Completed | — | 20261221-183518 | Documents 01/02 executed as one change set; CommandValidationError import removed as ruff reported it unused. |
| 2 | Tests: no registration for invalid forms | Completed | — | 20261221-183518 | Document 03 executed; red-first verified against the pre-change dispatcher (6 failed), green after landing. |
| 3 | Documentation, deployment, and verification | Completed | — | 20261221-183518 | Document 04 executed; targeted 88 passed; batch-end full suite 20302 passed / 1 skipped, diff coverage 100%; gates Pass; no deploy.sh change. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-103043_01_scripts_agent_commands_db_session_ops.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-103043_02_scripts_agent_commands_cmd_session.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-103043_03_tests_agent_commands_test_agent_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-103043_04_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-031935_cmdrev001_purge-phantom-completion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-095139
- **Evidence revision**: 9f687a55ed489b2de5dddf1718ef1e8cead41e42
- **Related target files**: `scripts/agent/commands/db_session_ops.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Implementation Intent (route resolved from code); Unresolved Questions | `scripts/agent/commands/db_session_ops.py` | 1 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-004 | Constraints (valid-path behavior unchanged) | `scripts/agent/commands/db_session_ops.py` | 1 | AC-3, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-001 | Required Changes 1; Acceptance Criteria 1 | `scripts/agent/commands/cmd_session.py` | 1, 3 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 2 | `scripts/agent/commands/cmd_session.py` | 1, 3 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Constraints (valid-path behavior unchanged) | `scripts/agent/commands/cmd_session.py` | 1, 3 | AC-1, AC-2, AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-001 | Required Changes 1; Acceptance Criteria 1 | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes 2 | `tests/agent/commands/test_agent_cmd_session.py` | 2 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-103043 -->
