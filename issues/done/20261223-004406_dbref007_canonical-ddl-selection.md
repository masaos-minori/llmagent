# Select each domain's canonical DDL in one place

## Priority
Low

## Summary
The choice of builder and arguments for a domain's canonical DDL is repeated in several modules.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed, with additions.

- One more rag site: `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py` builds the rag DDL to read table names. The workflow-only sites (`agent/services/workflow_schema.py`, `deploy/setup_services.sh`) take no parameter and need no change.
- The workflow `commit()` does nothing: `executescript` runs the DDL in autocommit (the only `BEGIN` words are trigger bodies), and `SQLiteHelper.commit` is gated only inside an open transaction. No test asserts it.
- Many tests patch `db.create_schema.build_*_schema_sql`; those patch targets change with this issue.

## Problem
`Explicit in code`: `create_schema.create_rag_schema` / `create_session_schema` / `create_workflow_schema`, `recovery_drill._canonical_ddl`, `session_consistency`, `rag_consistency_queries` and the heredoc in `deploy/init_db.sh` each call `build_*_schema_sql` with `get_embedding_dims()` and the vector flag. The three `create_*` functions are otherwise the same open, drift check and execute sequence, and only the workflow one calls `commit()`.

## Reason for Change
A new DDL parameter must be added at every site or the fingerprint gates disagree.

## Implementation Intent
Add one `canonical_ddl(domain, vector_enabled=...)` function next to the builders, use it everywhere, and share the create sequence.

## Target Files or Areas
- `scripts/db/schema_sql.py`
- `scripts/db/create_schema.py`
- `scripts/db/recovery_drill.py`
- `scripts/db/session_consistency.py`
- `scripts/db/rag_consistency_queries.py`
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`
- `deploy/init_db.sh`
- `tests/db/`

## Required Changes
- Add the selector function.
- Replace the per-site selection.
- Factor the three create functions.
- Repoint the `db.create_schema.build_*_schema_sql` test patches.
- Drop the workflow-only `commit()` when the sequence is shared.

## Constraints
- The generated DDL text is unchanged, so fingerprints do not move.
- The public `create_*` functions keep their names.

## Acceptance Criteria
- One function maps a domain to its DDL.
- Fingerprint and schema tests pass unchanged.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/db`. Also run `uv run python tools/check_db_separation.py`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Schema changes.

## Dependencies
- `issues/20261223-004405_dbref006_drill-reuse-logical-verification.md` and `issues/20261223-004403_dbref004_private-helper-cross-imports.md` also edit `recovery_drill.py`; do not run in parallel.

## Unresolved Questions
N/A: the `commit()` question is answered in Background

## AI Implementation Instruction
Do not alter any DDL string.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004406
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/db/create_schema.py`, `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py`, `scripts/db/rag_consistency_queries.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`, `deploy/init_db.sh`, `tests/db/`
