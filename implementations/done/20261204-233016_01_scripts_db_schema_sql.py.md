## Goal

Carry out the frozen row 1 change on `scripts/db/schema_sql.py` (Modify): Remove the four legacy Session DDL items, the `semantic` CHECK alternative and `pinned`.

## Scope
**Release unit**: DDL fence commit

Phase 1 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 1): Modify. Requirement: REQ-006 (the four legacy Memory tables). Acceptance criterion: AC-06.

## Assumptions

- Verified at the current source: Step 2: `memories`, `memories_fts`, `memory_links`, `memories_vec` are still declared; `:102` is the `semantic` alternative, `:115` is `pinned`; the comment at `:83` names `/memory`.
- The post-freeze overlap check reports `scripts/db/schema_sql.py` as shared with `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`, judged compatible: that row is `Verify only` and changes no DDL item while this row removes the four legacy tables.
- The cutover gate is a prerequisite, not a permission: INV-20 is `Not verified` and INV-21, INV-22 (Agent half) are `Partial`, so the caller-rewiring rows of this Plan are in scope and the gate is satisfied by the implementation cycle.
- UNK-02: an existing Session DB that still declares the four tables will not match the post-cutover shape fingerprint; the operator archive-and-recreate action is not this Plan's decision.

## Design decisions

- Deletion only: the retired DDL items are dropped from the canonical shape rather than re-declared on the `episodic_*` tables, because no in-place migration is added (the Session DB policy stays archive-and-recreate).

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/db/schema_sql.py`

### Procedure
- Remove the four legacy Session DDL items, the `semantic` CHECK alternative and `pinned`.
- Apply the change at `scripts/db/schema_sql.py:102`, `scripts/db/schema_sql.py:115`, `scripts/db/schema_sql.py:83`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: `memories`, `memories_fts`, `memory_links`, `memories_vec` are still declared; `:102` is the `semantic` alternative, `:115` is `pinned`; the comment at `:83` names `/memory`.
- Companion test coverage: `tests/db/test_create_schema.py`.

### Companion test files
- `tests/db/test_create_schema.py`
  - Procedure: Assert the canonical shape without the four legacy tables (frozen row 96, Modify).
  - Validation: `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`, plus `uv run pytest tests/db/test_create_schema.py -q`

## Compatibility considerations

The DDL removal moves the shape fingerprint, so an existing Session DB that still declares the four tables is refused by `assert_matches`; the operator action is recorded as UNK-02.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

Revert the fence commit as a unit; the shape fingerprint change also requires the operator's Session DB to be restored, which is why the unit is atomic.

## Validation plan

- `uv run pytest tests/db/test_create_schema.py tests/db/test_schema_validation_per_database.py`, `uv run python tools/check_db_separation.py`, `uv run python tools/check_evidence_freshness.py check`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/db/schema_sql.py` contains no reference to the retired names this row is responsible for, and AC-06 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The operator archive-and-recreate hand-off (UNK-02) and the generated documentation block owned by amem009.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-005111 | 20261205-005111 | Verified at source before edit: `_SESSION_SCHEMA_TEMPLATE` declared `memories` (CHECK `semantic` at :102, `pinned` at :115), `memories_fts`, `memory_links`, `memories_vec`; comment at :83 named `/memory`. All four items removed; canonical `episodic_*` shape retained; message-level `pinned` (`scripts/shared/types.py:27`) is not the legacy one and stays. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-005111 | 20261205-005111 | Companion `tests/db/test_create_schema.py` (plan row 96): fixture renamed to `_SESSION_SCHEMA_BASE_NO_VEC0`, the legacy `memories`/`memories_fts`/`memory_links` fixture blocks deleted, `test_session_schema_has_new_memory_tables` deleted, `_SESSION_VEC0_TABLES` reduced to `episodic_events_vec`, gate test renamed `test_session_base_only_shape_is_refused_unchanged`, DEFAULT-column loop no longer iterates `memories`. 73 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-005111 | 20261205-010813 | Changed files: `scripts/db/schema_sql.py`, `tests/db/test_create_schema.py`. Companion run 73 passed. Recorded red states (release unit, attributed to later members): `tests/db/test_schema_validation_per_database.py::TestFourDrifts::test_missing_check[session]` pins the removed `semantic` CHECK, replaced by plan row 97; `tools/check_db_separation.py` exit 1, inventory cleared by plan row 8. Static gates clean on this member files (ruff format/check, mypy, bandit). Awaiting end-of-unit full suite and diff-cover. End-of-unit run for this unit (20261205, `-n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`): 78 failed, 17226 passed, 4 skipped, 32 collection errors; every failure and collection error is attributed to members of the single atomic cutover unit that have not run yet, none to this member. `diff-cover coverage.xml --compare-branch=master --fail-under=90` = 100% over the 6 executable changed lines. `compare_test_baseline.py` reports 0 known failures, so this run is not a baselined pass and the unit is not validated as a whole; the caller decided to commit unit 1 without pushing. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-005111 | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/db/schema_sql.py`, `tests/db/test_create_schema.py`
