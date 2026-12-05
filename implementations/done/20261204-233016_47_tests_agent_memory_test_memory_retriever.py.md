## Goal

Carry out the frozen row 47 change on `tests/agent/memory/test_memory_retriever.py` (Modify): Drop the legacy-shape assertions and the semantic-group cases.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 47): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-03, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 63 measured legacy references.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_memory_retriever.py`

### Procedure
- Drop the legacy-shape assertions and the semantic-group cases: `TestTopSemantic` (10 cases), `TestSessionStartPinnedInjection` (the semantic group; its `on_session_start` owner was deleted at row 39), `TestBranchBoundary` (the three `top_semantic` branch cases) and `test_caller_memory_type_does_not_filter_the_canonical_path` (the retired DTO field; the retained `knn_search` `memory_type` parameter's behavior-lock is in `tests/agent/memory/test_memory_vec_session.py`).
- Drop the `_insert_legacy` fixture helper: the DDL fence commit removed the legacy entry tables, so the helper had no table to write to.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants. The 24 `MemoryQuery` call sites take the explicit arguments (`query`, `limit`, `project`, `repo`, `branch`, `session_id`) because the retired DTO has no canonical replacement shape (caller decision), and `test_empty_query_raises` became `test_empty_query_returns_no_hits`: the canonical path has no query validation rule, so an empty query returns `[]`.
- Removed the imports this file owned: `MemoryQuery` (row 34), `InjectionPolicy` and `MemoryInjectionService` (row 39), and `MagicMock` with `EmbeddingClient` (the dropped semantic case was their only user).
- Plan gap recorded: the retired `MemoryQuery.__post_init__` rule that the query is not empty has no canonical owner after row 42.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 63 measured legacy references.
- Related Tests (frozen row 47): `tests/agent/memory/test_memory_retriever.py`.
- Corrected this cycle: the fixture's `memories_vec` plain stand-in is removed with the legacy cases, because the DDL fence commit left only `episodic_events_vec` as a declared vec0 table and the stand-in map must cover exactly the tables the DDL declares.
- Record: `tests/agent/memory/` is outside `pyproject.toml`'s `[tool.mypy] files` scope, so the gate does not check this file. Running mypy on it directly still reports 8 findings from the retained `_make_event` helper's `**defaults` unpacking, the same pattern measured before this row (22 findings at the pre-change state, 14 of them the retired references this row removed).

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_retriever.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_memory_retriever.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-122558 | 20261205-122558 | Legacy-shape cases dropped (TestTopSemantic, TestSessionStartPinnedInjection, TestBranchBoundary, test_caller_memory_type_does_not_filter_the_canonical_path) and the _insert_legacy fixture helper, which had no table after the DDL fence commit. 24 MemoryQuery call sites rewritten to the explicit arguments; test_empty_query_raises rewritten as the canonical empty-result case. The memories_vec plain stand-in was removed with the legacy cases. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-122558 | 20261205-122558 | This file runs 64 passed. Retained coverage: the canonical query builders, scoring factors, hybrid search and RRF merge, the hard filters, the degraded Vector mode and the fixture-shape test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-122558 | 20261205-122558 | ruff check and format clean. Recurring run 2 failed / 1082 passed / 5 errors (the failures are owned by row 53; the errors are rows 49, 50, 51, 52, 56). check_mock_patch_targets clean. detect_stale_references reports symbol_missing for the six names this row removed (accepted handling). tests/agent/memory/ is outside the mypy gate scope; the 8 findings from a direct run are the pre-existing **defaults pattern in the retained _make_event helper. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-122558 | 20261205-122558 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_memory_retriever.py`
