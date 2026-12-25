# Stop treating column-only tables as name-only in the schema gate

## Priority
Medium

## Summary
The database schema gate skips index, trigger, and foreign-key comparison for canonical tables that have only columns.

## Background
Found while verifying fptuple001.

## Problem
`schema_fingerprint._is_name_only` reads indexes, constraints, foreign keys, and triggers, not columns. A real table with none of those is classified as a virtual marker, so an extra index or trigger on it is accepted and live tables named `<table>_*` are dropped from the comparison as shadow tables. Column drift is still refused. Affected: `sessions` (session DB) and `store_meta`, `call_attempt_history` (dedup store). Reproduce: canonical `CREATE TABLE t(a TEXT);` accepts a live extra `t_extra` table and a trigger on `t`.

## Verification (2026-12-26): initially blocked

The claim holds: an extra index, trigger, or `t_extra` table next to a column-only canonical table is accepted today (three failing tests).

Verified fix, not committed: `_is_name_only()` returns `isinstance(entry.columns_or_definition, str)`, since only virtual entries carry a definition string. Entries and audit stamp bytes are unchanged. With it, `tests/shared tests/db tests/deploy tests/audit_store` passed (3587 tests).

Read-only check of copies of `/opt/llm/db`, with the current and the stricter gate:

| Database | Current gate | Stricter gate | First difference |
|---|---|---|---|
| `mcp_dedup.sqlite` | pass | pass | none |
| `rag.sqlite` | refuse | refuse | missing `chunks_vec` |
| `session.sqlite` (both vector modes) | refuse | refuse | missing `episodic_events` |
| `workflow.sqlite` | refuse | refuse | missing `tool_call_state` |
| `eventbus.sqlite` | refuse | refuse | missing `dlq_outbox` |
| `mdq.sqlite` | refuse | refuse | `chunks` columns |

Freshly created databases of these six kinds pass the stricter gate. `sessions` and `store_meta` have no extra index, trigger, or `<table>_*` table in the deployed files, so the change newly refuses none of them. No audit store database was found under `/opt/llm`.

Blocker: the owner condition is not to ship the stricter gate while any existing database would be refused. Unblock by recreating the stale databases, or by accepting that the change adds no new refusal.

Owner decision (2026-12-26): "ship it, since it adds no new refusals". This replaces the condition in the Blocker above.

Re-check on fresh read-only-intent copies of `/opt/llm/db` (both session vector modes): `mcp_dedup.sqlite` passes before and after; the other five are refused before and after with the same first difference. Fresh databases pass.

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
