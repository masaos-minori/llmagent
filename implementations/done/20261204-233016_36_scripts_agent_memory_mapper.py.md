## Goal

Carry out the frozen row 36 change on `scripts/agent/memory/mapper.py` (Modify): Stop mapping rows to the legacy DTOs.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 36): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-012 (write success reported only from the SQLite commit). Acceptance criterion: AC-03, AC-12.

## Assumptions

- Verified at the current source: Step 3 consumer scan: shared row-to-`MemoryEntry` conversion used by the read path.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/mapper.py`

### Procedure
- Stop mapping rows to the legacy DTOs.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: shared row-to-`MemoryEntry` conversion used by the read path.
- Verified at this cycle: `row_to_entry` (`:173`) and `_stamp_entry` (`:24`) were the only legacy-DTO symbols; `row_to_event` and
  the shared helpers (`_floats_to_blob`, `_opt_str`, `_opt_str_default`, `_opt_str_or_none`, `_opt_int`, `_require`, `_parse_tags`,
  `_parse_importance`, `_parse_event_type`, `_parse_resolution_state`, `_parse_recurrence`) are retained.
- Recorded at this cycle: `_parse_memory_type` and `_parse_source_type` were called only from `row_to_entry`, so they were removed with
  it, and the `MemoryEntry`/`SourceType` and `MemoryType` imports and `dataclasses.replace` became unused and were removed. The module
  docstring named `MemoryEntry`, so it now names the canonical conversion.
- Recorded at this cycle: the companion plan row 52 (`tests/agent/memory/test_mapper.py`) has no procedure document of its own, so its
  work was executed here: `TestRowToEntry` (13 cases) was dropped, 8 canonical cases remain. The dropped cases were the only coverage of
  the error paths of `_parse_tags` and the optional-field type checks through the legacy mapping; the canonical path keeps the
  happy-path coverage and `test_canonical_shape_has_no_pinned_field`. Recorded as a coverage gap, not compensated by new tests.
- Companion test coverage: `tests/agent/memory/test_mapper.py`.

### Companion test files
- `tests/agent/memory/test_mapper.py`
  - Procedure: Drop the legacy-DTO mapping assertions (frozen row 52, Modify).
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_mapper.py -q`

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

- `scripts/agent/memory/mapper.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-12 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-104500 | 20261205-104500 | Removed row_to_entry and _stamp_entry; the helpers called only by row_to_entry were removed with it; row_to_event and the shared helpers retained. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-104500 | 20261205-104500 | Not closed by this row alone: store.py (doc 43), retriever.py (doc 42), write_ops.py (doc 44) and the command rows still name row_to_entry. Companion plan row 52 has no own document and ran in this cycle (13 legacy cases dropped, 8 canonical kept). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-104500 | 20261205-104500 | Validation run: 895 passed, 11 collection errors, all owned by later docs. lint-imports: 10 kept, 0 broken. ruff format/check and mypy clean on both files. Coverage gap recorded for the dropped error-path cases. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-104500 | 20261205-104500 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-012 (write success reported only from the SQLite commit)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/mapper.py`, `tests/agent/memory/test_mapper.py`
