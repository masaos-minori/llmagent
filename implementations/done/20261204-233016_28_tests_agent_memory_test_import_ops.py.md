## Goal

Carry out the frozen row 28 change on `tests/agent/memory/test_import_ops.py` (Delete): The test targets legacy-only modules.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 28): Delete. Requirement: REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Remove classification, 33 measured occurrences.
- Corrected at this cycle: the recorded 33 does not reproduce with the legacy-name count used here (61 occurrences); counting
  granularity differs, the Remove classification holds. All 13 cases exercise `import_from_jsonl`, whose module plan row 23 deleted,
  so no case could survive the cutover.
- Recorded at this cycle: the row 23 failure log entry flagged `tools/test_taxonomy_baseline.txt:35`, which lists this file. After
  the deletion `uv run python tools/check_test_taxonomy.py` reports no findings, so the baseline entry for a deleted test file is
  not a gate violation and no plan row is needed for the baseline.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_import_ops.py`

### Procedure
- The test targets legacy-only modules.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Remove classification, 33 measured occurrences.
- Related Tests (frozen row 28): `tests/agent/memory/test_import_ops.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_import_ops.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_import_ops.py` contains no reference to the retired names this row is responsible for, and AC-09 holds.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-101548 | 20261205-101548 | Deleted with git rm; all 13 cases exercise import_from_jsonl, whose module plan row 23 deleted. |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-101548 | 20261205-101548 | No import, patch target or inventory entry names this file. tools/test_taxonomy_baseline.txt:35 lists it and the taxonomy gate is clean after deletion, so no plan row is needed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-101548 | 20261205-101548 | Targeted run could not be executed as written (the file was a collection error before deletion). Post-deletion package run: 925 passed, 11 collection errors, all owned by later rows. lint-imports: 10 kept, 0 broken. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-101548 | 20261205-101548 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_import_ops.py`
