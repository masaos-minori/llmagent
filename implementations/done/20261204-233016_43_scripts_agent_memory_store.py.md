## Goal

Carry out the frozen row 43 change on `scripts/agent/memory/store.py` (Modify): Remove the legacy read path and the Memory half of `rebuild_fts`.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 43): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-03, AC-06, AC-11.

## Assumptions

- Verified at the current source: Step 3: `:304` is the `rebuild_ops.rebuild_fts` call that amem001 recorded as `:239` (now the retired `pinned_count` docstring); 60 legacy references.
- Corrected this cycle: amem001 recorded `:239`, which now reads as the retired `pinned_count` docstring; the `rebuild_ops.rebuild_fts` call is at `:304`, inside `reindex` (`:292`) reached from `rebuild` (`:299`).

## Design decisions

- Only the Memory half of `rebuild_fts` is removed; the retained RAG half stays where it is, so the canonical FTS owners are not renamed or moved.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure
- Remove the legacy read path and the Memory half of `rebuild_fts`.
- Apply the change at `scripts/agent/memory/store.py:304`, `scripts/agent/memory/store.py:292` (the line numbers of the revision this procedure was written against).
- Caller decision recorded for this row: the whole retired shape is removed, so every accessor of that shape goes, not only the read path — `search_by_type`, `list_entries`, `get_by_id`, `count_vec`, `check_consistency`, `pinned_count`, `delete`, `pin`, `unpin`, `prune`, `reindex`, `rebuild`, `import_jsonl`, plus the `_maintenance_connection` and `_maintenance_outcome` helpers, `_MEMORY_COLUMNS` and the module `logger`. The delegations named by the frozen row are reached only through those helpers, so the Memory half of `rebuild_fts` is removed as the `reindex`/`rebuild` accessor: its producer `rebuild_ops` was deleted at member 4, and the retained RAG half stays in `scripts/rag/maintenance.py`.
- Kept as the canonical surface: `get_event`, `search_events`, the `embed_dim` accessor, `_EVENT_COLUMNS`. `ConsistencyReport` and `MemoryMaintenanceResult` stay as retained models with no producer in this file; `min_importance` and `embed_dim` have no consumer after this row (recorded as plan gaps).
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:304` is the `rebuild_ops.rebuild_fts` call that amem001 recorded as `:239` (now the retired `pinned_count` docstring); 60 legacy references.
- Companion test coverage: `tests/agent/memory/test_memory_store.py`.

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: Drop the legacy `memories*` fixtures (frozen row 48, Modify).
  - Executed inside this cycle (row 48 has no procedure document of its own): the file keeps only the canonical shape — the canonical schema fixture, the fake helper, the `embed_dim` accessor test and `TestCanonicalRead`. The tests that targeted the accessors removed by this row (`add`/`upsert`/`delete`, `search_by_type`, `list_entries`, the per-type counters, `pin`/`unpin`, `get_by_id`, the concurrency and maintenance-accessor groups) and the two legacy-shape assertions are dropped with them. `write_ops` coverage is row 44's companion test's responsibility.
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_memory_store.py -q`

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

- `scripts/agent/memory/store.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-06, AC-11 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-120246 | 20261205-120246 | Caller decision applied: all retired-shape accessors removed (search_by_type, list_entries, get_by_id, count_vec, check_consistency, pinned_count, delete, pin, unpin, prune, reindex, rebuild, import_jsonl, _maintenance_connection, _maintenance_outcome, _MEMORY_COLUMNS, logger); kept get_event, search_events, embed_dim, _EVENT_COLUMNS. The Memory half of rebuild_fts is removed as the reindex/rebuild accessor delegation (producer rebuild_ops deleted at member 4); the retained RAG half stays in scripts/rag/maintenance.py. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-120246 | 20261205-120246 | Row 48 executed inside this cycle: test reduced to the canonical shape (canonical schema fixture, fake helper, embed_dim test, TestCanonicalRead); legacy memories* fixtures and the tests for the removed accessors dropped. Red: write_ops (row 44) still imports the retired MemoryConsistencyError, so the module cannot import yet. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-120246 | 20261205-120246 | 920 passed, 13 errors (5 from this test file blocked by the row 44 import, 8 owned by later docs); lint-imports 10 kept/0 broken; ruff format/check and mypy clean on both files; gates pass except the recorded amem009 manifest-drift boundary. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-120246 | 20261205-120246 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/store.py`, `tests/agent/memory/test_memory_store.py`
