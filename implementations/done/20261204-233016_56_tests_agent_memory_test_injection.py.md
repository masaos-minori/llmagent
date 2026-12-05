## Goal

Carry out the frozen row 56 change on `tests/agent/memory/test_injection.py` (Modify): Remove the `MemoryType.SEMANTIC` grouping and semantic-group cases.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 56): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs); REQ-009 (test consistency with amem001's classification). Acceptance criterion: AC-03, AC-09.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:16` imports `MemoryType`, `:160-182` assert the semantic group.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/memory/test_injection.py`

### Procedure
- Remove the `MemoryType.SEMANTIC` grouping and semantic-group cases: `test_the_semantic_group_is_not_a_candidate` (the semantic group has no producer after row 39), the `MemoryType` import (retired at row 33), and `max_semantic` from the policy the entry-count-cap case builds (retired policy field at row 39).
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants (`COUNT`, `_labelled`, `OTHER_SESSION`, `_event`, `_hit`, `_snippet`, `pytestmark`). `_retriever` and `_service` now take one prepared hit list, because the canonical path performs a single retrieval after row 39, and the entry-count cap is read as the retrieval limit the policy carries (`max_episodic`) instead of per-type limits.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:16` imports `MemoryType`, `:160-182` assert the semantic group.
- Related Tests (frozen row 56): `tests/agent/memory/test_injection.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory/test_injection.py -q`.
- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/memory/test_injection.py` contains no reference to the retired names this row is responsible for, and AC-03, AC-09 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained RAG half of `rebuild_fts`, the message-level `pinned` flag and the retained redaction path.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-124957 | 20261205-124957 | MemoryType.SEMANTIC grouping removed: the semantic-group case has no producer after row 39, the MemoryType import was retired at row 33, and max_semantic is a retired policy field (row 39). _retriever and _service take one prepared hit list because the canonical path performs a single retrieval after row 39; the entry-count cap is read as the retrieval limit the policy carries. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-124957 | 20261205-124957 | 13 passed for this file. Retained coverage: lowest score first within the allowance, score order, deterministic ties, no trimming without an allowance or an exact count, negative allowance refused, aggregate count shape, the stage at the call site, current-session exclusion before the stage, the facade forwarding the budget inputs. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-124957 | 20261205-124957 | ruff check and format clean. Recurring run 1153 passed / 0 errors. Only the recorded amem009 manifest-drift gate fails; detect_stale_references reports symbol_missing for the names this row removed (accepted handling). tests/agent/memory/ is outside the mypy gate scope. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-124957 | 20261205-124957 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `tests/agent/memory/test_injection.py`
