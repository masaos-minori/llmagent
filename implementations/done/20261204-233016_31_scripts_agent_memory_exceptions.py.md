## Goal

Carry out the frozen row 31 change on `scripts/agent/memory/exceptions.py` (Modify): Remove the obsolete exceptions that belong only to the retired surface.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 31): Modify. Requirement: REQ-007 (retired protocols, exceptions and package exports). Acceptance criterion: AC-07.

## Assumptions

- Verified at the current source: Step 3: `UnknownMemoryTypeError`, `JsonlFormatError` and `MemoryConsistencyError` are named in the module; the embedding and extraction exceptions are retained.
- Verified at this cycle: the three names were present at `:13`, `:25` and `:29`; the retained exceptions
  (`MemorySchemaError`, `MemoryStorageError`, `EmbeddingTransportError`, `EmbeddingProtocolError`, `ExtractionError`,
  `InjectionValidationError`) are unchanged.
- Recorded at this cycle: the companion `tests/agent/commands/test_memory_consistency.py` (plan row 85, no procedure document of
  its own) is deleted in this cycle. `UnknownMemoryTypeError` had no remaining source consumer; `JsonlFormatError` and
  `MemoryConsistencyError` are still named by files whose rows are later in the sequence: `scripts/agent/memory/__init__.py:26-29`
  (row 32), `ingestion.py` (row 38), `sql_constants.py` (row 41), `store.py` (row 43), `write_ops.py` (row 44),
  `scripts/agent/commands/memory_rebuild_ops.py` (row 77), and `registry/manifests/memory_api.yaml` (row 106).
- Corrected at this cycle: the plan records `tests/agent/commands/test_command_modules_import.py` as `not affected`, and that holds for
  the final state, but the file fails during the cutover because the command modules still import the removed names until rows 73-77 run.

## Design decisions

- Module deletion without an alias or re-export: package exports shrink to the canonical names, so no compatibility shim is introduced for a deleted module.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/exceptions.py`

### Procedure
- Remove the obsolete exceptions that belong only to the retired surface.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `UnknownMemoryTypeError`, `JsonlFormatError` and `MemoryConsistencyError` are named in the module; the embedding and extraction exceptions are retained.
- Companion test coverage: `tests/agent/commands/test_memory_consistency.py`.

### Companion test files
- `tests/agent/commands/test_memory_consistency.py`
  - Procedure: The test targets the retired consistency path through `MemoryConsistencyError` (frozen row 85, Delete).
  - Validation: `uv run pytest tests/agent/commands` (the companion is deleted, so the run confirms the retained tests only)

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

- `scripts/agent/memory/exceptions.py` contains no reference to the retired names this row is responsible for, and AC-07 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-101959 | 20261205-101959 | Removed the three retired classes; the retained embedding and extraction exceptions are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-101959 | 20261205-101959 | Not closed by this row alone: the names are still imported by files owned by later rows (32, 38, 41, 43, 44, 77) and by registry/manifests/memory_api.yaml (row 106). Companion row 85 was deleted in this cycle. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-101959 | 20261205-101959 | tests/agent/commands: 51 failed, 284 passed, 11 collection errors, all attributable to later rows (ImportError of the removed names from rows 32, 38, 41, 43, 44, 77, and assertions owned by test rows 86, 87, 90, 91). ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-101959 | 20261205-101959 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-007 (retired protocols, exceptions and package exports)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/exceptions.py`, `tests/agent/commands/test_memory_consistency.py`
