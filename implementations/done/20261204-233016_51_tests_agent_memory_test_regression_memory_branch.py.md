## Goal

Carry out the frozen row 51 change on `tests/agent/memory/test_regression_memory_branch.py` (Modify): Drop the legacy branch and semantic assertions.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 51): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-03, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 22 measured legacy references.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_regression_memory_branch.py`

### Procedure
- Drop the legacy branch and semantic assertions: `TestTopSemanticBranchFilter` (5 cases) with the legacy `_SCHEMA_SQL`, `_insert` helper and the legacy tables in the fixture. `top_semantic` was removed at row 42, and the DDL fence commit left no legacy entry table, so the helper had nothing to write to; the "untagged always matches" policy was a legacy-path rule and has no canonical owner.
- Keep the retained fixtures and constants: `_EVENT_SCHEMA_SQL`, `_insert_event`, `_FakeSQLiteHelper`, the `db_conn` and `retriever` fixtures, and `TestSearchBranchFilter` (4 cases), whose calls now pass the explicit arguments (`query`, `limit`, `repo`, `branch`) because the retired DTO has no canonical replacement shape (caller decision). `_VEC_AVAILABLE` is left as it is: it is not this row's scope.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 22 measured legacy references.
- Related Tests (frozen row 51): `tests/agent/memory/test_regression_memory_branch.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_regression_memory_branch.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_regression_memory_branch.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-124434 | 20261205-124434 | TestTopSemanticBranchFilter (5 cases), the legacy schema, the _insert helper and the legacy tables in the fixture were removed because top_semantic was deleted at row 42 and no legacy entry table remains. TestSearchBranchFilter kept with the explicit-argument call shape (caller decision). |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-124434 | 20261205-124434 | 4 passed for this file. Retained coverage: the hard branch and repository filters on the canonical FTS path, including that an untagged row is not returned. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-124434 | 20261205-124434 | ruff check and format clean. Recurring run 1134 passed / 2 errors (rows 53, 56). Only the recorded amem009 manifest-drift gate fails; detect_stale_references reports symbol_missing for the names this row removed (accepted handling). tests/agent/memory/ is outside the mypy gate scope. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-124434 | 20261205-124434 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/agent/memory/test_regression_memory_branch.py`
