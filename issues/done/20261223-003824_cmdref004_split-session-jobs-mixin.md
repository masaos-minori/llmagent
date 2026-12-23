# Move the maintenance job runner out of the session mixin

## Priority
Low

## Summary
_SessionMixin also carries the maintenance job run/approve/report flow. Move it into a plain collaborator class; /jobs stays where it is.

## Background
Verification (2026-12-23, adversarial re-check): Corrected; the /jobs move is refuted.
- plans/done/20261124-001800_cliplc003_maintenance-job-framework.md OD-02 (owner decision, 2026-11-24): /jobs is handled inside an existing mixin so the pinned mixin counts hold. tests/agent/commands/test_command_registry_consistency.py asserts that _SessionMixin owns the /jobs handler and that the MRO has a fixed number of Mixin classes. A new jobs mixin would reverse that decision.
- cmd_session.py is 22236 bytes, under the 32768-byte gate, so this is a readability refactoring only.
- A composed class that is not a Mixin (the shape DbSessionOps already has) does not touch OD-02.

## Problem
- Explicit in code: cmd_session.py holds _run_maintenance_job(), _confirm_for_job(), _free_space_guard() and _report_job() besides session handling.
- Explicit in code: _cmd_session() builds a dictionary of lambdas on every call to route maintenance subcommands.

## Reason for Change
The approval and job-record flow is a separate concern from session commands and is easier to review alone.

## Implementation Intent
Add a MaintenanceJobRunner class (context and output port injected, like DbSessionOps) that owns registration, approval, guard, run and report. _SessionMixin builds it in __init__ and keeps the routing and _cmd_jobs.

## Target Files or Areas
- scripts/agent/commands/cmd_session.py
- a new scripts/agent/commands/maintenance_job_runner.py
- tests/agent/commands/test_agent_cmd_session.py
- tests/agent/commands/test_command_blocking_offload.py
- tests/agent/commands/test_command_arg_parsing.py

## Required Changes
- Move the four runner methods into the new class.
- Replace the lambda dictionary with a table of (store, operation, callable).
- Retarget the tests that replace _confirm_for_job and _free_space_guard on the mixin instance, and give the object.__new__ fixtures the runner.

## Constraints
Job registration, approval, cancellation and reporting order must not change. No new Mixin class; _cmd_jobs stays in _SessionMixin (OD-02). Keep DbSessionOps as the carrier of the maintenance service (issues/done/20261221-031940_cmdrev006_stats-service-instance-bypass.md).

## Acceptance Criteria
- /session and /jobs behave as before; the registry consistency tests pass unchanged.
- cmd_session.py no longer contains the four runner methods.
- tools/check_module_size.py and lint-imports pass.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Regenerate manifests and reference tables; the command registry document needs no mixin-map change.

## Out of Scope
Changing job semantics.

## Dependencies
Depends on issues/20261223-003823_cmdref003_usage-from-command-defs.md .
Coordinate with issues/20261223-002440_replref006_unused-input-job-seam.md (both edit cmd_session.py job handling; do replref006 first).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move code; no behavior change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003824
- **Related target files**: scripts/agent/commands/cmd_session.py, a new scripts/agent/commands/maintenance_job_runner.py, tests/agent/commands/test_agent_cmd_session.py, tests/agent/commands/test_command_blocking_offload.py
