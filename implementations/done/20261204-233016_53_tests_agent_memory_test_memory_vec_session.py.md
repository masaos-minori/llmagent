## Goal

Carry out the frozen row 53 change on `tests/agent/memory/test_memory_vec_session.py` (Modify): Drop the `memories_vec` fixture assertions.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 53): Modify. Requirement: REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-06, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 4 measured legacy references.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_memory_vec_session.py`

### Procedure
- Drop the `memories_vec` fixture assertions: the retired entry-table cases are replaced by the canonical Vector table the DDL declares (`episodic_events_vec`), so the sqlite-vec load behavior-lock stays through `_count_canonical_vec`.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants (`_config`, `vec_session_db`, `_DIMS`, `pytestmark`, `_event`, `_seed_canonical`, `_count_canonical_vec`) and the `knn_search` filter cases, which are the behavior-lock for the retained `memory_type` parameter.
- Corrected this cycle: two cases have no canonical owner after earlier rows and were dropped with their helper — `test_delete_removes_vec_row` (the entry write and delete path was removed at rows 44/45) and `test_interrupted_rebuild_leaves_the_vector_table_unchanged` with `_RefusedAfterStopHelper` (`MemoryStore.reindex` was removed at row 43, and `count_ops` at row 45). `test_missing_extension_config_fails_visibly` reads the canonical write and the canonical table instead of `write_ops.add`, `count_ops.count_vec` and `memories`.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 4 measured legacy references.
- Related Tests (frozen row 53): `tests/agent/memory/test_memory_vec_session.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_vec_session.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_memory_vec_session.py` contains no reference to the retired names this row is responsible for, and AC-06, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-124638 | 20261205-124638 | memories_vec assertions replaced by the canonical episodic_events_vec table. Two cases with no canonical owner were dropped with their helper: the delete case (rows 44/45) and the interrupted rebuild case with _RefusedAfterStopHelper (rows 43/45). The missing-extension case reads the canonical write path. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-124638 | 20261205-124638 | 6 passed for this file. Retained coverage: the session default connection loads sqlite-vec, the canonical write and Vector count, the upsert replace, the knn_search filter behavior including the unused memory_type argument, hybrid mode, and the visible failure with no sqlite_vec_so. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-124638 | 20261205-124638 | ruff check and format clean. Recurring run 1140 passed / 1 error (row 56). check_mock_patch_targets clean. Only the recorded amem009 manifest-drift gate fails; detect_stale_references reports symbol_missing for the names this row removed (accepted handling). tests/agent/memory/ is outside the mypy gate scope. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-124638 | 20261205-124638 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-006 (the four legacy Memory tables); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_memory_vec_session.py`
