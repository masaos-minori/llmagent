## Goal
- The maintenance job register, approve, run, and report flow lives in a plain collaborator class instead of the session mixin.

## Priority
Low

## Scope
- **In-Scope**: Add `MaintenanceJobRunner`, move the runner methods into it, replace the per-call lambda dictionary with a table of (store, operation, callable), retarget the tests, and regenerate the reference.
- **Out-of-Scope**: Job semantics, a new mixin class, moving `/jobs` (`_cmd_jobs` stays in `_SessionMixin`, OD-02), and the `DbSessionOps` carrier.
- **Dependencies**: Runs after the usage-string Plan (cmdref003) and the Ctrl-C job wiring Plan (replref006), which edit the code that moves.
  - **Depends on**: plans/20261223-014423_cmdref003_usage-from-command-defs.md | phase all | the Issue names it as a dependency; it changes the dispatcher that this Plan restructures
  - **Depends on**: plans/20261223-014351_replref006_unused-input-job-seam.md | phase all | the Issue orders it first; it wires the job state inside the method that moves

## Background
The maintenance-job framework decided (OD-02, 2026-11-24) that `/jobs` is handled inside an existing mixin, and a test pins the mixin count. A composed class that is not a mixin, the shape `DbSessionOps` already has, does not touch that decision.

## Problem
`cmd_session.py` holds `_run_maintenance_job()`, `_confirm_for_job()`, `_free_space_guard()`, and `_report_job()` besides session handling, and `_cmd_session()` builds a dictionary of lambdas on every call to route maintenance subcommands.

## Reason for Change
The approval and job-record flow is a separate concern from session commands and is easier to review alone.

## Implementation Intent
Add a `MaintenanceJobRunner` with the context and output port injected, build it in `_SessionMixin.__init__`, and keep routing and `_cmd_jobs` in the mixin. Move code without behavior change.

## Requirements
- `REQ-001`: `MaintenanceJobRunner` in a new module owns registration, approval, guard, run, and report, including the job-state wiring added by the Ctrl-C Plan; `cmd_session.py` no longer defines the four runner methods.
- `REQ-002`: Registration, approval, cancellation, and reporting order and all messages are unchanged.
- `REQ-003`: The maintenance routes are a table of (store, operation, callable); `export` and `purge` keep their pre-job handling.
- `REQ-004`: `_SessionMixin` stays the owner of `_cmd_jobs`, no mixin class is added, and `DbSessionOps` still carries the maintenance service.
- `REQ-005`: Tests that replace `_confirm_for_job` and `_free_space_guard` replace them on the runner, and `object.__new__` fixtures that dispatch jobs build the runner.
- `REQ-006`: The generated reference and manifest list the new class; the module size and layer checks pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/maintenance_job_runner.py` | Create the module with `MaintenanceJobRunner`. | New file; the flow moves here. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `scripts/agent/commands/db_session_ops.py` `class DbSessionOps` is the injected-collaborator shape; the directory `scripts/agent/commands/` exists (checked in Step 3) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/commands/cmd_session.py` | Modify the mixin to build the runner, route through a table, and delete the moved methods. | Separate concern. | `REQ-001`, `REQ-003`, `REQ-004` / `AC-1`, `AC-3` | `scripts/agent/commands/cmd_session.py` `async def _run_maintenance_job(`, `db_dispatch: dict[str, Callable[[], Awaitable[None]]] = {` (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify the fixture to build the runner and replace approval and guard on it. | The methods move. | `REQ-005` / `AC-4` | `tests/agent/commands/test_agent_cmd_session.py` `cmd._confirm_for_job = AsyncMock(return_value=confirmed)` (checked in Step 2) | itself | Verified |
| `tests/agent/commands/test_command_blocking_offload.py` | Modify the fixture to build the runner and replace approval and guard on it. | The methods move. | `REQ-005` / `AC-4` | `tests/agent/commands/test_command_blocking_offload.py` `cmd._free_space_guard = MagicMock(return_value=True)` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Modify the manifest by regenerating it. | A public class is added. | `REQ-006` / `AC-5` | `registry/manifests/agent_api.yaml` is named by `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (checked in Step 3) | `N/A: generated` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify the generated block by regenerating it. | A public class is added. | `REQ-006` / `AC-5` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` `class DbSessionOps` row (checked in Step 3) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/commands/test_command_arg_parsing.py` | Its `__new__` fixture calls only `_parse_export_args`, which stays in the mixin, so it needs no runner. | `REQ-005` |
| `tests/agent/commands/test_command_registry_consistency.py` | Pins `_SessionMixin` as the `/jobs` owner and the mixin count. | `REQ-004` |
| `tests/agent/commands/test_command_modules_import.py` | Discovers modules from the file system, so the new one is covered. | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg` finds none of `_run_maintenance_job`, `_confirm_for_job`, `_free_space_guard`, `_report_job` defined in `cmd_session.py`.
- `AC-2` (`REQ-002`): The session command, offload, and job-interrupt cases pass with only fixture changes.
- `AC-3` (`REQ-003`, `REQ-004`): `/session` and `/jobs` behave as before and the registry consistency tests pass unchanged.
- `AC-4` (`REQ-005`): No test sets `_confirm_for_job` or `_free_space_guard` on a mixin instance.
- `AC-5` (`REQ-006`): `tools/check_module_size.py`, `lint-imports`, and the reference check pass.

## Tests
- `REQ-002`, `REQ-005`: Existing command and offload cases with retargeted fixtures.
- `REQ-004`: Registry consistency cases.
- `REQ-001`, `REQ-003`, `REQ-006`: Search and checkers.

## Documentation Impact
Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `registry/manifests/agent_api.yaml` (`REQ-006`). The command registry document needs no mixin-map change.

## Assumptions
- The runner keeps reading the job registry from `ctx.services_required` at call time, as the mixin does.
- Overlap judgment: sequencing dependency on the usage-string and Ctrl-C job Plans (recorded in Scope); the regenerated reference and manifest shared with the startref011 and startref008 Plans are compatible because the generator rebuilds them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/maintenance_job_runner.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_session.py` | Modify | Low | 15 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_blocking_offload.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 40 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: new module.
- `MaintenanceJobRunner(ctx, out)` exposes `run(operation, store, run_callable)` and keeps `_confirm_for_job`, `_free_space_guard`, `_report_job`, and the session-target helper private; `_job_session_target` moves with it, its only caller.
- Route table: built per call because `checkpoint` and `recover` read the argument tail; `purge` keeps its validate-then-run method and calls the runner.
- Consumer scan (`rg`): the moved names occur only in the module and the two test fixtures.
- Predictable fallout check: `cmd_session.py` shrinks; the new module is far below 32768 B; no pinned count covers `commands/` modules except a lower bound.

## Implementation steps
1. **Phase 1: Runner**
   - [ ] Create the class and move the methods (`REQ-001`, `REQ-002`; `scripts/agent/commands/maintenance_job_runner.py`).
2. **Phase 2: Mixin**
   - [ ] Build the runner, route through the table, and delete the methods (`REQ-001`, `REQ-003`, `REQ-004`; `scripts/agent/commands/cmd_session.py`).
3. **Phase 3: Tests**
   - [ ] Update both fixtures (`REQ-005`; `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`).
4. **Phase 4: Generated reference**
   - [ ] Run `uv run python tools/generate_reference_table.py --type agent_subpackages --manifests` (`REQ-006`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-006`; `scripts/agent/commands/maintenance_job_runner.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/maintenance_job_runner.py`).

