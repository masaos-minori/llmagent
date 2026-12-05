## Goal

Carry out the frozen row 29 change on `tests/agent/memory/test_memory_jsonl.py` (Delete): The test asserts JSONL write behavior during extraction, deletion and recovery.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 29): Delete. Requirement: REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-09, AC-10.

## Assumptions

- Verified at the current source: Step 3 consumer scan: amem001 Remove classification, 31 measured occurrences.
- Corrected at this cycle: the recorded 31 does not reproduce with the legacy-name count used here (87 occurrences); counting
  granularity differs, the Remove classification holds. All 27 cases exercise `JsonlMemoryStore` (deleted by row 22) or
  `JsonlFormatError` (removed by row 31), so no case could survive the cutover.
- Recorded at this cycle: the targeted run could not be executed as written, because the file was a collection error through
  the package import chain before deletion; the post-deletion package run confirms the retained tests only.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_memory_jsonl.py`

### Procedure
- The test asserts JSONL write behavior during extraction, deletion and recovery.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: amem001 Remove classification, 31 measured occurrences.
- Related Tests (frozen row 29): `tests/agent/memory/test_memory_jsonl.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_jsonl.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_memory_jsonl.py` contains no reference to the retired names this row is responsible for, and AC-09, AC-10 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-101633 | 20261205-101633 | Deleted with git rm; all 27 cases exercise JsonlMemoryStore or JsonlFormatError, removed by rows 22 and 31. |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-101633 | 20261205-101633 | No import, patch target or inventory entry names this file; the legacy-name count measured here is 87, not the recorded 31. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-101633 | 20261205-101633 | Targeted run could not be executed as written (collection error through the package import chain before deletion). Post-deletion package run: 925 passed, 10 collection errors, all owned by later rows. lint-imports: 10 kept, 0 broken. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-101633 | 20261205-101633 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-009 (test consistency with amem001's classification); REQ-010 (startup and shutdown without a JSONL directory)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_memory_jsonl.py`
