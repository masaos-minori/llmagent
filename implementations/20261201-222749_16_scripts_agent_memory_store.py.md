# Read Canonical Events and Maintain FTS and Vector State

## Goal

Make the store read path return the canonical event DTO and keep the FTS and Vector state consistent through
the maintenance accessors it owns (`REQ-007`, `REQ-011`).

## Scope
**Release unit**: Extraction and persistence paths

- Only `scripts/agent/memory/store.py` changes: the canonical read path and the maintenance accessors.
- The row-to-DTO conversion is the `scripts/agent/memory/mapper.py` row; the consistency checks are the
  `scripts/db/session_consistency.py` row.

## Assumptions

- `store.py` is a recorded legacy-token owner in the fence inventory, so its existing legacy read path stays and
  the fence test passes without modification.
- The canonical table names follow `UNK-05` through the DDL row; `_MEMORY_COLUMNS` is not reinterpreted as the
  canonical column set.
- The canonical read path returns the canonical DTO through the mapper, so the legacy `MemoryEntry` shape stays
  for the legacy read path until the amem008 cutover.

## Design decisions

- A canonical read function is added beside the existing ones rather than re-pointing `search_by_type`, so the
  legacy callers and the docs-examples assertions continue to resolve.
- The store stays the single owner of the Memory maintenance write path: `pin`, `unpin`, `prune`, `reindex`, and
  `rebuild` keep the same ownership, and no maintenance write is moved to another module.
- The legacy JSONL import entry point stays declared here, because retirement is the amem008 cutover.

## Alternatives considered

- Move the maintenance accessors to `scripts/db/rotation.py`: rejected, the rebuild operation must keep the old
  index until the replacement completes, which is the store's current transaction shape.
- Return the canonical DTO from `get_by_id`: rejected, that entry point is asserted against the legacy field set by
  `tests/agent/memory/test_memory_docs_examples.py`.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure

- Add `get_event` (new) and `search_events` (new) that read the canonical event tables and return
  `EpisodicHit` (new) through `row_to_event` (new).
- Keep the FTS and Vector state consistent on the maintenance path: the rebuild operation recreates embeddings for
  the canonical rows and keeps the old index until the replacement completes.
- Keep `_MEMORY_COLUMNS`, `search_by_type`, `list_entries`, `count_vec`, `check_consistency`, `get_by_id`,
  `pinned_count`, `delete`, `pin`, `unpin`, `prune`, `reindex`, `rebuild`, and `import_jsonl` unchanged.

### Method

- Follow the existing connection handling: `_maintenance_connection` stays the single connection path, so the
  canonical read does not open a second connection style.

### Details

- The canonical read applies the hard repository and branch filters and excludes the current session, which is the
  retrieval row's responsibility; this row only returns the rows the filters select.
- `check_consistency` keeps delegating to `scripts/db/session_consistency.py`, so the canonical validation lives in
  one place.
- Embedding dimension is read from the store's `embed_dim`, which is what keeps the optional Vector entry
  consistent with the loaded configuration.

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: rebuild the fixtures on the canonical event, FTS, and Vector shape and assert the canonical read
    returns the canonical DTO.
  - Validation: `uv run pytest tests/agent/memory/test_memory_store.py`, which asserts the canonical read path and
    the maintenance accessors against the canonical shape.

## Compatibility considerations

- `scripts/db/__init__.py` re-exports the maintenance entry points, so the maintenance path must keep resolving
  through the same module path.
- `scripts/agent/memory/__init__.py` re-exports `JsonlMemoryStore` and `MemoryStore`, so this row adds no new
  public export until the cutover.

## Security considerations

- No trust-boundary change: the store reads persisted rows and applies the filters the retrieval row defines.

## Rollback considerations

- Revert the commit; the canonical read functions are additive.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_store.py`
- `uv run pytest tests/db/test_session_consistency.py`
- Expected: the canonical read returns the canonical DTO, and the FTS and Vector state remains consistent after a
  rebuild.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The store reads the canonical event tables through the canonical DTO and keeps the FTS and Vector state
  consistent, while the legacy accessors stay unchanged.

## Out of Scope

- Row-to-DTO conversion (`mapper.py`), consistency validation (`session_consistency.py`), and the legacy JSONL
  retirement (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `get_event` (new) and `search_events` (new) over the canonical tables | Pending | — | — | Table names follow `UNK-05` |
| 2 | Keep the rebuild path consistent for canonical rows and the old index | Pending | — | — | |
| 3 | Add the canonical-shape fixtures to the companion store test | Pending | — | — | |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-007` (save writes events and the required FTS state consistently), `REQ-011` (consistency validation of canonical rows)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/memory/store.py`, `tests/agent/memory/test_memory_store.py`
