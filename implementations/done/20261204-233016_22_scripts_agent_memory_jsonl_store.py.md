## Goal

Carry out the frozen row 22 change on `scripts/agent/memory/jsonl_store.py` (Delete): Remove `JsonlMemoryStore` and all JSONL writes.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 22): Delete. Requirement: REQ-002 (JSONL storage and its configuration key). Acceptance criterion: AC-02.

## Assumptions

- Verified at the current source: Step 2: the file is an enumerated legacy module; 33 legacy references.
- Recorded at this cycle: step 2 is not closed by this row alone. Eleven source references to the deleted module remain in
  files whose own rows are later in the implementation sequence: `import_ops.py` (row 23, Delete), `pin_ops.py` (row 24,
  Delete), `ingestion.py` (row 38), `services.py` (rows 41), `write_ops.py` (row 44), and the package exports in
  `__init__.py` (row 31). `registry/manifests/memory_api.yaml` names the file and is a plan row. No inventory entry names it:
  the inventory test was deleted by plan row 2. The step stays open until those rows complete; the release unit is a single
  atomic cutover, so the intermediate red state is expected.
- Cap exception recorded this cycle: `tests/agent/memory/test_jsonl_store.py` (row 27) and `tests/agent/memory/test_memory_jsonl.py` (row 29) each qualify as a companion under SKILL.md condition (2), but `tools/append_plan_work_items.py` allows at most one companion per document, so both are standalone documents and this document carries no companion.

## Design decisions

- Module deletion without an alias or re-export: package exports shrink to the canonical names, so no compatibility shim is introduced for a deleted module.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/jsonl_store.py`

### Procedure
- Remove `JsonlMemoryStore` and all JSONL writes.
- Delete the whole file with `git rm`; no stub module or re-export is left behind.

### Method
Whole-file removal; the package exports and the manifest entries that name this file are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2: the file is an enumerated legacy module; 33 legacy references.
- Related Tests (frozen row 22): `tests/agent/memory/test_jsonl_store.py`, `tests/agent/memory/test_memory_jsonl.py`.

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

- `scripts/agent/memory/jsonl_store.py` contains no reference to the retired names this row is responsible for, and AC-02 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the file named in Implementation > Target file | Completed | 2026-12-05 | 2026-12-05 | Deleted with git rm; no stub or re-export left. |
| 2 | Confirm no remaining import, patch target, manifest entry or inventory names the deleted file | Completed | 2026-12-05 | 20261205-100537 | Not closed by this row alone: 11 source references remain in rows later than this one (23, 24, 32, 38, 44, 46) plus registry/manifests/memory_api.yaml; the inventory test was already deleted by row 2. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-05 | 2026-12-05 | Validation run: 977 passed, 13 collection errors, all owned by later rows. lint-imports: 10 contracts kept, 0 broken. Gates pass except the recorded amem009 manifest-drift boundary. detect_stale_references reports the deleted target itself, expected for a Delete row. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-100537 | 20261205-100537 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/memory/jsonl_store.py`
