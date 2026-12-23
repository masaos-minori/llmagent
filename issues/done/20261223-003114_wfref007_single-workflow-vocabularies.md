# Define workflow retry kinds and terminal statuses once and deduplicate attempt failure handling

## Priority
Low

## Summary
Retry-kind and terminal-status vocabularies are declared in more than one module, and the stage runner repeats the failed-attempt bookkeeping.

## Background
Verification 2026-12-23: **Confirmed**.
- Retry kinds appear as constants in `workflow_engine.py`, as `_RETRY_KINDS` plus the literal list in the error message in `workflow_loader.py`, and in the `RetryPolicy` docstring in `models.py`.
- `_TERMINAL_TASK_STATUSES` duplicates a subset of `models.TASK_STATUSES` under a keep-in-sync comment.
- `_run_stage` has four failed `finish_attempt` calls differing only in message, kind and detail. No test references the private names.

## Problem
Error kind constants in `workflow_engine` and the retry-kind set and error text in `workflow_loader` describe one vocabulary; the terminal task statuses in `state_store` are kept in sync with `models` by comment; `WorkflowEngine._run_stage` repeats the same `finish_attempt(..., "failed", ...)` call in several branches (Explicit in code).

## Reason for Change
Adding a kind or status requires coordinated edits with no check.

## Implementation Intent
Declare the vocabularies in `workflow/models.py` and give the failure bookkeeping one helper.

## Target Files or Areas
- `scripts/agent/workflow/models.py`
- `scripts/agent/workflow/workflow_engine.py`
- `scripts/agent/workflow/workflow_loader.py`
- `scripts/agent/workflow/state_store.py`

## Required Changes
- Move the vocabularies and import them.
- Extract the failed-attempt helper.

## Constraints
Accepted workflow definition values and recorded error kinds must not change.

## Acceptance Criteria
- Each vocabulary has one declaration.
- Stage failure records are unchanged.

## Testing Expectations
Workflow engine, loader and state store tests; `python -m agent.workflow.validate` on the shipped definitions.

## Documentation Impact
None expected.

## Out of Scope
Retry policy semantics.

## Dependencies
Shares `state_store.py` with wfref006 and wfref003; do not edit concurrently.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Behavior-neutral refactoring only.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003114
- **Related target files**: `scripts/agent/workflow/models.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow/workflow_loader.py`, `scripts/agent/workflow/state_store.py`
