# Audit the pipeline workflow texts for restated rules and propose removals

## Priority
Low

## Summary
The pipeline workflow files repeat rules in several places with different wording. Read them, list the restatements with their sizes, and propose removals. This is an investigation; edit nothing before the list is reviewed.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. Measured: only 18 long lines are identical across the 79 files of `skills/`, `rules/`, `templates/` and `prompts/` (about 2.6 KB), so verbatim copying is not the main cost. The workflow files use `MUST NOT` 33 times (issue-to-plan), 28 times (implementation) and 23 times (procedure); whether these restate `rules/` or each other was not verified by reading.

## Problem
Restated rules cost tokens and can contradict each other when one copy is edited.

## Reason for Change
The workflow files are the largest instruction inputs of the pipeline.

## Implementation Intent
Read the three workflows with the rules they cite, produce a list of restatements (location, the rule it repeats, bytes), and propose for each: remove, point to the rule, or keep with a reason.

## Target Files or Areas
- `skills/issue-to-plan/workflow.md`
- `skills/plan-to-implementation-procedure/workflow.md`
- `skills/code-implementation/workflow.md`
- `rules/ai-execution.md`, `rules/workflow-lifecycle.md`

## Required Changes
- Produce the restatement list.
- Get the owner's decision per item.
- Apply the approved removals and run the workflow checks.

## Constraints
No removal that changes a rule's meaning. Edits only after the owner's review.

## Acceptance Criteria
- The list exists with locations and sizes.
- Approved removals are applied and the doc and workflow gates pass.
- The total size reduction is recorded.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py` after edits.

## Documentation Impact
The workflow texts.

## Out of Scope
Changing rules; changing tools.

## Dependencies
- Related: issues/20261217-195114_wfimp003_new-marker-guidance.md (edits the same workflow file) and issues/20261217-195122_wfimp011_skill-quickref-cards.md.

## Unresolved Questions
- How much restatement exists: unknown; this issue measures it.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195124
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `rules/ai-execution.md`, `rules/workflow-lifecycle.md`
