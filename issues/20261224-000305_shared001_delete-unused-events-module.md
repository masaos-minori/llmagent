# Delete the unused shared events module

## Priority
Low

## Summary
`shared/events.py` has no production importer.

## Background
- `rg` for the module and its two event types finds only the module, documents, a checker baseline, and its test; the docstring says it has no consumers.

## Problem
Dead module.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the module, its test, baseline line, and document section.

## Target Files or Areas
- `scripts/shared/events.py`

## Required Changes
- Delete them and update the documents.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/40_shared/`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-000305
- **Related target files**: `scripts/shared/events.py`
