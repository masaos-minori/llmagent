# Detect and reconcile open steps in archived work items

## Priority
Medium

## Summary
Many archived plans and procedures still show steps that are not complete, and the detectors never read `done/`.

## Background
- `_get_workitem_files` in `tools/manage_workitem_stage.py` globs only the open directory.
- A scan of the execution tables found about 670 files in `plans/done` and 630 in `implementations/done` with Pending, In Progress, or Blocked rows. The scan is approximate and must be repeated with the tool's own parser.
- Verified against the working tree on 2026-12-24.

## Problem
The archive cannot be trusted as a record of what was done.

## Reason for Change
Both official detectors report nothing while the rows exist.

## Implementation Intent
Make the detectors able to read `done/`, then decide how to treat the existing rows.

## Target Files or Areas
- `tools/manage_workitem_stage.py`
- `tests/tools`
- `skills/code-implementation/workflow.md`

## Required Changes
- Add an archive scan to the detectors.
- Decide for the existing files: annotate, or accept with a cut-off date.
- Stop new archives with open rows if a path still allows it.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- The detectors report archived open rows.
- A new archive with open rows is refused or reported.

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
