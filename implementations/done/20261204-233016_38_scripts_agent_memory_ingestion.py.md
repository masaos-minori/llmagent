## Goal

Carry out the frozen row 38 change on `scripts/agent/memory/ingestion.py` (Modify): Remove JSONL persistence and the Semantic write path.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 38): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-003 (Semantic Memory classification and the retired DTOs). Acceptance criterion: AC-02, AC-03.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 33 legacy references, including `write_semantic`.
- Verified at this cycle: the retired-name occurrences measure 49 with the counting used here; the difference is counting basis, not a
  missing reference.
- Recorded at this cycle (caller decision): `write_episodic` was reachable only through the retired shape (`_build_manual_entry` returned
  the retired `MemoryEntry` and `_persist_entry` wrote JSONL), so the whole manual-write group is removed here: `write_semantic`,
  `write_episodic`, `_build_manual_entry`, `_persist_entry`, `_persist_entry_with_dedup`, `_persist_entry_with_embedding`,
  `_should_skip_dedup`, `_get_dedup_threshold`, `_has_near_duplicate`, `_link_duplicates` (the `memory_links` INSERT), and the `jsonl`
  constructor parameter and `self._jsonl`. Only the canonical path remains: `on_session_stop`, `_persist_event_with_dedup`,
  `_persist_event_with_embedding`, `_find_exact_hash_duplicate`, `_canonical_dedup_threshold`, `_canonical_neighbor_ids`,
  `_link_canonical_duplicates`, `_fetch_embed_result_tracked`, `_fetch_embed_result`.
- Recorded at this cycle (caller decision applied to rows 38, 41, 43, 44, 77): the retired `MemoryConsistencyError` reference in the
  canonical relation write is re-pointed at the retained write-failure type `MemoryStorageError`, which exists in
  `scripts/agent/memory/exceptions.py` and had no consumer before this row. No new exception type is introduced.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
- Remove JSONL persistence and the Semantic write path.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 33 legacy references, including `write_semantic`.
- Verified at this cycle: the `DedupAction` and `DedupPolicy` imports, `DEDUP_THRESHOLDS`, `RelationType`, `ExtractionPolicy`,
  `EpisodicEvent`, `HistoryMessage`, `HybridRetriever`, `MemoryStore`, `MemoryStorageError` and the canonical `write_ops` functions are
  retained; `SourceType` became unused here with the retired DTO lookup and was removed from the import.
- Recorded at this cycle: `sqlite3`, `uuid`, `SQLiteHelper` and `now_iso` became unused with the deleted helpers and were removed.
  The `write_ops` second import block (`upsert as write_upsert`) existed only for the retired write path and was removed.
- Recorded at this cycle: the module docstring named JSONL persistence and the retired entry shape, and
  `_persist_event_with_embedding`'s docstring said "with no JSONL write"; both now describe the canonical path only. The
  `_link_canonical_duplicates` docstring names `MemoryStorageError`.
- Recorded at this cycle: the caller-side construction (`scripts/agent/factory.py`, `JsonlMemoryStore` build and the `jsonl=` argument) is
  row 57, and the companion `tests/agent/memory/test_memory_layer.py` (75 measured references, 11 `jsonl=` fixture uses and 3
  `MemoryConsistencyError` assertions) is row 49, so neither is changed in this cycle.
- Related Tests (frozen row 38): `tests/agent/memory/test_memory_layer.py`.

## Compatibility considerations

The retained RAG half of `rebuild_fts` and the message-level `pinned` flag are outside this row, so the change must not rename or move them.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/ingestion.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-03 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-105817 | 20261205-105817 | Removed the JSONL persistence and Semantic write paths and the manual-write group per caller decision (write_semantic, write_episodic, _build_manual_entry, _persist_entry*, _should_skip_dedup, _get_dedup_threshold, _has_near_duplicate, _link_duplicates, the jsonl constructor parameter); canonical path retained. MemoryConsistencyError replaced by the retained MemoryStorageError. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-105817 | 20261205-105817 | Not closed by this row alone: the companion tests/agent/memory/test_memory_layer.py is row 49 and remains a collection error; scripts/agent/factory.py (row 57) still builds JsonlMemoryStore and passes jsonl=; tests/integration/test_rag_llm_integration.py is row 103. MemoryType/JsonlMemoryStore/MemoryEntry imports in this file were the last package-level consumers of the deleted jsonl_store module, so the import chain to row 49 and 47 is closed here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-105817 | 20261205-105817 | Validation run: 902 passed, 10 collection errors, all owned by later docs. lint-imports: 10 kept, 0 broken. check_module_size OK. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-105817 | 20261205-105817 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-003 (Semantic Memory classification and the retired DTOs)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/ingestion.py`
