# Require independent verification according to the risk of a change

## Priority
Medium

## Summary
Adversarial verification is done unevenly. State when a second agent must verify.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Operationally observed`: batch reports of 2026-12-25 stated that the agent that implemented also verified. One round wrote code before the plan and skipped plan verification.
- `Operationally observed`: a commit of 2026-12-26 titled `docs(issues): file the independent review findings` files findings from such a review, so a second look does find more.

## Problem
The strength of verification depends on the run, not on the risk of the change.

## Reason for Change
Recent batches changed security checks.

## Implementation Intent
Require a separate verifier for security checks and persisted data. Leave other changes to the automatic checks.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `skills/code-implementation/workflow.md`
- `rules/workflow-lifecycle.md`

## Required Changes
- Define the risk classes that need a separate verifier.
- Record in the plan whether it was done.
- State that code is not written before its plan.

## Constraints
- Skill size ceilings hold.

## Acceptance Criteria
- The risk class is decidable from the plan text.
- A skipped verification is visible in the final report.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill and rule files only.

## Out of Scope
- Independent verification of every change.

## Dependencies
N/A: none

## Unresolved Questions
- Owner decision: the risk classes (recommended: security checks and persisted data).

## AI Implementation Instruction
- Do not add a verification pass for low-risk changes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074454
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, `rules/workflow-lifecycle.md`
