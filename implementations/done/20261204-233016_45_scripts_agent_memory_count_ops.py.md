## Goal

Carry out the frozen row 45 change on `scripts/agent/memory/count_ops.py` (Modify): Remove `count_pinned`, `count_prunable` and the per-type legacy counters.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 45): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-04.

## Assumptions

- Verified at the current source: Step 3: `:24`, `:33`, `:61` count the retired shape; `scripts/agent/services/context_view.py:186` calls two of them.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/count_ops.py`

### Procedure
- Remove `count_pinned`, `count_prunable` and the per-type legacy counters (`count_by_type`, `count_by_source_type`, `count_vec`, `count_entries`) and the `_scalar_count`/`_scalar_count_on` helpers they used.
- Caller decision recorded for this row: nothing remains in the module after those removals, so the file is deleted with `git rm` as the enumerated legacy modules of rows 22-25 were; the frozen row's `Modify` classification does not reproduce at HEAD, where every function of the file counts a retired table.
- Corrected this cycle: the citation `scripts/agent/memory/count_ops.py:186` is not a line of this file; it belongs to `scripts/agent/services/context_view.py:186` (row 64), the caller that imports `count_by_type` and `count_entries` for the memory status line. The change points of this row are `:24`, `:33`, `:42`, `:51`, `:56`, `:61`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:24`, `:33`, `:61` count the retired shape; `scripts/agent/services/context_view.py:186` calls two of them.
- Related Tests (frozen row 45): `tests/agent/commands/test_agent_cmd_context.py`.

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

- `scripts/agent/memory/count_ops.py` contains no reference to the retired names this row is responsible for, and AC-04 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-121020 | 20261205-121020 | Caller decision: whole file removed with git rm (every function counted a retired table; helpers had no other user). Removed count_pinned, count_by_type, count_by_source_type, count_vec, count_entries, count_prunable, _scalar_count, _scalar_count_on. Citation corrected: the doc :186 belongs to scripts/agent/services/context_view.py:186 (row 64). |
| 2 | Add or update tests per Validation plan | Completed | 20261205-121020 | 20261205-121020 | Companion test test_agent_cmd_context.py is row 89 with its own procedure document and runs at that row sequence. Consumers services.py:69 (row 46) and context_view.py:186 (row 64) are function-level imports handled at their own rows; patch targets in rows 75 and 89 name the deleted module at test time. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-121020 | 20261205-121020 | Validation run unchanged (2 failed / 973 passed / 12 errors). check_mock_patch_targets and check_db_separation clean. detect_stale_references reports source_missing for this doc because it names its own deleted target (accepted handling: recorded in this row). unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-121020 | 20261205-121020 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/count_ops.py`
