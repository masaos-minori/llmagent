# Read the session vector mode directly

## Priority
Low

## Summary
Fallbacks treat a missing `session_vector_enabled` as enabled to suit test doubles.

## Background
- `DbConfig` declares the field and `SQLiteHelper` has the property; `_vector_enabled` and `getattr` calls keep the pre-mode behavior for doubles.

## Problem
A compatibility fallback in production code.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Read the attribute directly. No test double needs a change: `DbConfig` declares the field, and the connection doubles in the write tests are `MagicMock` objects.

## Target Files or Areas
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/write_ops.py`

## Required Changes
- Replace the fallbacks and delete the helper.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- No `getattr` fallback for the mode remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Shares files with memory002 and memory003.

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
- **Generated at**: 20261223-235110
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/write_ops.py`
