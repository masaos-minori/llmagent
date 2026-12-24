# Keep work item IDs unique across archives

## Priority
Medium

## Summary
The same ID names different work items in `issues/done` and `plans/done`.

## Background
- Counting repeated `_<id>_` parts gives more than 100 repeated IDs in each of `issues/done` and `plans/done`.
- On 2026-12-24 a procedure run for `audit001` and `policy001` first resolved older Issues with the same ID.
- Verified against the working tree on 2026-12-24.

## Problem
A lookup by ID can silently pick another work item.

## Reason for Change
Traceability by ID is not reliable.

## Implementation Intent
Refuse a new ID that already exists, and resolve references by full path.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/generate_issue_batch.py`
- `tests/tools`

## Required Changes
- Reject an ID already present in an open or `done/` directory, or define IDs as unique only with their timestamp and say so.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Creating a work item with a used ID fails, or the documented rule makes the timestamp part of the ID.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
`rules/pipeline.md` or the template that defines the ID.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Enforce uniqueness (recommended) or document the timestamp as part of the key. Existing files are not renamed.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115035
- **Related target files**: `tools/generate_workitem.py`, `tools/generate_issue_batch.py`, `tests/tools`
