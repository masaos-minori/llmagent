## Goal

Carry out the frozen row 97 change on `tests/db/test_schema_validation_per_database.py` (Modify): Replace the pinned `CHECK(memory_type IN ('semantic','episodic'))` snippet.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 97): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-03, AC-06, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, the drift matrix for the session database.
- Verified at HEAD: `:242` reproduces and it is the only retired reference in the file. The pinned snippet cannot simply be deleted, because `_mutate_missing_check` (`:296-301`) asserts the domain's `check_snippet` is present in the canonical DDL, so the session row needs a substitute; it is re-pointed at `CHECK (recurrence >= 1)` from the canonical `episodic_events` definition. The trailing comma is dropped: the retired snippet ended with one because it was on its own line, while this CHECK is inline in a column definition and keeping the comma produced invalid SQL (`sqlite3.OperationalError: near "importance"`). The canonical event-type CHECK already has its own case (`test_canonical_event_type_check_drift_refused`, `:428-434`), so the substitute is a different constraint.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/db/test_schema_validation_per_database.py`

### Procedure
- Replace the pinned `CHECK(memory_type IN ('semantic','episodic'))` snippet.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, the drift matrix for the session database.
- Related Tests (frozen row 97): `tests/db/test_schema_validation_per_database.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/db/test_schema_validation_per_database.py -q`.
- `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/db/test_schema_validation_per_database.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-06, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-165251 | 20261205-165251 |  the session domain's check_snippet is re-pointed from CHECK(memory_type IN ('semantic','episodic')) to CHECK (recurrence >= 1) on the canonical event row, without the trailing comma (the retired snippet was its own line; this CHECK is inline, and keeping the comma made the mutant invalid SQL). It is a rewrite, not a deletion, because _mutate_missing_check requires the snippet to exist in the canonical DDL. This is the file's only retired reference |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-165251 | 20261205-165251 |  no separate companion test - this file is its own companion (frozen row 97) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-165251 | 20261205-165251 | tests/db/test_schema_validation_per_database.py 38 passed. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-165251 | 20261205-165251 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/db/test_schema_validation_per_database.py`
