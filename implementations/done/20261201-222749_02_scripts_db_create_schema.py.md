# Apply the Canonical Session Schema Through the Existing Entry Point

## Goal

Apply the canonical Session DDL from the existing session-schema entry point and keep the
existing-drift refusal that implements archive-and-recreate for an old Session DB (`REQ-002`,
archive and recreate rather than migrate).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/db/create_schema.py` changes. The DDL text is a separate row
  (`scripts/db/schema_sql.py`); the archive behavior is `scripts/db/rotation.py`.
- No import of legacy rows or JSONL is added here.

## Assumptions

- The canonical DDL is additive, so a persisted Session DB that matches only the legacy shape no
  longer matches the fingerprint derived from the DDL and is refused. That refusal is the designed
  behavior, not a failure to handle (`rules/persisted-schema-change.md`).
- `scripts/shared/schema_fingerprint.py` is read-only evidence: `assert_matches` is the mechanism that
  accepts or refuses a persisted database, and it needs no change because the fingerprint is derived
  from the DDL.
- The canonical table names and column set stay open (`UNK-01`, `UNK-05`); this row adds no concrete
  name of its own, it only applies whatever `build_session_schema_sql` declares.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, and the FTS5 default `unicode61` tokenizer.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- `_refuse_existing_drift` stays the only handling of an existing shape; no `ALTER TABLE` or
  rebuild-in-place path is introduced.
- The session entry point keeps reading the DDL from a single source, so the shape decision is not
  duplicated between the schema builder and the executor.

## Alternatives considered

- Add an in-place migration branch that converts an old Session DB: rejected, the Issue's Constraints
  forbid it and the fingerprint comparison refuses the old shape before any statement runs.
- Apply the canonical DDL from a new module-level function: rejected, `create_schema()` is the single
  entry point the deploy gate and the tests already call.

## Implementation
### Target file
`scripts/db/create_schema.py`

### Procedure
- Keep `create_session_schema` calling `build_session_schema_sql(dims)` and keep the open-then-execute
  order: `_refuse_existing_drift` first, then `_execute_schema_ddl`.
- Do not add any statement that reads existing Memory rows or a JSONL file.
- Keep the drift refusal scoped to the session domain, so a canonical DDL change is reported as a
  refusal on the live database rather than as a repair.

### Method
- No new function is needed: the change is the DDL text this entry point applies, plus keeping the
  refusal branch intact when the DDL grows.
- The error label and the log line stay in the existing form so the deploy gate output does not move.

### Details
- `get_embedding_dims()` is called before the DDL is built, which is what keeps the optional Vector
  entry consistent with the loaded dimension; no change to that order.
- `scripts/db/__init__.py` re-exports the maintenance entry points, so the memory maintenance path must
  keep resolving to the canonical tables through `scripts/db/session_consistency.py`, not through a
  new alias added here.

### Companion test files
N/A: no companion for this row; the schema test row (seq 28, tests/db/test_create_schema.py) has
its own document.
## Compatibility considerations

- This row and `scripts/db/schema_sql.py` must land together: the gate and the deploy pre-deploy check
  read the DDL, so a DDL-only commit fails them until the inventories land.
- No public signature changes, so callers of `create_schema` are unaffected.

## Security considerations

- No trust-boundary change. The refusal branch is fail-closed: it reports drift and performs no write,
  which is what keeps an old database from being rewritten.

## Rollback considerations

- Revert the commit; no persisted database is touched by this row, so no data rollback is needed.

## Validation plan

- `uv run pytest tests/db/test_create_schema.py`
- Expected: an old shape is refused and archived, not migrated; the canonical shape is created.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- A persisted Session DB that does not match the canonical DDL is refused by the session entry point,
  and the canonical tables are created from the DDL source.
- No code path in this file converts or imports persisted Memory data.

## Out of Scope

- Archiving the database and its sidecars (`scripts/db/rotation.py`).
- Retention policy (amem005), documentation of the shape (amem009), and the final validation gate (amem010).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Keep the drift refusal intact for the canonical DDL | Completed | 20261202-073824 | 20261202-073824 | no edit needed: claims verified against source (create_session_schema calls build_session_schema_sql(dims), _refuse_existing_drift before _execute_schema_ddl, no Memory-row or JSONL read) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-073824 | 20261202-073824 | tests/db/test_create_schema.py 65 passed; completion criterion verified on live source: an old-shape DB is refused naming missing table 'episodic_events' with the archive-and-recreate guidance; full suite deferred to end of release unit |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (archive-and-recreate and refusal of existing drift)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/create_schema.py`
