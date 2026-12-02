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
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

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

- Add `get_event` (new) and `search_events` (new) that read the canonical event tables and return the canonical DTO
  through `row_to_event` (new).
  - Verification result (2026-12-02, user decision): the return shape is `list[EpisodicEvent]`, not `EpisodicHit`.
    `EpisodicHit` carries a `score`, and the score is owned by the scoring row (seq 20) and the retrieval row
    (seq 21); `row_to_event` returns the DTO. The store selects rows, it does not rank them.
- Keep the FTS and Vector state consistent on the maintenance path: the rebuild operation keeps the old index until
  the replacement completes.
  - Verification result (2026-12-02, user decision): "recreates embeddings for the canonical rows" cannot be
    implemented here. Embeddings are not stored in the event table (`rebuild_ops.py`'s own contract), so no rebuild
    path can regenerate them, and the Plan's architecture analysis records `rebuild_ops.py` as kept, not extended.
    The maintenance path stays unchanged, and the companion test locks that a rebuild run does not remove canonical
    rows and the canonical read still resolves.
- Keep `_MEMORY_COLUMNS`, `search_by_type`, `list_entries`, `count_vec`, `check_consistency`, `get_by_id`,
  `pinned_count`, `delete`, `pin`, `unpin`, `prune`, `reindex`, `rebuild`, and `import_jsonl` unchanged.

### Method

- Follow the existing connection handling: `_maintenance_connection` stays the single connection path, so the
  canonical read does not open a second connection style.

### Details

- The canonical read applies the hard repository and branch filters and excludes the current session, which is the
  retrieval row's responsibility; this row only returns the rows the filters select.
  - Step 3b note (2026-12-02): the store receives the filter values from the caller and matches each provided value
    exactly, so no permissive empty-value fallback exists in this read path; the clause definitions and the ranking
    stay in the retrieval row.
- `check_consistency` keeps delegating to `scripts/db/session_consistency.py`, so the canonical validation lives in
  one place.
- Embedding dimension is read from the store's `embed_dim`, which is what keeps the optional Vector entry
  consistent with the loaded configuration.

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: add the canonical event, FTS, and Vector fixtures and assert the canonical read returns the canonical
    DTO.
    - Step 3b deviation (2026-12-02): the fixtures are extended, not rebuilt. The legacy fixture schema stays,
      because this row keeps the legacy read path unchanged and the existing assertions in the same file continue to
      run against it, so both shapes coexist in the fixture.
    - Step 3b note (2026-12-02): the canonical Vector table is a plain stand-in table here, as `memories_vec` is in
      this file; `vec0` is not loadable in the test connection, which is the same reason the DB test rows define
      stand-ins.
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
| 1 | Add `get_event` (new) and `search_events` (new) over the canonical tables | Completed | — | 20261202-102129 | Files: scripts/agent/memory/store.py; get_event and search_events added, returning the canonical DTO through row_to_event per the decided shape (no score in the store read path) |
| 2 | Keep the rebuild path consistent for canonical rows and the old index | Completed | — | 20261202-102129 | Files: scripts/agent/memory/store.py; maintenance accessors unchanged as recorded; the embedding-recreation claim is unimplementable, so the rebuild path keeps its existing measured legacy-index contract |
| 3 | Add the canonical-shape fixtures to the companion store test | Completed | — | 20261202-102129 | Files: tests/agent/memory/test_memory_store.py; canonical fixtures added beside the legacy fixture schema and 7 canonical-read assertions (DTO, hard filters, current-session exclusion, legacy shape, rebuild leaves canonical rows) |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-144104 | 20261202-144104 | ruff/mypy/lint-imports/bandit/module-size/test-taxonomy/docstrings/db-separation/reference-table pass except the allowed red state at ingestion.py:95 until seq 17. Targeted run 78 passed (store 68, fence inventory 10); impact-selected run 99 passed with the 9 test_memory_layer failures attributable to seq 17 and the pre-existing tests/tools/test_inprocess_checks.py failure. Full-suite run deferred to the end-of-unit run. End-of-unit run (release unit B): 35 failed / 17296 passed, all failures attributable to seq 47 plus the docs size ceiling re-accepted at 40860; diff-cover 90% (store.py 92.6%). |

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
