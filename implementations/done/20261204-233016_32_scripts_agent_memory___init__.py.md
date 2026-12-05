## Goal

Carry out the frozen row 32 change on `scripts/agent/memory/__init__.py` (Modify): Remove the package exports of the deleted and retired symbols.

## Scope
**Release unit**: single atomic cutover

Phase 4 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 32): Modify. Requirement: REQ-007 (retired protocols, exceptions and package exports). Acceptance criterion: AC-07.

## Assumptions

- Verified at the current source: Step 3: 18 legacy references, including `MemoryType` and `SourceType` exports.
- Corrected at this cycle: the recorded 18 does not reproduce with the legacy-name count used here (34 occurrences); counting
  granularity differs, the Modify classification holds.
- Caller decision at this cycle (2026-12-05): remove the exports of every retired name in this file; `SourceType` stays, because the
  plan retains its definition (rows 33 and 34) even though the row's evidence counts its export as a legacy reference. The contradiction
  between this row's evidence and rows 33 and 34 is recorded here rather than resolved by removing a retained symbol.
- Removed at this cycle: `MemoryType`, `JsonlMemoryStore`, `JsonlFormatError`, `MemoryConsistencyError`, `UnknownMemoryTypeError`,
  `MemoryEntry`, `MemoryHit`, `MemoryQuery`, `row_to_entry`, `_stamp_entry`, and the docstring bullets for the deleted `jsonl_store`
  module and for the retired names. `_floats_to_blob` is retained because the mapper row keeps it as a shared utility.
- Recorded at this cycle: `import agent.memory` is currently red through `agent.memory.mapper` -> `MemoryConsistencyError`, removed by
  row 31; the mapper row (36) closes it.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`scripts/agent/memory/__init__.py`

### Procedure
- Remove the package exports of the deleted and retired symbols.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: 18 legacy references, including `MemoryType` and `SourceType` exports.
- Related Tests (frozen row 32): `tests/agent/memory/test_memory_types.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/__init__.py` contains no reference to the retired names this row is responsible for, and AC-07 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The canonical episodic modules that remain in `scripts/agent/memory/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-103313 | 20261205-103313 | Removed the retired exports per caller decision; SourceType retained because its definition is retained by rows 33 and 51. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-103313 | 20261205-103313 | No import, patch target or inventory entry outside this row names the removed exports; the package import is red through the mapper row (36), which still imports a removed exception. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-103313 | 20261205-103313 | Validation run: 925 passed, 10 collection errors, all owned by later rows. lint-imports: 10 kept, 0 broken. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Legacy-name count measured here is 34, not the recorded 18. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-103313 | 20261205-103313 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/memory/__init__.py`
