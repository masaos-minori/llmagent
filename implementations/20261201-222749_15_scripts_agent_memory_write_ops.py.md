# Canonical Event Save, FTS Write, and Relation Write

## Goal

Save canonical events through the write path with the required FTS entry, the optional Vector entry, the
relation write for near-duplicate, resolution, and verification-evidence links, and accurate reporting when a
relation write fails (`REQ-007`, `REQ-008`).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/write_ops.py` changes: the canonical save branch, the relation write, and the
  failure reporting.
- The statements it executes are declared by `scripts/agent/memory/sql_constants.py`; the DTO they bind is the
  `scripts/agent/memory/models.py` row; dedup and recurrence decisions are the `scripts/agent/memory/ingestion.py`
  row.

## Assumptions

- `write_ops.py` is a recorded legacy-token owner in the fence inventory, so its existing `memory_links` write
  stays and the fence test passes without modification.
- The canonical relation table name follows `UNK-05` through the DDL row; this document does not fix a name.
- FTS is required and Vector is optional, so an embedding failure must not invalidate the saved event.
- No manual-write or CRUD API is exposed here: the public entry points stay the ones the store and the pipeline
  call.

## Design decisions

- The canonical save is added as a new branch beside `add` and `upsert`, so the legacy entry write continues to
  run until the amem008 cutover.
- Validation happens before the write: DTO, enum value, embedding type, dimension, and finite values are checked
  by the DTO and `scripts/db/store_protocols.py`, and this row only refuses a row whose values failed those checks.
- A relation-write failure is reported as its own outcome rather than folded into the event-save outcome, so the
  event can be saved while the link is not.

## Alternatives considered

- Write the event and the relation in one statement: rejected, the relation is optional by `REQ-008` and a link
  failure must not roll back the event.
- Reuse `upsert` for canonical events: rejected, `upsert` writes the legacy columns and postconditions, and the
  canonical shape has no `pinned` column.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`

### Procedure

- Add `save_event` (new): write the canonical event row, the required FTS entry, and the optional Vector entry
  from the canonical DTO.
- Add `write_relation` (new) for the near-duplicate, resolution-to-failure, and verification-evidence relation
  kinds the enums row declares.
- Add the recurrence increment for the same failure on the canonical event row.
- Keep `_build_row_params`, `_write_fts`, `_write_vec`, `add`, `upsert`, `delete`, and the maintenance helpers
  unchanged.

### Method

- Follow the existing helper shape so the canonical branch composes the same FTS and Vector writes through the new
  constants; the transaction boundary stays the `SQLiteHelper` call the module already uses.

### Details

- FTS-only events survive an embedding failure: the Vector write is skipped when the caller has no embedding, and
  the event stays saved.
- A relation-write failure raises with the relation kind and the pair that failed, so the caller can report the
  failure without inspecting the database.
- The existing postcondition check stays on the legacy path; the canonical branch asserts its own postcondition on
  the canonical tables.

### Companion test files
N/A: no companion for this row; the store-shape test row (seq 30,
tests/db/test_db_store_impl.py) has its own document.
## Compatibility considerations

- `write_ops.py` and `sql_constants.py` must agree on the canonical table names before the deploy gate runs.
- The maintenance entry points re-exported by `scripts/db/__init__.py` keep resolving to the canonical tables
  through `scripts/db/session_consistency.py`, so no alias is added here.

## Security considerations

- Content that carries secrets or personal data is refused before this row writes it, and the length rule that
  keeps full logs and full code out of persisted content is enforced on the DTO.

## Rollback considerations

- Revert the commit; the canonical branch is additive, so the legacy write path returns unchanged.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py`
- `uv run pytest tests/agent/memory/test_memory_layer.py`
- Expected: the event, FTS, Vector, and relation writes are consistent; an embedding failure keeps the FTS-only
  event; a relation failure is reported as a relation failure.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- Canonical events, the required FTS entry, the optional Vector entry, and the canonical relations are written
  consistently, and a relation-write failure is reported accurately.

## Out of Scope

- Dedup and near-duplicate decisions (`ingestion.py`), statement text (`sql_constants.py`), and removal of the
  legacy `memory_links` write (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `save_event` (new) and `write_relation` (new) over the canonical tables | Pending | — | — | Table names follow `UNK-05` |
| 2 | Add the relation-write failure reporting and the recurrence increment | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-007` (save writes events and the required FTS state consistently), `REQ-008` (relations, recurrence, and accurate relation-write failure reporting)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/write_ops.py`
