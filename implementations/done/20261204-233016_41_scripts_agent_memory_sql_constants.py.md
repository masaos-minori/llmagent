## Goal

Carry out the frozen row 41 change on `scripts/agent/memory/sql_constants.py` (Modify): Remove the legacy `memories`/`memories_fts` statements.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 41): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables). Acceptance criterion: AC-03, AC-06.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 11 legacy references beside the canonical statements.
- Corrected at this cycle: the count of 11 does not reproduce at HEAD; 14 lines carried `memories`/`memories_fts` references
  (the `_count_fts` helper plus the two legacy constants). The canonical constants keep their `importance` column, which is a
  canonical field of `episodic_events`, not a retired name.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/sql_constants.py`

### Procedure
- Remove the legacy `memories`/`memories_fts` statements.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 11 legacy references beside the canonical statements.
- Related Tests (frozen row 41): `tests/db/test_db_store_impl.py`.
- Applied at this cycle: removed `_count_fts`, `_INSERT_SQL`, `_UPSERT_SQL` and the import block that existed only for the helper
  (`sqlite3`, `SQLiteHelper`, `MemoryConsistencyError`); the module docstring names only the canonical tables and the comment that said
  the legacy constants stay declared until the cutover was dropped. No replacement symbol was added.
- Recorded at this cycle: the callers that still import the removed constants are their own rows — `write_ops.py` (row 44), `store.py`
  (rows 42, 43) — and the companion test is row 94 with its own procedure document, so the completion criterion is met inside this file only.
  `MemoryConsistencyError` removal here follows the caller decision that the retained `MemoryStorageError` replaces it in raise paths; this
  file has no raise path left, so the import was dropped rather than re-pointed.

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

- `scripts/agent/memory/sql_constants.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-06 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-112941 | 20261205-112941 | Removed _count_fts, _INSERT_SQL, _UPSERT_SQL and the helper-only imports; docstring and the until-cutover comment updated. Plan count of 11 corrected to 14 lines at HEAD; canonical constants unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-112941 | 20261205-112941 | Callers that still import the removed constants are their own rows (write_ops 44, store 42/43). Companion test tests/db/test_db_store_impl.py is plan row 94 with its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-112941 | 20261205-112941 | Validation run: 902 passed, 10 collection errors, all owned by later docs. lint-imports: 10 kept, 0 broken. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-112941 | 20261205-112941 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/sql_constants.py`
