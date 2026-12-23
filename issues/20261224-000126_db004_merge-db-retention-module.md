# Merge db/retention.py into maintenance.py

## Priority
Low

## Summary
`db/retention.py` is under 2 KB.

## Background
- Its production importers are `maintenance.py` and `artifact_retention.py`, which already imports from `maintenance`.

## Problem
A small module beside its main consumer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the three functions unchanged.

## Target Files or Areas
- `scripts/db/retention.py`
- `scripts/db/maintenance.py`
- `scripts/db/artifact_retention.py`

## Required Changes
- Move the functions, delete the module, update imports.

## Constraints
- The functions delete files; move them without edits.
- Stop if the module size limit would be exceeded.

## Acceptance Criteria
- No `db.retention` import remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update references if any.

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
- **Generated at**: 20261224-000126
- **Related target files**: `scripts/db/retention.py`, `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`
