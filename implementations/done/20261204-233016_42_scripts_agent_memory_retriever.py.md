## Goal

Carry out the frozen row 42 change on `scripts/agent/memory/retriever.py` (Modify): Remove the `FROM memories` read path.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 42): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables). Acceptance criterion: AC-03, AC-06.

## Assumptions

- Verified at the current source: Step 2 deviation: `scripts/agent/memory/retriever.py:332` still reads `FROM memories`.
- Verified at this cycle: the retired DTO is also the retrieval entry shape at `:100` (`FtsRetriever.search`), `:255` (`HybridRetriever.search`)
  and `:318` (`top_semantic` return type), so this row's removal reaches those signatures, not only the `FROM memories` statement.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`

### Procedure
- Remove the `FROM memories` read path.
- Apply the change at `scripts/agent/memory/retriever.py:332` (the `FROM memories` statement inside `top_semantic`, `:311-340`).
- Per the caller decision recorded at row 39, the retired `MemoryQuery` is replaced by explicit arguments rather than a new shape, so the two
  `search` signatures take `query: str`, `limit: int`, `project`, `repo`, `branch` and `session_id`. `limit` keeps the DTO's default of 10, and
  `session_id` stays optional because the current-session exclusion clause is this file's own rule.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2 deviation: `scripts/agent/memory/retriever.py:332` still reads `FROM memories`.
- Related Tests (frozen row 42): `tests/agent/memory/test_memory_retriever.py`.
- Applied at this cycle: removed `top_semantic`, the `MemoryEntry`/`MemoryQuery` import at `:29` and `row_to_entry` from the mapper import at `:25`;
  the two `search` signatures were rewritten to explicit arguments; `HybridRetriever.search` passes `None` for the KNN memory type, because the
  retired enum has no canonical field to resolve to. No replacement symbol was added.
- Recorded at this cycle: `VectorRetriever.knn_search` keeps its `memory_type` parameter, which the plan does not classify as a retired name and
  which the retained canonical-path test asserts is not applied as a filter; its caller in `scripts/agent/memory/ingestion.py` passes `None`, so
  this row passes `None` rather than removing the parameter, which would reach outside the row.
- Recorded at this cycle (plan gap for row 47): the DTO's `__post_init__` checks (`query` non-empty, `limit >= 1`) leave no owner after this row,
  because the retrieval entry shape no longer validates them. The injection layer keeps its own empty-query check; row 47's test that asserts the
  memory type does not filter must read the KNN call directly, since `search` no longer carries a memory type.
- Recorded at this cycle: `test_memory_docs_examples.py` collects and passes in the directory run but errors when run as a single file through
  `db.maintenance.prune_old_memories`, removed by member 4; the import-order cause was not investigated and is outside this row.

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

- `scripts/agent/memory/retriever.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-06 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-113556 | 20261205-113556 | Removed top_semantic (FROM memories) plus the retired DTO import and row_to_entry; the two search signatures take explicit arguments per the caller decision recorded at row 39. Plan gap recorded: the DTO post_init validation has no owner after this row. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-113556 | 20261205-113556 | No import, patch target or inventory entry names this file. Companion test_memory_retriever.py is plan row 47 with its own procedure document; callers memory_data_ops.py (row 76) and test files are their own rows. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-113556 | 20261205-113556 | Validation run: 919 passed, 9 collection errors, all owned by later docs. lint-imports: 10 kept, 0 broken. ruff format/check and mypy clean on this file; row 39 call-arg red state closed. Gates pass except the recorded amem009 manifest-drift boundary. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-113556 | 20261205-113556 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-006 (the four legacy Memory tables)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/retriever.py`
