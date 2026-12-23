# Remove the always-zero legacy memory report fields

## Priority
Low

## Summary
The session consistency report keeps fields for tables that no longer exist.

## Background
- The module says the legacy memories and memory_links fields are no longer read and stay at their defaults; the canonical DDL has no such tables.

## Problem
Dead report fields and checks.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the fields, assignments, and checks.

## Target Files or Areas
- `scripts/db/models.py`
- `scripts/db/session_consistency.py`
- `scripts/db/recovery_verification.py`

## Required Changes
- Remove the fields and their uses and update tests.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No legacy field remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, which says the report keeps the historical counts; `docs/41_db/` does not list the fields.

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
- **Generated at**: 20261224-000124
- **Related target files**: `scripts/db/models.py`, `scripts/db/session_consistency.py`, `scripts/db/recovery_verification.py`
