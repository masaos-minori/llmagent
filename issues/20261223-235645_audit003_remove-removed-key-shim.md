# Remove the removed-key shim from the writer configuration

## Priority
Low

## Summary
Two removed configuration keys are refused by a special function although the unknown-key check refuses them.

## Background
- `free_disk_warning_percent` and `free_disk_critical_percent` appear only in `writer_config.py` and its test.

## Problem
A migration shim with no remaining producer.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the shim; keep fail-closed refusal through the unknown-key check.

## Target Files or Areas
- `scripts/audit_store/writer_config.py`

## Required Changes
- Delete the constant and function and update the test.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Both keys are still refused.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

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
- **Generated at**: 20261223-235645
- **Related target files**: `scripts/audit_store/writer_config.py`
