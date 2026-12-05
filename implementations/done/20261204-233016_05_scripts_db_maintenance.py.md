## Goal

Carry out the frozen row 5 change on `scripts/db/maintenance.py` (Modify): Remove `prune_old_memories`, the legacy age-purge path.

## Scope
**Release unit**: single atomic cutover

Phase 2 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 5): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-007 (retired protocols, exceptions and package exports). Acceptance criterion: AC-04, AC-07.

## Assumptions

- Verified at the current source: Step 3 consumer scan: zero production callers — `scripts/db/maintenance.py:620` is defined but only `scripts/db/__init__.py:34` re-exports it and `tests/db/test_db_maintenance.py` imports it, so the deprecation rule in `rules/coding.md` is satisfied.
- Reproduced at HEAD: `scripts/db/maintenance.py:620` defines `prune_old_memories` and the only references are the `scripts/db/__init__.py:34` re-export and `tests/db/test_db_maintenance.py`.

## Design decisions

- The function is deleted rather than deprecated: `rules/coding.md` requires the zero-caller `rg` re-check before removal, and it reports no production caller.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/db/maintenance.py`

### Procedure
- Remove `prune_old_memories`, the legacy age-purge path.
- Apply the change at `scripts/db/maintenance.py:620`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: zero production callers — `scripts/db/maintenance.py:620` is defined but only `scripts/db/__init__.py:34` re-exports it and `tests/db/test_db_maintenance.py` imports it, so the deprecation rule in `rules/coding.md` is satisfied.
- Companion test coverage: `tests/db/test_db_maintenance.py`.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: Remove the `prune_old_memories` cases (frozen row 95, Modify).
  - Validation: `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`, plus `uv run pytest tests/db/test_db_maintenance.py -q`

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

- `scripts/db/maintenance.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-07 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical exports and protocols that stay in `scripts/db/`, and the gate read-back that modifies no file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-011353 | 20261205-011353 | Zero-caller `rg` re-check before deleting (rules/coding.md): `scripts/db/maintenance.py:620` defines `prune_old_memories`; the only references are `scripts/db/__init__.py:34` re-export (plan row 6) and `tests/db/test_db_maintenance.py` import, so no production caller. Function removed with the `SQLiteMemoryDeleteStore` import at :56; no replacement symbol. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-011353 | 20261205-011353 | Companion `tests/db/test_db_maintenance.py` (plan row 95, Modify): the `prune_old_memories` section header and `TestPruneOldMemories`, `TestPruneIdsSource`, the two MaintenanceMode prune tests, and `test_prune_installs_the_event_and_reports_stopped` removed, with the two imports; 112 lines removed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-011353 | 20261205-011353 | Changed files: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`. ruff format/check and mypy clean on this member file; bandit no findings. Companion run cannot pass yet: ImportError through `scripts/db/__init__.py:30` re-export - recorded red state attributable to plan row 6, which removes the retired exports. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-011353 | 20261205-011353 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-007 (retired protocols, exceptions and package exports)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`
