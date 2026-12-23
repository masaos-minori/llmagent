# Delete the unused shadow validation module

## Priority
Low

## Summary
`shared/security/shadow_validation.py` compares old and new audits, and nothing runs it.

## Background
- Only the package docstring, its test, and a taxonomy baseline refer to it; no runbook names it.

## Problem
Finished rollout tooling.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the module and test under the owner's unused-feature instruction.

## Target Files or Areas
- `scripts/shared/security/shadow_validation.py`
- `scripts/shared/security/__init__.py`

## Required Changes
- Delete the module, test, and baseline line; fix the docstring.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No reference remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Confirm no `docs/` mention.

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
- **Generated at**: 20261224-000306
- **Related target files**: `scripts/shared/security/shadow_validation.py`, `scripts/shared/security/__init__.py`
