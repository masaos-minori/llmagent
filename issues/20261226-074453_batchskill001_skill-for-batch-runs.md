# Turn the repeated batch instruction into a skill with progress reports

## Priority
Medium

## Summary
A long review-to-implementation instruction is re-run from a memo file. Make it a skill that reports progress and knows when to stop.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Operationally observed`: one session ran `memo-issue.md` repeatedly and the user asked for progress about 20 times.
- `Operationally observed`: the memo says to delete finished items from a file list, but it holds no such list.
- `Operationally observed`: the fourth round report stated that repeating the instruction would find almost nothing.

## Problem
Progress is invisible during long runs, and the instruction has no stop condition.

## Reason for Change
Batch runs are now the main way work is done.

## Implementation Intent
Move the fixed stages into a skill. Keep the review targets as input. Report after each batch and stop when a round yields little.

## Target Files or Areas
- `skills`
- `routing.md`

## Required Changes
- Define the stages, the input list, and the per-batch progress report.
- Define a stop condition.
- Keep progress in a file so a later session can resume.

## Constraints
- Skill size ceilings hold.
- Reuse the existing pipeline skills instead of restating them.

## Acceptance Criteria
- A batch run reports after each batch without being asked.
- The stop condition is testable.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Skill files and `routing.md`.

## Out of Scope
- Parallel execution of the batch.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: the threshold for the stop condition.

## AI Implementation Instruction
- Do not restate the steps of the pipeline skills.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074453
- **Related target files**: `skills`, `routing.md`
