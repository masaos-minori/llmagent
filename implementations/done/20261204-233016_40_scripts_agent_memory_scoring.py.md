## Goal

Carry out the frozen row 40 change on `scripts/agent/memory/scoring.py` (Modify): Remove the legacy importance and pin scoring.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 40): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-03, AC-04.

## Assumptions

- Verified at the current source: Step 3: `:11` imports the legacy DTO and `:51` scores a `MemoryEntry`.
- Corrected at this cycle: the row's "legacy importance and pin scoring" claim does not reproduce at HEAD; no importance or pin scoring
  remains in this file. The retired-shape code is `context_boost`, which has no consumer in `scripts/` or `tests/` and is the duplicate of
  the context factor computed inline in `score`.
- Verified at this cycle: `score`, `recency_boost`, the boost constants and `_QUERY_INTENT_PATTERN` are retained and unchanged, including
  the `project` argument, which the retained docstring records as having no canonical field.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/scoring.py`

### Procedure
- Remove the legacy importance and pin scoring.
- Apply the change at `scripts/agent/memory/scoring.py:11` (the import) and `scripts/agent/memory/scoring.py:50-58` (the helper whose
  parameter line is the `:51` citation).
- Remove the retired name without adding a replacement symbol, alias or re-export.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:11` imports the legacy DTO and `:51` scores a `MemoryEntry`.
- Related Tests (frozen row 40): `tests/agent/memory/test_memory_retriever.py`.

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

- `scripts/agent/memory/scoring.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-04 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-112559 | 20261205-112559 | Removed the MemoryEntry import at :11 and context_boost at :50-58; the plan importance-and-pin scoring claim does not reproduce at HEAD and context_boost had no consumer. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-112559 | 20261205-112559 | No import, patch target or inventory entry names this file. Companion test_memory_retriever.py is plan row 47 with its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-112559 | 20261205-112559 | Validation run: 902 passed, 10 collection errors, all owned by later docs. lint-imports: 10 kept, 0 broken. ruff format/check and mypy clean on this file. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-112559 | 20261205-112559 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/scoring.py`
