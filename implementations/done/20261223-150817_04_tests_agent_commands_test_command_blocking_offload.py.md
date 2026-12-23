## Goal
- Modify the fixture to build the runner and replace approval and guard on it.

## Scope
**Release unit**: runner extraction
- One file: `tests/agent/commands/test_command_blocking_offload.py`.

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
`tests/agent/commands/test_command_blocking_offload.py`
### Procedure
- Update both fixtures (`REQ-005`; `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/commands/test_command_blocking_offload.py`).
### Method
- The methods move.
### Details
- The methods move.
- `REQ-005`: Tests that replace `_confirm_for_job` and `_free_space_guard` replace them on the runner, and `object.__new__` fixtures that dispatch jobs build the runner.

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
- `AC-4` (`REQ-005`): No test sets `_confirm_for_job` or `_free_space_guard` on a mixin instance.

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261223-003824_cmdref004_split-session-jobs-mixin.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014452_cmdref004_split-session-jobs-mixin.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150817
- **Related target files**: `tests/agent/commands/test_command_blocking_offload.py`
