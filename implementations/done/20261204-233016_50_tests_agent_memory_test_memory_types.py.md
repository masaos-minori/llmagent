## Goal

Carry out the frozen row 50 change on `tests/agent/memory/test_memory_types.py` (Modify): Drop the retired-DTO and `pinned`-flag assertions.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 50): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-03, AC-04, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 10 measured legacy references.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_memory_types.py`

### Procedure
- Drop the retired-DTO and `pinned`-flag assertions: `TestMemoryEntry` (17 cases, including `test_memory_entry_pinned_true`), `TestMemoryQuery` (4 cases), `TestMemoryHit` (1 case) and the `sample_entry` fixture. The `pinned` assertion belonged to the retired DTO, not to the retained message-level flag in `scripts/shared/types.py`.
- Keep the retained fixtures and constants: `TestSourceType` (4 cases) and `TestEmbeddingResult` (4 cases), which are the shapes `agent/memory/types.py` still declares. The retired names this file owned as imports are removed here.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 10 measured legacy references.
- Related Tests (frozen row 50): `tests/agent/memory/test_memory_types.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_memory_types.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_memory_types.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-04, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-124247 | 20261205-124247 | Retired-DTO cases and the sample_entry fixture removed (TestMemoryEntry 17 cases including the pinned assertion, TestMemoryQuery 4, TestMemoryHit 1). Retained coverage kept: TestSourceType and TestEmbeddingResult, the shapes types.py still declares. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-124247 | 20261205-124247 | 8 passed for this file. Retained coverage: the SourceType vocabulary and its string coercion, the EmbeddingResult outcome shape. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-124247 | 20261205-124247 | ruff check and format clean. Recurring run 1130 passed / 3 errors (rows 51, 53, 56). Only the recorded amem009 manifest-drift gate fails. tests/agent/memory/ is outside the mypy gate scope. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-124247 | 20261205-124247 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-009 (test consistency with amem001's classification)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/memory/test_memory_types.py`
