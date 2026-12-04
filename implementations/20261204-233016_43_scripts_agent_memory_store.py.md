## Goal

Carry out the frozen row 43 change on `scripts/agent/memory/store.py` (Modify): Remove the legacy read path and the Memory half of `rebuild_fts`.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 43): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged). Acceptance criterion: AC-03, AC-06, AC-11.

## Assumptions

- Verified at the current source: Step 3: `:304` is the `rebuild_ops.rebuild_fts` call that amem001 recorded as `:239` (now the retired `pinned_count` docstring); 60 legacy references.
- Corrected this cycle: amem001 recorded `:239`, which now reads as the retired `pinned_count` docstring; the `rebuild_ops.rebuild_fts` call is at `:304`, inside `reindex` (`:292`) reached from `rebuild` (`:299`).

## Design decisions

- Only the Memory half of `rebuild_fts` is removed; the retained RAG half stays where it is, so the canonical FTS owners are not renamed or moved.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure
- Remove the legacy read path and the Memory half of `rebuild_fts`.
- Apply the change at `scripts/agent/memory/store.py:304`, `scripts/agent/memory/store.py:292`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:304` is the `rebuild_ops.rebuild_fts` call that amem001 recorded as `:239` (now the retired `pinned_count` docstring); 60 legacy references.
- Companion test coverage: `tests/agent/memory/test_memory_store.py`.

### Companion test files
- `tests/agent/memory/test_memory_store.py`
  - Procedure: Drop the legacy `memories*` fixtures (frozen row 48, Modify).
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_memory_store.py -q`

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

- `scripts/agent/memory/store.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-06, AC-11 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — |  |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables); REQ-011 (retained utilities unchanged)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/store.py`, `tests/agent/memory/test_memory_store.py`
