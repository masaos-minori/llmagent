## Goal

Carry out the frozen row 4 change on `scripts/db/store_impl.py` (Modify): Remove `SQLiteMemoryDeleteStore` and its `pinned` usage.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 4): Modify. Requirement: REQ-007 (retired protocols, exceptions and package exports); REQ-012 (write success reported only from the SQLite commit). Acceptance criterion: AC-07, AC-12.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:188`, `:198`, `:225` carry the legacy `pinned` write and the `memories*` delete.

## Design decisions

- Deletion-first: the retired protocol and its implementation are removed instead of being re-pointed at a canonical store protocol, since the zero-caller `rg` re-check confirms no production caller.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/db/store_impl.py`

### Procedure
- Remove `SQLiteMemoryDeleteStore` and its `pinned` usage.
- Apply the change at `scripts/db/store_impl.py:188`, `scripts/db/store_impl.py:198`, `scripts/db/store_impl.py:225`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:188`, `:198`, `:225` carry the legacy `pinned` write and the `memories*` delete.
- Related Tests (frozen row 4): `tests/db/test_db_store_impl.py`.

## Compatibility considerations

Import-linter reports no contract naming `agent.memory`, so a package deletion cannot break a declared boundary; the `db must not import from agent, mcp_servers, or rag` contract still holds after the protocol removal.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/db/store_impl.py` contains no reference to the retired names this row is responsible for, and AC-07, AC-12 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical exports and protocols that stay in `scripts/db/`, and the gate read-back that modifies no file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-011204 | 20261205-011204 | Verified at source: `SQLiteMemoryDeleteStore` class at `scripts/db/store_impl.py:170`, its `pinned = 0` guards at :188 and :225, the `memories`/`memories_fts`/`memories_vec`/`memory_links` delete loop at :198-213. Class removed, with the `MemoryDeleteResult` import and the docstring class line. No replacement symbol. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-011204 | 20261205-011204 | Companion `tests/db/test_db_store_impl.py`: the `TestSQLiteMemoryDeleteStore`, `TestMemoryDeleteStoreRealSqlite` and `TestMemoryDeleteStoreRetentionValidation` classes and the `_RaceDeleteDB` helper removed (119 lines), import and module docstring updated; the retained `begin_immediate` helper kept for the canonical write-path tests and renamed `_RealTransactionDB` because the store it named is gone. Unused imports removed by ruff. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-011204 | 20261205-011204 | Changed files: `scripts/db/store_impl.py`, `tests/db/test_db_store_impl.py`. ruff format/check clean. Companion run cannot pass yet: ImportError via `scripts/db/maintenance.py:56` - recorded red state attributable to plan row 5, which removes `prune_old_memories`. Also red: `tests/db/test_db_maintenance.py` patches the removed class (plan row 5), `scripts/agent/memory/store.py:34` and `scripts/db/__init__.py:63` import it (rows 43, 6). Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-011204 | 20261205-011204 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-007 (retired protocols, exceptions and package exports); REQ-012 (write success reported only from the SQLite commit)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/store_impl.py`
