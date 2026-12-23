# Move startup recovery and purge operations out of `StateStore`

## Priority
Low

## Summary
`StateStore` holds facade methods and the startup recovery and event-purge logic, unlike the task and attempt operations that already have their own modules.

## Background
Verification 2026-12-23: **Corrected** (targets and one change bullet).
- The recovery and purge code is in `state_store.py` as described. `get_execute_attempt_count` is annotated and implemented to return an int, so the `None` guard in `session_persister` is unreachable, but `tests/agent/test_session_persister.py` (`test_closes_store_when_attempt_count_is_none`) feeds it `None`.
- `StateStore._scalar_count` serves `get_execute_attempt_count`, not recovery, and its delegation to `task_ops` was decided by `wfrev003`; it is out of scope.
- `registry/manifests/agent_api.yaml` lists `RecoveryReport`, `AttemptEntry` and `ClassifiedAttempt` under `state_store.py`.
- `wfaudit015` routed recovery through the facade, so the public `StateStore` methods must stay; ADR-001 cites them.

## Problem
`recover_stale_attempts`, `_classify_running_attempts`, `purge_finished_workflow_events` and the recovery report types live in `scripts/agent/workflow/state_store.py`; `session_persister` also guards an execute-attempt count against `None` although the method always returns an int (Explicit in code).

## Reason for Change
One module owns connection lifetime, a facade and recovery policy.

## Implementation Intent
Move recovery and purge into an operations module following the pattern of `task_ops` and `attempt_ops`; drop the dead guard.

## Target Files or Areas
- `scripts/agent/workflow/state_store.py`
- `scripts/agent/session_persister.py`
- `tests/agent/test_session_persister.py`
- `registry/manifests/agent_api.yaml`
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

## Required Changes
- Create the operations module and delegate from `StateStore`.
- Remove the unreachable `None` guard and its test.
- Update patch targets, the `_classify_running_attempts` citation in `agent_03_03` and the API manifest and generated reference.

## Constraints
Behavior-neutral; keep the store lock and transaction boundaries.

## Acceptance Criteria
- Recovery and purge logic is outside `state_store.py`.
- Recovery tests pass unchanged in meaning.

## Testing Expectations
State store, stale recovery lease and workflow state store tests; import-linter.

## Documentation Impact
Update the symbol path cited for stale-attempt classification.

## Out of Scope
Recovery rules.

## Dependencies
Shares `state_store.py` with wfref007 and wfref003; do not edit concurrently. wfref001 is unaffected.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move, do not rewrite.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003113
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/session_persister.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
