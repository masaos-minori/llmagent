# Detect and reconcile open steps in archived work items

## Priority
Medium

## Summary
Many archived plans and procedures still show steps that are not complete, and the close gate lets some through.

## Background
- `_get_workitem_files` in `tools/manage_workitem_stage.py` globs only the open directory.
- A scan of the execution tables found about 670 files in `plans/done` and 630 in `implementations/done` with Pending, In Progress, or Blocked rows. The scan is approximate and must be repeated with the tool's own parser.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Measured with the tool's parser: 666 of 3910 plans and 580 of 15301 procedures in `done/` have open rows.
- Refuted: `detect-unexecuted-archive` does read `implementations/done` (recent window).
- Mostly by design for plans: `finish_plan_procedures.py` archives a Plan before implementation, so `Pending` rows are expected there.
- Confirmed hole: `pending_rows` matches only `Pending`.

## Problem
The archive cannot be trusted as a record of what was done.

## Reason for Change
`detect-stale` reads only open items, and `detect-unexecuted-archive` reads only recent procedure archives.

## Implementation Intent
Make the detectors able to read `done/`, then decide how to treat the existing rows.

## Target Files or Areas
- `tools/manage_workitem_stage.py`
- `tests/tools`
- `skills/code-implementation/workflow.md`

## Required Changes
- Decide for the existing files: annotate, or accept with a cut-off date.
- Stop new archives with open rows if a path still allows it.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- A new procedure archive with unfinished rows is refused.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
The skill that describes the detectors.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Whether the rows come from forced closure or from before the close gate.

Decision (2026-12-24): Accept existing rows without rewriting; tighten the gate only.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115034
- **Related target files**: `tools/manage_workitem_stage.py`, `tests/tools`, `skills/code-implementation/workflow.md`
