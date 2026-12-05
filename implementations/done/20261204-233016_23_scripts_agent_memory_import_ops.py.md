## Goal

Carry out the frozen row 23 change on `scripts/agent/memory/import_ops.py` (Delete): Remove `import_from_jsonl` and the JSONL import path.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 23): Delete. Requirement: REQ-002 (JSONL storage and its configuration key). Acceptance criterion: AC-02.

## Assumptions

- Verified at the current source: Step 2: enumerated legacy module; radon grade C at baseline, the largest legacy hit set in the package (42).
- Corrected at this cycle: the recorded 42 does not reproduce with the legacy-name count used here (40 occurrences: 20 jsonl,
  6 MemoryImportResult, 5 memories, 4 JsonlMemoryStore, 3 MemoryEntry, 2 pinned). The classification still holds: the module
  has one public function, `import_from_jsonl`, and no retained behavior, so whole-file deletion is the only possible change.
- Recorded at this cycle: step 2 is not closed by this row alone. References remain in `scripts/agent/memory/store.py:36`
  and `:324` (row 43), `scripts/agent/commands/memory_rebuild_ops.py:15` and `:215` (row 77),
  `registry/manifests/memory_api.yaml:156-159` (row 106), and the companion test `tests/agent/memory/test_import_ops.py`
  (row 28). `tools/test_taxonomy_baseline.txt:35` names the companion test and has no plan row; it is recorded as a plan gap
  in the failure log and must be re-checked when row 28 deletes that test file.

## Design decisions

- Module deletion without an alias or re-export: package exports shrink to the canonical names, so no compatibility shim is introduced for a deleted module.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/import_ops.py`

### Procedure
- Remove `import_from_jsonl` and the JSONL import path.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: enumerated legacy module; radon grade C at baseline, the largest legacy hit set in the package (42).
- Related Tests (frozen row 23): `tests/agent/memory/test_import_ops.py`.

## Compatibility considerations

Consumers that import a deleted submodule directly are rewired by other rows of this Plan, so no alias or re-export is added here.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/import_ops.py` contains no reference to the retired names this row is responsible for, and AC-02 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 20261205-100839 | 20261205-100839 | Deleted with git rm; no stub or re-export left. |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 20261205-100839 | 20261205-100839 | Not closed by this row alone: references remain in store.py (row 43), memory_rebuild_ops.py (row 77), registry/manifests/memory_api.yaml (row 106) and the companion test (row 28). tools/test_taxonomy_baseline.txt:35 names the companion test and has no plan row (plan gap). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-100839 | 20261205-100839 | Validation run: 965 passed, 13 collection errors, all owned by later rows. lint-imports: 10 contracts kept, 0 broken. Gates pass except the recorded amem009 manifest-drift boundary; check_test_taxonomy is clean at this point. Legacy-name count 40 measured, not the recorded 42. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-100839 | 20261205-100839 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/import_ops.py`
