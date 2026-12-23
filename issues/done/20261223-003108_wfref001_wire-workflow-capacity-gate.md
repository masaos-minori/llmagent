# Pass the capacity tracker to the production workflow state store

## Priority
High

## Summary
Task creation is documented to be refused at critical capacity, but the store used in production has no tracker, so it is never refused.

## Background
`plans/done/20261203-155954_amem006_sqlite-capacity-policies.md` added the refusal; `plans/done/20261219-160356_capthr001_apply-capacity-thresholds-activation.md` (REQ-007) required the Agent to pass its tracker to the workflow create path.

Verification 2026-12-23: **Confirmed**.
- `orchestrator.py` builds `StateStore(db_config=ctx.cfg.db)`; the only `capacity=` wiring for a `StateStore` is in the adapter's store-less branch, which `execute_turn` never takes. The capthr001 plan row wired the adapter and missed the orchestrator.
- `factory.py` and `session_persister.py` also build stores without a tracker, but they never create tasks.
- The adapter already calls `capacity_monitor.refresh()` before `create_task` with an injected store.
- A refusal is a `RuntimeError` that reaches the REPL's generic per-turn handler, so the session stays usable.

## Problem
`Orchestrator.__init__` builds `StateStore(db_config=...)` without `capacity=`, so `task_ops` receives `None` and `_refuse_if_critical` returns. Only the `store is None` branch of `WorkflowEngineAdapter._init_workflow_task`, which production never takes, passes the tracker; the adapter still calls `capacity_monitor.refresh()` before creating a task (Explicit in code). `docs/41_db/db_08_active_databases.md` states that a critical level refuses task creation.

## Reason for Change
A documented production safety guard on `workflow.sqlite` is inactive.

## Implementation Intent
Supply the capacity monitor's tracker where the orchestrator builds the store.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/workflow/state_store.py`
- `tests/agent/test_capacity_monitor.py`
- `tests/agent/test_orchestrator.py`

## Required Changes
- Pass `capacity=ctx.capacity_monitor.tracker` when the orchestrator builds the store.
- Add a test that goes through `Orchestrator` and the adapter with a critical level and asserts that no task is created and the turn error is surfaced.

## Constraints
Read paths and startup recovery must keep working at critical level. Every turn creates a task, so after the fix a critical level refuses every user turn until the store is maintained; this is the documented behavior.

## Acceptance Criteria
- A critical `workflow` level refuses task creation on the production path.
- Non-critical levels are unchanged.

## Testing Expectations
The new integration-style test plus existing capacity and orchestrator tests (mock contexts may need a `capacity_monitor`).

## Documentation Impact
None expected once behavior matches the capacity section.

## Out of Scope
Threshold values and the capacity vocabulary.

## Dependencies
Do before wfref002, which deletes the branch that holds the current `capacity=` wiring.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Test through the production construction path; a test that builds the store with a tracker directly does not prove the fix.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003108
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/workflow/state_store.py`, `tests/agent/test_capacity_monitor.py`, `tests/agent/test_orchestrator.py`
