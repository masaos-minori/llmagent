## Goal

Carry out the frozen row 35 change on `scripts/agent/memory/models.py` (Modify): Remove `JsonlRecord` and `MemoryImportResult`.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 35): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-007 (retired protocols, exceptions and package exports). Acceptance criterion: AC-02, AC-07.

## Assumptions

- Verified at the current source: Step 3: `:101` and `:150` are the JSONL and import DTOs.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/models.py`

### Procedure
- Remove `JsonlRecord` and `MemoryImportResult`.
- Apply the change at `scripts/agent/memory/models.py:101`, `scripts/agent/memory/models.py:150`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:101` and `:150` are the JSONL and import DTOs, confirmed at those lines.
- Recorded at this cycle: the retained DTOs in this file (`EpisodicEvent`, `EpisodicHit`, `HistoryMessage`, `ConsistencyReport`,
  `MemoryMaintenanceResult`, `MemorySnippet`) are unchanged, including the importance-range check at `:81`, which belongs to
  `EpisodicEvent` and is a different owner from the check removed by doc 34.
- Recorded at this cycle: the companion plan row 55 has no procedure document of its own, so its work is executed in this cycle.
  The file already asserted the canonical shape in `TestEpisodicEventSchema`, including the frozen check, so replacing the retired-DTO
  examples with the canonical shape is a deletion here: the `MemoryEntry` import, the `_make_entry` helper and `TestMemoryEntrySchema`
  were removed. The remaining `pinned` and `jsonl` references in that file are the canonical-shape assertions that check the legacy
  fields are absent.
- Recorded at this cycle: the removed DTOs are still named by `scripts/agent/memory/services.py` (doc 46), `scripts/agent/memory/store.py`
  (doc 43) and the command rows 76 and its tests; the companion is a collection error through `agent.memory.__init__` -> `ingestion.py`
  (doc 38) until that row runs.
- Companion test coverage: `tests/agent/memory/test_memory_docs_examples.py`.

### Companion test files
- `tests/agent/memory/test_memory_docs_examples.py`
  - Procedure: Replace the retired-DTO examples with the canonical shape (frozen row 55, Modify).
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_memory_docs_examples.py -q`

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

- `scripts/agent/memory/models.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-07 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-104257 | 20261205-104257 | Removed JsonlRecord at :101 and MemoryImportResult at :150; the retained DTOs are unchanged. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-104257 | 20261205-104257 | Not closed by this row alone: services.py (doc 46), store.py (doc 43) and command row 76 still name the removed DTOs. Companion plan row 55 has no own document and was executed in this cycle by deleting the retired-DTO import, helper and TestMemoryEntrySchema; the canonical shape was already covered. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-104257 | 20261205-104257 | Validation run: 895 passed, 11 collection errors, all owned by later docs. Companion is a collection error through agent.memory.__init__ -> ingestion.py (doc 38). ruff format/check and mypy clean on both files. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-104257 | 20261205-104257 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-007 (retired protocols, exceptions and package exports)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/models.py`, `tests/agent/memory/test_memory_docs_examples.py`
