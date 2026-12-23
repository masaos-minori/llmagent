# Resolve three contradictory or dangling instructions in the pipeline documents

## Priority
Medium

## Summary
Three places tell the AI two different things: which Plan column marks a new file, whether the Plan timestamp comes from `date` or from the scaffold tool, and a heading that no longer exists. Make each one say one thing.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). (1) `rules/workflow-lifecycle.md` lines 62-68 say a file not yet created has its Reason for Modification state "New file", and `templates/plan.md` line 187 says `audit_plan_target_paths.py` reads the Change Responsibility text (`Explicit in code`; `rg -n 'New file|Change Responsibility' rules/workflow-lifecycle.md templates/plan.md`). Whether the audit also accepts "New file" in the other column is `Needs confirmation`. (2) `skills/issue-to-plan/workflow.md` line 322 says to run `date +%Y%m%d-%H%M%S`, while the same Step says to scaffold with `generate_workitem.py --kind plan`, which derives the filename itself (`Explicit in code`; Step 7 uses "the Step 5 timestamp" for `Generated at`). (3) `skills/plan-to-implementation-procedure/workflow.md` line 383 cites "`Procedure-Specific Guidance`", and `rg -n 'Procedure-Specific Guidance' skills rules templates` finds no heading of that name (`Explicit in code`).

## Problem
An AI that follows the lifecycle rule can write the new-file marker in the column the audit does not read. It can also run `date` and pass a second timestamp that disagrees with the scaffold's name. A dangling reference sends the AI looking for a section that does not exist.

## Reason for Change
Each one is a likely operation error on the main path of the workflow, found by reading and not yet by a failed run.

## Implementation Intent
Confirm each reading against the tool, then change the text (not the tool) to the single correct statement: name the column the audit reads, state that the tool's output filename is the timestamp, and delete or re-point the dangling clause.

## Target Files or Areas
- `rules/workflow-lifecycle.md` (Frozen criteria, lines 62-68)
- `templates/plan.md` (line 187)
- `skills/issue-to-plan/workflow.md` (Step 5 and Step 7 timestamp text)
- `skills/plan-to-implementation-procedure/workflow.md` (line 383)
- `tools/audit_plan_target_paths.py`, `tools/generate_workitem.py` (read only, to confirm)

## Required Changes
- Run the audit on a Plan row that marks a new file in each column and record which are accepted.
- Make the lifecycle rule and the template name the same column.
- Remove the `date` instruction or state when it applies, and state the timestamp's source once.
- Delete or re-point the `Procedure-Specific Guidance` clause.

## Constraints
- No change to the tools' behavior in this issue.
- Archived Plans are not edited.

## Acceptance Criteria
- `rg -n 'Procedure-Specific Guidance' skills rules templates` returns nothing.
- The lifecycle rule and `templates/plan.md` name the same column for a new file.
- The issue-to-plan timestamp text has one source.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Four documents as listed in Target Files or Areas.

## Out of Scope
- Making the tool accept both columns.
- Other contradictions (see issues/20261223-192402_wfimp008_rules-contradictions.md).

## Dependencies
- `issues/20261223-174406_wfeff007_skill-load-rule-dedup.md` edits `skills/issue-to-plan/` and `skills/plan-to-implementation-procedure/`; no order is required.

## Unresolved Questions
- Which column the audit actually requires for a new file: `Needs confirmation`; settled by the first Required Change.

## AI Implementation Instruction
Confirm with the tool before editing the text. If the audit's behavior differs from what the template says, report it instead of choosing silently.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Item 1 confirmed by running the tool: a new path with "New file" in `Change Responsibility` passes `audit_plan_target_paths.py`; with it in `Reason for Modification` the tool reports `missing target path`. `rules/workflow-lifecycle.md` names the wrong column.
- Item 2 confirmed: `tools/generate_workitem.py` `main` takes the timestamp from its own clock; the `date` command in Step 5 is not used by the scaffold.
- Item 3 confirmed, but the acceptance command is vacuous: the reference is split over two lines (`plan-to-implementation-procedure/workflow.md` lines 382-383), so `rg -n 'Procedure-Specific Guidance'` already returns nothing. Use `rg -nU 'Procedure-Specific\s+Guidance' skills rules templates`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192401
- **Related target files**: `rules/workflow-lifecycle.md`, `templates/plan.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`
