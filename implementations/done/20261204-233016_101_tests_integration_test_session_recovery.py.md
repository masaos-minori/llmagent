## Goal

Carry out the frozen row 101 change on `tests/integration/test_session_recovery.py` (Modify): Remove the orphan-relation and backup fixtures built on `memory_links`; this run is also the gate evidence that no recovery path depends on Memory JSONL (`REQ-001`).

## Scope
**Release unit**: single atomic cutover

Phase 8 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 101): Modify. Requirement: REQ-001 (cutover gate evidence); REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-01, AC-06, AC-09, AC-11.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Rewrite classification, 3 measured references.
- Verified at HEAD: the 3 counted references are inside the fixture, which carries 7 retired lines (`:234-258`). The fixture had no consumer at HEAD — no case in this file calls it — so there was no assertion left to rewrite: deleting the fixture is the whole row. REQ-001 gate evidence: the file contains no JSONL reference, so no recovery path here depends on the Memory JSONL archive. The retained fixtures (`_make_orphaned_message_db`, the partial-schema helper) and the canonical-data backup/restore cases are unchanged. 9 passed.
- The cutover gate is a prerequisite, not a permission: INV-20 is `Not verified` and INV-21, INV-22 (Agent half) are `Partial`, so the caller-rewiring rows of this Plan are in scope and the gate is satisfied by the implementation cycle.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/integration/test_session_recovery.py`

### Procedure
- Remove the orphan-relation and backup fixtures built on `memory_links`; this run is also the gate evidence that no recovery path depends on Memory JSONL (`REQ-001`).
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Rewrite classification, 3 measured references.
- Related Tests (frozen row 101): `tests/integration/test_session_recovery.py`.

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

- `tests/integration/test_session_recovery.py` contains no reference to the retired names this row is responsible for, and AC-01, AC-06, AC-09, AC-11 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The Retain-classified tests listed in the plan's Tests section and the generated documentation block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-170309 | 20261205-170309 |  the 3 scanned references sit in one fixture (:234-258, 7 retired lines) that had no consumer at HEAD, so the fixture is deleted and no assertion rewrite was needed. REQ-001 gate evidence: no JSONL reference remains in the file |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-170309 | 20261205-170309 |  no separate companion test - this file is its own companion (frozen row 101) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-170309 | 20261205-170309 | tests/integration/test_session_recovery.py 9 passed. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-170309 | 20261205-170309 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-001 (cutover gate evidence); REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/integration/test_session_recovery.py`
