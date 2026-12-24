# Keep work item IDs unique across archives

## Priority
Medium

## Summary
The same ID names different work items in `issues/done` and `plans/done`.

## Background
- Counting repeated `_<id>_` parts gives more than 100 repeated IDs in each of `issues/done` and `plans/done`.
- On 2026-12-24 a procedure run for `audit001` and `policy001` first resolved older Issues with the same ID.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Refuted the premise that uniqueness is expected: `skills/issue-creator/SKILL.md` says numbers restart with each batch and `{id}` never identifies an issue by itself.
- The 2026-12-24 wrong resolution came from a session-local script that globbed by ID, not from a repository tool.

## Problem
A lookup by ID can silently pick another work item.

## Reason for Change
Traceability by ID is not reliable.

## Implementation Intent
Resolve references by full path and say so in the pipeline rule.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/generate_issue_batch.py`
- `tests/tools`

## Required Changes
- State the identification rule in `rules/pipeline.md`.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- `rules/pipeline.md` states that the path identifies a work item.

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

Decision (2026-12-24): Keep the convention (changed from the Issue's recommendation) and state it in the pipeline rule. Existing files are not renamed.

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
