# Document a section-limited read of a plan for the orientation step

## Priority
Medium

## Summary
Plans are 30 to 64 KB and are read whole at the start of each cycle although the orientation step needs only the goal, the scope, the rows, the steps and the release units. State a section-limited read in the workflow, or add a preset if the existing tools cannot do it.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. Measured sizes of archived plans of the batch: 64 KB (flowrev018), 53 KB (flowrev020), 43 KB (flowrev002), 41 KB (flowrev017). `tools/check_plan_target_rows.py` prints the rows only. `tools/view_md_sections.py` already reads chosen sections (it is used that way in `skills/issue-creator/SKILL.md`), but the procedure workflow does not name a plan-section preset.

## Problem
Orientation and triage read the full body, including the long Background and evidence cells that are needed only when claims are verified.

## Reason for Change
Reduces the tokens read before the verification step.

## Implementation Intent
Define the list of sections for orientation, document the one-line command in Step 2, and add a preset only if `view_md_sections.py` cannot express it. The full plan is still read for Step 3a claims.

## Target Files or Areas
- `skills/plan-to-implementation-procedure/workflow.md`
- `tools/view_md_sections.py` (read; change only if needed)
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Confirm that the section reader covers the needed sections.
- Add the command to Step 2 and state when to read the full plan.
- Add a preset or a plan-aware option only if needed.

## Constraints
Must not weaken the requirement to verify claims against the source.

## Acceptance Criteria
- Step 2 names a command that prints only the orientation sections.
- The output for a sample plan is at most about a quarter of the plan size (measure and record).

## Testing Expectations
Run the command on three archived plans; tool tests only if a tool changes.

## Documentation Impact
Step 2 text of the workflow.

## Out of Scope
Changing the plan template; skipping Step 3a.

## Dependencies
- Related: issues/20261217-195121_wfimp010_plan-template-redundancy.md (template-level reduction), issues/20261217-195122_wfimp011_skill-quickref-cards.md (skill-level reduction).

## Unresolved Questions
- Whether a quarter of the size is reachable: unknown; measure.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195120
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `tools/view_md_sections.py` (read; change only if needed), `tools/TOOL_DESCRIPTIONS.md`
