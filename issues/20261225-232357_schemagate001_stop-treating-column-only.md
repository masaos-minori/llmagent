# Stop treating column-only tables as name-only in the schema gate

## Priority
Medium

## Summary
The database schema gate skips index, trigger, and foreign-key comparison for canonical tables that have only columns.

## Background
Found while verifying fptuple001.

## Problem
`schema_fingerprint._is_name_only` reads indexes, constraints, foreign keys, and triggers, not columns. A real table with none of those is classified as a virtual marker, so an extra index or trigger on it is accepted and live tables named `<table>_*` are dropped from the comparison as shadow tables. Column drift is still refused. Affected: `sessions` (session DB) and `store_meta`, `call_attempt_history` (dedup store). Reproduce: canonical `CREATE TABLE t(a TEXT);` accepts a live extra `t_extra` table and a trigger on `t`.

## Reason for Change
The gate is documented as refusing any deviation.

## Implementation Intent
Mark virtual entries explicitly instead of inferring them from empty slots, keeping the audit stamp bytes.

## Target Files or Areas
- `scripts/shared/schema_fingerprint.py`
- `tests/shared/test_schema_fingerprint.py`

## Required Changes
- Classify by the virtual declaration, not by empty slots.
- Add failing tests first.

## Constraints
A deployed database with such an extra object would start being refused: check live stores before deploying.

## Acceptance Criteria
- An extra index, trigger, or `<table>_*` table next to a column-only canonical table is refused.

## Testing Expectations
`uv run pytest tests/shared tests/db tests/deploy tests/audit_store`.

## Documentation Impact
N/A: the documented behaviour already says this.

## Out of Scope
- DDL normalization.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Fail closed; do not weaken any existing refusal.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-232357
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `tests/shared/test_schema_fingerprint.py`
