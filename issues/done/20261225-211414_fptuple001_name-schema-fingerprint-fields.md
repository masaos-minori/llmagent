# Replace the positional schema fingerprint tuple with a NamedTuple

## Priority
Low

## Summary
`schema_fingerprint.TableEntry` is a six-element tuple read by numeric index.

## Background
N/A: covered by Summary

## Problem
- `_is_name_only` uses `range(2, 6)`; `_raise_first_difference` uses `entry[1]` and `enumerate(parts, start=1)`; slot 1 holds either columns or FTS5 text.
- Two `for ... : raise` loops only ever report the first element.

## Reason for Change
This code gates database startup; index errors would be hard to see.

## Implementation Intent
A `NamedTuple` with named `columns` and `definition` fields; compare by attribute.

## Target Files or Areas
- `scripts/shared/schema_fingerprint.py`
- `tests/shared/test_schema_fingerprint.py`

## Required Changes
- Introduce the type.
- Use names instead of indices.

## Constraints
Refusal messages and comparison results are unchanged. Standard library only.

## Acceptance Criteria
- No numeric indexing of an entry remains.
- Existing fingerprint and store tests pass.

## Testing Expectations
`uv run pytest tests/shared tests/db tests/deploy`, ruff, mypy.

## Documentation Impact
N/A: internal type.

## Out of Scope
- DDL normalization rules.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Behaviour-preserving only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211414
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `tests/shared/test_schema_fingerprint.py`

## Verification (2026-12-25)
- Confirmed: positional six-element tuple; loops that only raise for the first element.
- Correction: `audit_store.identity.fingerprint_text` serializes the fingerprint with orjson and persists its hash, so `audit_store/identity.py` is also a target and the slot layout must stay; columns and FTS5 text remain one slot (`columns_or_definition`).
- Found: `_is_name_only` ignores the columns slot, so a real table with no index, constraint, key, or trigger is treated as name-only. Kept as is; filed as schemagate001.
