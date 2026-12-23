# Decide whether the `existing_task_id` resume path stays

## Priority
Low

## Summary
Task resumption by id is documented and tested but no production caller supplies the id.

## Background
`plans/done/20261030-114041_wfrecovery001_workflow-recovery-state-machine.md` UNK-01 records an owner decision (2026-10-30): keep a resume contract (`pending` / `failed` claimable; `running`, `completed`, `halted` rejected) and keep the documents describing resume, although no caller passes `existing_task_id`. That plan's design was later superseded by lease-based recovery and its claim contract was never implemented (commit `e23df1103`).

Verification 2026-12-23: **Corrected**.
- No production caller passes `existing_task_id`: confirmed (tests only).
- The current guard rejects only `halted`, not `running` / `completed` as the 2026-10-30 decision intended.
- The question has a prior decision, so removal needs the owner to revoke it, not just to decide.
- `agent_06_04` states that incomplete outcomes are not resumed automatically, and `get_task_by_id` is used only by this branch.

The target document path was corrected (`turn-processing-flow-workflow-engine`).

## Problem
`Orchestrator` calls `execute_turn` without `existing_task_id`; the resume branch of `_init_workflow_task` runs only from tests (Explicit in code). `agent_03_03` documents resuming existing tasks, and `cancelrev001` notes the missing caller.

## Reason for Change
An unused branch with halted-task rules must be maintained and reads as an operator feature.

## Implementation Intent
Ask the owner whether the 2026-10-30 decision still applies. Until revoked, keep the path. If revoked, remove the parameter, branch, tests and documentation; if kept, record that no operator entry point exists (wiring one is a separate feature).

## Target Files or Areas
- `scripts/agent/workflow_engine_adapter.py`
- `scripts/agent/orchestrator.py`
- `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

## Required Changes
- Record the decision.
- Apply it to code, tests and docs.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- Either a production caller exists or no resume parameter and documentation remain.

## Testing Expectations
Adapter and engine tests.

## Documentation Impact
Update the resume section.

## Out of Scope
Startup recovery of stale attempts.

## Dependencies
Decide wfref003 first; a resumed-task replay scope needs this path. wfref002 edits the same function.

## Unresolved Questions
Does the 2026-10-30 decision to keep a resume contract still apply after its plan was superseded: owner decision.

## AI Implementation Instruction
Do not add a new command as part of this issue without approval.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003111
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/orchestrator.py`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
