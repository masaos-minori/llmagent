## Goal
- Create the module with `MaintenanceJobRunner` (new).

## Scope
**Release unit**: runner extraction
- One file: `scripts/agent/commands/maintenance_job_runner.py`.

## Assumptions
- The runner keeps reading the job registry from `ctx.services_required` at call time, as the mixin does.
- Overlap judgment: sequencing dependency on the usage-string and Ctrl-C job Plans (recorded in Scope); the regenerated reference and manifest shared with the startref011 and startref008 Plans are compatible because the generator rebuilds them.

## Design decisions
- Path B: new module.
- `MaintenanceJobRunner(ctx, out)` exposes `run(operation, store, run_callable)` and keeps `_confirm_for_job`, `_free_space_guard`, `_report_job`, and the session-target helper private; `_job_session_target` moves with it, its only caller.
- Route table: built per call because `checkpoint` and `recover` read the argument tail; `purge` keeps its validate-then-run method and calls the runner.
- Consumer scan (`rg`): the moved names occur only in the module and the two test fixtures.
- Predictable fallout check: `cmd_session.py` shrinks; the new module is far below 32768 B; no pinned count covers `commands/` modules except a lower bound.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/maintenance_job_runner.py` (new)
### Procedure
- Create the class and move the methods (`REQ-001`, `REQ-002`; `scripts/agent/commands/maintenance_job_runner.py`).
- Run the Validation plan commands (`REQ-006`; `scripts/agent/commands/maintenance_job_runner.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/commands/maintenance_job_runner.py`).
### Method
- New file; the flow moves here.
### Details
- New file; the flow moves here.
- `REQ-001`: `MaintenanceJobRunner` (new) in a new module owns registration, approval, guard, run, and report, including the job-state wiring added by the Ctrl-C Plan; `cmd_session.py` no longer defines the four runner methods.
- `REQ-002`: Registration, approval, cancellation, and reporting order and all messages are unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands`
- `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --type agent_subpackages --check`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`): `rg` finds none of `_run_maintenance_job`, `_confirm_for_job`, `_free_space_guard`, `_report_job` defined in `cmd_session.py`.
- `AC-2` (`REQ-002`): The session command, offload, and job-interrupt cases pass with only fixture changes.

## Out of Scope
- Job semantics, a new mixin class, moving `/jobs` (`_cmd_jobs` stays in `_SessionMixin`, OD-02), and the `DbSessionOps` carrier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152600 | 20261223-152600 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-152600 | 20261223-152600 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-152600 | 20261223-152600 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003824_cmdref004_split-session-jobs-mixin.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014452_cmdref004_split-session-jobs-mixin.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150817
- **Related target files**: `scripts/agent/commands/maintenance_job_runner.py`
