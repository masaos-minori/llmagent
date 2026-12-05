## Goal

Carry out the frozen row 100 change on `tests/integration/test_session_sqlite.py` (Modify): Remove the legacy-table assertions from the integration fixtures.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 100): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-06, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 8 measured references.
- Corrected this cycle: the count does not reproduce at HEAD — 19 lines carried retired references. They are the file docstring (`:6-7`), the session-schema fixture and its comments (`:39-52`), the TC-B04 insert and count (`:152-172`, `:182`), and the whole TC-B07 case plus its `json` import (`:13`, `:236-314`). The fixture's name named the retired memory store, so this row renames it to the schema it builds.
- Verified at HEAD: TC-B07's subject is the retired JSONL memory archive (`scripts/agent/memory/jsonl_store.py`, row 24), so the case has no producer and is removed rather than rewritten; its unique coverage does not survive on the canonical group because the behavior being documented was import-time replay of deletes, which no longer exists. TC-B04 keeps its coverage (concurrent WAL writers through real connections) by writing to the canonical `episodic_events` row. The stale docstring claim that the tests patch `SQLiteHelper._db_path` is corrected: every case here uses direct `sqlite3` connections on the temp DB.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/integration/test_session_sqlite.py`

### Procedure
- Remove the legacy-table assertions from the integration fixtures.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 8 measured references.
- Related Tests (frozen row 100): `tests/integration/test_session_sqlite.py`.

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

- `tests/integration/test_session_sqlite.py` contains no reference to the retired names this row is responsible for, and AC-06, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-170142 | 20261205-170142 |  19 lines carried retired references, not 8. The docstring (:6-7) claim that the tests patch SQLiteHelper._db_path was already stale at HEAD and is corrected; the fixture comment names the retired memories_vec; TC-B04 is re-pointed at the canonical episodic_events row; TC-B07 is removed because its subject is the retired JSONL memory archive (row 24) and import-time delete replay has no producer |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-170142 | 20261205-170142 |  no separate companion test - this file is its own companion (frozen row 100) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-170142 | 20261205-170142 | tests/integration/test_session_sqlite.py 7 passed (1 case removed). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-170142 | 20261205-170142 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/integration/test_session_sqlite.py`
