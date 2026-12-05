## Goal

Carry out the frozen row 37 change on `scripts/agent/memory/extract.py` (Modify): Remove the retired Semantic/Q&A references; at HEAD that is the docstring only.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 37): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs). Acceptance criterion: AC-03.

## Assumptions

- Verified at the current source: Step 3: amem003 replaced classification here, so no code path remains and the row is the docstring at `:9` only (the earlier `:102` citation does not reproduce).
- Verified at this cycle: `:9` held the stale sentence about the retired Semantic and Q&A paths and it was removed; no code path in
  this file names a retired symbol, so `extract_memories` keeps its name. The companion `tests/agent/memory/test_memory_extract.py`
  has no plan row of its own and no retired-name reference, so no test change was needed in this cycle.
- Corrected this cycle: the recorded `:102` does not reproduce; amem003 replaced classification here, so the row is the docstring at `:9` only and no code path is removed.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/extract.py`

### Procedure
- Remove the retired Semantic/Q&A references; at HEAD that is the docstring only.
- Apply the change at `scripts/agent/memory/extract.py:9` only (corrected at this cycle: `:102` is the log-shape pattern and names no retired symbol).
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: amem003 replaced classification here, so no code path remains and the row is the docstring at `:9` only (the earlier `:102` citation does not reproduce).
- Related Tests (frozen row 37): `tests/agent/memory/test_memory_extract.py`.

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

- `scripts/agent/memory/extract.py` contains no reference to the retired names this row is responsible for, and AC-03 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-104603 | 20261205-104603 | Removed the stale docstring sentence at :9; no code path in this file names a retired symbol. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-104603 | 20261205-104603 | No import, patch target or inventory entry names this file. Companion test_memory_extract.py has no plan row and no retired-name reference, so it needed no change. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-104603 | 20261205-104603 | Validation run: 895 passed, 11 collection errors, all owned by later docs; the companion is a collection error through the package import chain until doc 38 runs. ruff format/check and mypy clean. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-104603 | 20261205-104603 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/memory/extract.py`
