## Goal

Carry out the frozen row 94 change on `tests/db/test_db_store_impl.py` (Modify): Remove the `MemoryDeleteStore` and legacy-table fixture assertions.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 94): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-007 (retired protocols, exceptions and package exports); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-06, AC-07, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 19 measured references.
- Verified at HEAD: the `MemoryDeleteStore` half of the frozen claim is already executed — the import and `TestSQLiteMemoryDeleteStore` were removed in the rows 34 and 35 cycles, whose companion test is this file. Ten retired references remained here: the `MemoryConsistencyError` import (`:20`) and its two `pytest.raises` sites (`:666`, `:703`), the retired `_INSERT_SQL` and `_UPSERT_SQL` names in the `sql_constants` import (`:23-30`), the `memories_vec` stand-in entry in `_VEC0_PLAIN_SUBSTITUTES` (`:433-435`), the legacy-statement case (`:564-578`), and the "legacy entries plus the canonical ones" wording in `_make_canonical_db` (`:499`). Retained: the canonical fixture helpers, `TestCanonicalShape`'s DDL-name case, `row_to_event`, `ResolutionState`, `EventType`, `RelationType`.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/db/test_db_store_impl.py`

### Procedure
- Remove the `MemoryDeleteStore` and legacy-table fixture assertions.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 19 measured references.
- Related Tests (frozen row 94): `tests/db/test_db_store_impl.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/db/test_db_store_impl.py` contains no reference to the retired names this row is responsible for, and AC-06, AC-07, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-164940 | 20261205-164940 |  the MemoryDeleteStore half was already executed at rows 34/35; the ten references left here were rewritten - MemoryConsistencyError import and its two pytest.raises sites re-pointed at MemoryStorageError (the module's write-failure type after row 31), the retired _INSERT_SQL/_UPSERT_SQL names dropped from the sql_constants import, the memories_vec stand-in entry removed, the legacy-statement case reduced to the canonical set (the cross-set assertion had no producer), and the _make_canonical_db wording corrected |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-164940 | 20261205-164940 |  no separate companion test - this file is its own companion (frozen row 94) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-164940 | 20261205-164940 | tests/db/test_db_store_impl.py 35 passed; tests/db is green. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-164940 | 20261205-164940 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables); REQ-007 (retired protocols, exceptions and package exports); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/db/test_db_store_impl.py`
