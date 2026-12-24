# Decide the fate of the legacy requires/ directory

## Priority
Low

## Summary
`requires/` holds 967 tracked files and is not part of the pipeline.

## Background
- `git ls-files requires` counts 967.
- `rules/pipeline.md` does not define the layer; `tools/check_workitem_traceability.py` still handles `requires/`.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed 967 tracked files.
- New: 27 work items name a `requires/` path as their source requirement, so deletion would break those references.
- `skills/issue-to-plan/workflow.md` only says that no requirement document is produced; it does not need a change.

## Problem
A retired layer stays in the tree and in tool code.

## Reason for Change
It adds files and a code path nobody maintains.

## Implementation Intent
Record that it is kept and why.

## Target Files or Areas
- `requires`
- `tools/check_workitem_traceability.py`
- `skills/issue-to-plan/workflow.md`

## Required Changes
- Record the owner's decision and apply it.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Either the directory and its handling are gone, or a rule states why they stay.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
The skill that mentions `requires/`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
Deleting 967 files needs the owner's explicit approval.

Decision (2026-12-24): Keep and document (changed from removal): nothing is deleted, so no destructive approval is needed.

## AI Implementation Instruction
Re-verify each cited fact before changing anything. Make the smallest change. Where a decision is listed under Unresolved Questions, record the choice made and why.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-115038
- **Related target files**: `requires`, `tools/check_workitem_traceability.py`, `skills/issue-to-plan/workflow.md`
