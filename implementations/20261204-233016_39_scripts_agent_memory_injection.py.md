## Goal

Carry out the frozen row 39 change on `scripts/agent/memory/injection.py` (Modify): Remove the Semantic injection policy fields and the pinned top-retrieval path.

## Scope
**Release unit**: single atomic cutover

Phase 5 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 39): Modify. Requirement: REQ-003 (Semantic Memory classification and the retired DTOs). Acceptance criterion: AC-03.

## Assumptions

- Verified at the current source: Step 3: `:102`, `:105` hold `max_semantic` and `format_prefix_semantic`; `:131-142` retrieve pinned semantic entries.
- Corrected this cycle: `:100-105` does not reproduce; the policy fields are at `:102` and `:105`.

## Design decisions

- The canonical shape from amem003 is the only remaining shape; `memory_links` is removed without a rename because `episodic_relations` is the canonical relation table.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
- Remove the Semantic injection policy fields and the pinned top-retrieval path.
- Apply the change at `scripts/agent/memory/injection.py:102`, `scripts/agent/memory/injection.py:105`, `scripts/agent/memory/injection.py:131-142`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3: `:102`, `:105` hold `max_semantic` and `format_prefix_semantic`; `:131-142` retrieve pinned semantic entries.
- Companion test coverage: `tests/agent/memory/test_memory_injection_security.py`.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Drop the semantic-injection assertions (frozen row 54, Modify).
  - Validation: `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`, plus `uv run pytest tests/agent/memory/test_memory_injection_security.py -q`

## Compatibility considerations

The retained RAG half of `rebuild_fts` and the message-level `pinned` flag are outside this row, so the change must not rename or move them.

## Security considerations

The redaction path in `scripts/agent/memory/snippet_filter.py` is retained unchanged; the absence scan keeps a partial reintroduction failing CI.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/memory/injection.py` contains no reference to the retired names this row is responsible for, and AC-03 holds.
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
- **Requirement ID**: REQ-003 (Semantic Memory classification and the retired DTOs)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`
