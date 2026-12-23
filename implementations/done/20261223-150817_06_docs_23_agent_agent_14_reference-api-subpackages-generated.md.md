## Goal
- Modify the generated block by regenerating it.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.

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
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`
### Procedure
- Run `uv run python tools/generate_reference_table.py --type agent_subpackages --manifests` (`REQ-006`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
### Method
- A public class is added.
### Details
- A public class is added.
- `REQ-006`: The generated reference and manifest list the new class; the module size and layer checks pass.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-5` (`REQ-006`): `tools/check_module_size.py`, `lint-imports`, and the reference check pass.

## Out of Scope
- Job semantics, a new mixin class, moving `/jobs` (`_cmd_jobs` stays in `_SessionMixin`, OD-02), and the `DbSessionOps` carrier.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152600 | 20261223-152600 | Implemented; validation gates and tests passed |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-152600 | 20261223-152600 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261223-003824_cmdref004_split-session-jobs-mixin.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014452_cmdref004_split-session-jobs-mixin.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150817
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