### Release units
**Unit**: runner extraction | **Phases**: 1, 2, 3 | **Reason**: fixtures replace methods that move

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Command tests | Unit / Integration | `uv run pytest tests/agent/commands` | All pass | Pass (included in a 1735-case batch run) |
| Size and reference | Checkers | `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --type agent_subpackages --check` | Pass | All modules within limit; no drift |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A test replaces a method on the mixin that production no longer calls, so it passes vacuously. → **Mitigation**: Search the tests for the four names after the change (`AC-4`).
- **Risk**: The cancel callback or `finally` is lost in the move. → **Mitigation**: Keep the interrupt cases of the Ctrl-C Plan green.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the runner | Completed | — | 20261223-152600 |  |
| 2 | Delegate and table | Completed | — | 20261223-152600 |  |
| 3 | Retarget fixtures | Completed | — | 20261223-152600 |  |
| 4 | Regenerate | Completed | — | 20261223-152600 |  |
| 5 | Validate and hand off | Completed | — | 20261223-152600 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-150817_01_scripts_agent_commands_maintenance_job_runner.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261223-150817_02_scripts_agent_commands_cmd_session.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-150817_03_tests_agent_commands_test_agent_cmd_session.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-150817_04_tests_agent_commands_test_command_blocking_offload.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-150817_05_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261223-150817_06_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003824_cmdref004_split-session-jobs-mixin.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-014452
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/commands/maintenance_job_runner.py`, `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `scripts/agent/commands/maintenance_job_runner.py` | 1, 5 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/commands/maintenance_job_runner.py` | 1, 5 | AC-1, AC-2 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-001 | Implementation Intent | `scripts/agent/commands/cmd_session.py` | 2 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-003 | Required Changes | `scripts/agent/commands/cmd_session.py` | 2 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-004 | Constraints | `scripts/agent/commands/cmd_session.py` | 2 | AC-1, AC-3 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes | `tests/agent/commands/test_command_blocking_offload.py` | 3 | AC-4 | `tests/agent/commands/test_command_blocking_offload.py` | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria; Documentation Impact | `registry/manifests/agent_api.yaml` | 4 | AC-5 | Checkers | Confirmed by repository evidence |
| REQ-006 | Acceptance Criteria; Documentation Impact | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-5 | Checkers | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-150817 -->
