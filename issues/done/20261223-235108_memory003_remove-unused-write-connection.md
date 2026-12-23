# Remove the unused caller-supplied connection option

## Priority
Low

## Summary
The memory write operations accept a database handle that production never passes.

## Background
- `save_event`, `write_relation`, and `increment_recurrence` in `write_ops.py` take `db=`; production calls in `ingestion.py` never pass it; one test does.

## Problem
Unused branches in the write path.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the option and its branches.

## Target Files or Areas
- `scripts/agent/memory/write_ops.py`

## Required Changes
- Remove the parameter and branches.
- Delete the test that only exercises it and regenerate the reference.

## Constraints
- Transaction and refusal behavior of the default path is unchanged.

## Acceptance Criteria
- No `db` parameter remains on the three functions.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Generated reference.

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
- **Generated at**: 20261223-235108
- **Related target files**: `scripts/agent/memory/write_ops.py`
