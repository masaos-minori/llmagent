# SQL Statements and Helpers for the Canonical Write and Read Paths

## Goal

Provide the SQL constants and helpers for the canonical event, required FTS, and optional Vector write and read
paths (`REQ-007`, save writes events and the required FTS state consistently; `REQ-009`, retrieval over the
canonical shape).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/sql_constants.py` changes: the canonical statement constants and the count helper.
- The statements are executed by `scripts/agent/memory/write_ops.py` and `scripts/agent/memory/store.py`, which
  are separate rows.

## Assumptions

- The canonical FTS and Vector table names are open (`UNK-05`); this document names them through the DDL row's
  declared names and does not fix a value.
- `sql_constants.py` is not a legacy-token owner in the fence inventory, so the canonical statements must name the
  canonical relation table, not `memory_links`.
- The exact column set follows `UNK-01`.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, and the FTS5 default `unicode61` tokenizer.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- New constants are added beside the existing ones so the legacy write path continues to run until the amem008
  cutover.
- The single-source rule for the shape stays: the table names come from `scripts/db/schema_sql.py`, and this module
  does not re-declare a shape.

## Alternatives considered

- Rewrite `_INSERT_SQL` and `_UPSERT_SQL` in place for the canonical columns: rejected, the legacy store read and
  maintenance path uses them until the cutover, and a rewrite would change behavior the Plan assigns to amem008.

## Implementation
### Target file
`scripts/agent/memory/sql_constants.py`

### Procedure

- Add the canonical event insert and upsert constants, the required-FTS insert constant, and the optional Vector
  insert constant.
- Add the relation-insert constant for the canonical relation table with the event type, resolution state,
  importance, and provenance columns.
- Keep `_count_fts` resolving against the required FTS entry, and keep the existing constants unchanged.
- Step 3b note (2026-12-02): the procedure does not name the new constants. The names used are
  `_EPISODIC_INSERT_SQL` (new), `_EPISODIC_UPSERT_SQL` (new), `_EPISODIC_FTS_INSERT_SQL` (new),
  `_EPISODIC_VEC_INSERT_SQL` (new), and `_RELATION_INSERT_SQL` (new), following the module's existing
  private-constant style. The upsert updates the same field groups the existing upsert updates, so the identity
  columns are not overwritten.
- Step 3b note (2026-12-02): the relation statement carries the decided minimal set only. The event type,
  resolution state, importance, and provenance columns named by the Procedure belong to `episodic_events` and are
  read from there by the consistency row, so they are not inserted through the relation statement.
- Step 3b note (2026-12-02): `_count_fts` is left pointing at the entry it resolves against today. `check_consistency`
  in the store row is unchanged, so switching only the helper would report a count from the canonical FTS beside the
  legacy row count. The fallback behavior, not the table name, is what the consistency row depends on. The reading is
  left open for the consistency row (seq 24).

### Method

- Keep the module's constant-plus-helper shape: no query building here, which stays in `fts_query.py`.
- FTS-only events must survive an embedding failure, so the Vector constant is used only when the caller has an
  embedding; the FTS constant is always part of the save.

### Details

- `_count_fts` already falls back from the `MATCH '*'` predicate to a plain `COUNT`, which is the behavior the
  consistency row depends on; no new error class is introduced.
- `MemoryConsistencyError` is raised from `scripts/agent/memory/exceptions.py`, which is read-only evidence for this
  row.

### Companion test files
N/A: no companion for this row; the store-shape test row (seq 30,
tests/db/test_db_store_impl.py) has its own document.
## Compatibility considerations

- The DDL row and this row must agree on names before the deploy gate runs, since the gate compares the persisted
  shape against the DDL.

## Security considerations

- N/A: no trust-boundary change; statements are parameterized as they are today.

## Rollback considerations

- N/A: revert the commit; the added constants are not referenced until the write-path rows land.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py`
- `uv run python tools/check_db_separation.py`
- Expected: the canonical statements resolve against the canonical tables; the inventory matches.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The canonical event, FTS, Vector, and relation statements exist and are used by the write and read rows, and the
  legacy constants are unchanged.

## Out of Scope

- Executing the statements (`write_ops.py`, `store.py`), the query builder (`fts_query.py`), and the table names
  (`UNK-05`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical event, FTS, Vector, and relation statement constants | Completed | — | 20261202-095433 | Files: scripts/agent/memory/sql_constants.py; five canonical constants added beside the legacy ones, relation statement per the decided minimal set |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/db-separation/module-size/docstrings pass except the allowed red state at ingestion.py:95 until seq 17; targeted tests 38 passed; full-suite run deferred to the end-of-unit run. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (sql_constants.py 100%). |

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
- **Requirement ID**: `REQ-007` (save writes events and the required FTS state consistently), `REQ-009` (retrieval over the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/sql_constants.py`
