# Remove the dead store-less branch and unused parameters of `WorkflowEngineAdapter`

## Priority
Low

## Summary
The adapter keeps a local-store path that production never takes and two constructor parameters it never reads.

## Background
`plans/done/20261108-084008_wfaudit006_state-store-lifecycle-ownership.md` required deleting `_owns_state_store` (REQ-001) but kept the store-less local path for a direct CLI `task-init` caller (REQ-002, REQ-004). The flag is still in the code (kept by the `wfaudit008` commit), and no `task-init` caller exists in `scripts/`, `deploy/`, `init.d/` or `tools/`.

Verification 2026-12-23: **Corrected**.
- The store-less branch is unreachable in production and `diagnostic_store` / `tracer` are never read: confirmed.
- `_init_workflow_task` resets `_owns_state_store` to False on every call, so the `execute_turn` cleanup can never close the injected store; it is dead code, not a latent use-after-close.
- Callers without `store=` exist only in `tests/agent/workflow/test_adapter_store_ownership.py`.
- Removing the path supersedes the wfaudit006 store-less requirements and their tests.

## Problem
`execute_turn` always passes `self._state_store` to `_init_workflow_task`, so the `store is None` branch, `_owns_state_store` and the store close in the `execute_turn` cleanup are dead in production. `diagnostic_store` and `tracer` are stored and never read (Explicit in code).

## Reason for Change
The dead branch hides where the capacity tracker must be wired.

## Implementation Intent
Make the store a required input of task initialization and delete ownership tracking.

## Target Files or Areas
- `scripts/agent/workflow_engine_adapter.py`
- `scripts/agent/orchestrator.py`
- `tests/agent/workflow/test_adapter_store_ownership.py`

## Required Changes
- Make `store` required (or use `self._state_store`); remove the local construction, `close_store`, `_owns_state_store` and the close in `execute_turn`.
- Remove the two unused parameters and the matching arguments in the orchestrator.
- Delete or rewrite the store-less tests in `test_adapter_store_ownership.py`; keep the assertion that the injected store stays open after a turn.

## Constraints
Keep `WorkflowEngineWiringError` (pinned by the adapter guard tests).

## Acceptance Criteria
- The adapter never constructs or closes a `StateStore`.
- The injected store stays usable after a turn.

## Testing Expectations
Adapter, orchestrator and orchestrator integration tests.

## Documentation Impact
Check the workflow pages for wording about adapter-owned stores.

## Out of Scope
Capacity wiring itself.

## Dependencies
After wfref001. wfref004 edits the same function (`_init_workflow_task`); sessref005 edits the same orchestrator construction block.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the store-ownership regression test's intent.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003109
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `tests/agent/workflow/test_adapter_store_ownership.py`
