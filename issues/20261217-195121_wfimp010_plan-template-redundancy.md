# Review the plan template's target-file table for content that repeats other sections

## Priority
Low

## Summary
The target-file table of a plan has seven columns whose long cells repeat content of Background, Requirements and Implementation steps. Review which cells can be shortened and decide with the owner.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. `templates/plan.md` is 14.6 KB. In the largest plans of the batch the Change Responsibility and Repository Evidence cells restate the Background and Requirements, and the procedure documents then restate them again.

## Problem
The same statement exists in up to four places, so it costs tokens to read and can drift.

## Reason for Change
Plans are the largest inputs of the pipeline.

## Implementation Intent
List each column, its readers (tools and skills), and the content that duplicates other sections; propose a size guideline or merged cells. No template edit until the owner decides.

## Target Files or Areas
- `templates/plan.md`
- `tools/fill_plan_traceability_columns.py`, `tools/check_plan_target_rows.py` and other readers of the table (to identify)
- `skills/issue-to-plan/workflow.md`

## Required Changes
- Produce the reader inventory for each column.
- Propose the changes with their effect on readers.
- Record the owner's decision, then apply only the approved edits.

## Constraints
The table's column set is a contract with several tools; no edit without the inventory.

## Acceptance Criteria
- The inventory is complete (every reader of every column).
- The owner's decision is recorded.
- Any approved edit passes the plan structure checks on existing plans.

## Testing Expectations
Run the plan structure checks on archived and open plans after any approved edit.

## Documentation Impact
The template and the issue-to-plan text if columns change.

## Out of Scope
Editing existing plans; changing tools before the decision.

## Dependencies
- Related: issues/20261217-195120_wfimp009_plan-section-read.md.

## Unresolved Questions
- Which tools parse which columns: unknown; part of this issue.
- Whether the owner accepts shorter evidence cells: undecided.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195121
- **Related target files**: `templates/plan.md`, `tools/fill_plan_traceability_columns.py`, `tools/check_plan_target_rows.py` and other readers of the table (to identify), `skills/issue-to-plan/workflow.md`
