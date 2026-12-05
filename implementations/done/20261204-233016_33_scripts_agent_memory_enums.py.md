## Goal

Carry out the frozen row 33 change on `scripts/agent/memory/enums.py` (Modify): Remove `MemoryType` after amem003's canonical enums exist.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 33): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs). Acceptance criterion: AC-03.

## Assumptions

- Verified at the current source: Step 3: amem003 states this file keeps the legacy values until the amem008 cutover.
- Verified at this cycle: `MemoryType` was the only enum removed (at `:12`); the retained enums (`RetrievalMode`, `EventType`,
  `ResolutionState`, `RelationType`, `ExtractionDecision`, `DedupAction`, `DedupPolicy`) are unchanged.
- Corrected at this cycle: the Design decisions line says `SourceType` is retained here, but `SourceType` is defined in
  `scripts/agent/memory/types.py`, not in this file; the retained enums in this file are `DedupAction` and `DedupPolicy`.
  The caller decision at row 32 keeps the `SourceType` export, which matches this statement.
- Recorded at this cycle: four source files still import the removed enum and are owned by later rows (row 34 `types.py`,
  row 36 `mapper.py`, row 38 `ingestion.py` and row 39 `injection.py`), so the companion `tests/agent/memory/test_memory_extract.py`
  is a collection error until row 34 runs; it has no reference to `MemoryType` itself, so the plan's `not affected` note for
  `scripts/agent/memory/extract.py` is unchanged.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- No enum member is re-declared here: amem003's canonical enum values are the replacement, so this row only drops the legacy members.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/enums.py`

### Procedure
- Remove `MemoryType` after amem003's canonical enums exist.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: amem003 states this file keeps the legacy values until the amem008 cutover.
- Related Tests (frozen row 33): `tests/agent/memory/test_memory_extract.py`.

## Compatibility considerations

The retained RAG half of `rebuild_fts` and the message-level `pinned` flag are outside this row, so the change must not rename or move them.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/enums.py` contains no reference to the retired names this row is responsible for, and AC-03 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-103452 | 20261205-103452 | Removed MemoryType at :12; the retained enums are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-103452 | 20261205-103452 | Not closed by this row alone: types.py (row 51), mapper.py (row 36), ingestion.py (row 38) and injection.py (row 39) still import the removed enum. SourceType is not defined in this file. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-103452 | 20261205-103452 | Validation run: 792 passed, 15 collection errors (up from 10), all attributable to later rows. Companion test_memory_extract.py is a collection error through agent.memory.types until row 51. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-103452 | 20261205-103452 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/enums.py`
