## Goal

Carry out the frozen row 99 change on `tests/db/test_recovery_drill.py` (Modify): Remove the `memories_vec` fixture assertion.

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 99): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-06, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 1 measured reference.
- Verified at HEAD: the measured reference is the `memories_vec` stand-in entry (`:53-55`), and the file also carries retired shape through the fixture, which the scan did not count — `_seed_healthy_session` (`:573-588`) inserted into `memories` and `memory_links`, and `test_session_orphaned_memory_link_fails_drill_with_integrity_ok` (`:657-668`) depended on those inserts. The session drill's report fields for that group stay at 0 because the groups are no longer collected (`scripts/db/session_consistency.py:222-225`), so the case could not fail the drill any more.
- Corrected this cycle: the fixture inserts are removed and the orphan case is re-pointed at the canonical relation group, which keeps the case's unique coverage (an orphan row that does not resolve to its parent is a finding, and the drill still fails while integrity holds) through `_check_canonical_relations` (`scripts/db/session_consistency.py:105-112`).

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/db/test_recovery_drill.py`

### Procedure
- Remove the `memories_vec` fixture assertion.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 1 measured reference.
- Related Tests (frozen row 99): `tests/db/test_recovery_drill.py`.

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

- `tests/db/test_recovery_drill.py` contains no reference to the retired names this row is responsible for, and AC-06, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-165845 | 20261205-165845 |  the memories_vec stand-in entry (:53-55) is removed. The scan counted only 1 reference but the fixture also carried retired shape: _seed_healthy_session inserted into memories and memory_links, and the orphan case asserted the drill failing through that group, which is no longer collected, so the case is re-pointed at the canonical relation group to keep the orphan-finding coverage |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-165845 | 20261205-165845 |  no separate companion test - this file is its own companion (frozen row 99) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-165845 | 20261205-165845 | tests/db/test_recovery_drill.py 21 passed. tests/db is green after the unplanned consumer tests/db/test_db_recovery.py (plan gap, recorded). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-165845 | 20261205-165845 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/db/test_recovery_drill.py`
