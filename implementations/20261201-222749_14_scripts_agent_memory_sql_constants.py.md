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
| 1 | Add the canonical event, FTS, Vector, and relation statement constants | Pending | — | — | Names follow `UNK-01`, `UNK-05` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
