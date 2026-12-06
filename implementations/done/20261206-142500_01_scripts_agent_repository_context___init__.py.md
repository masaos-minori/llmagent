## Goal

Expose the ranking entry point on the package public API so the caller can identify the candidate set without importing an internal package module (REQ-002, the package-boundary entry point the caller needs before it measures).

## Scope
**Release unit**: N/A: not part of a release unit

Phase 1 of Plan `plans/20261206-134710_amem012_selector-exact-count-supply.md`. Change Responsibility (frozen row 1): Modify: add `rank_sections` (new) to the re-export surface and to `__all__`, and name the ranking entry point in the module docstring entry list.

## Assumptions

- Confirmed in Step 3a: at HEAD the file is a re-export surface only, already imports `select` from `agent.repository_context.selector`, and does not re-export `rank_sections`, so the Plan's REQ-002 claim holds.
- `agent → shared` is permitted and `.importlinter` has no contract naming `agent.repository_context`; the package boundary is enforced by the companion test, `test_no_consumer_imports_a_package_module_directly` (`tests/agent/repository_context/test_loader.py:461`, `pytest.mark.repo_scan`), which is why the caller cannot read ranking through an internal module.
- `uv run lint-imports` at HEAD: 10 contracts kept, 0 broken; this row adds no cross-layer import.
- The generated reference domain stays in sync without change: `tools/generate_reference_table.py` skips `__init__.py` files, so the export adds no generated row (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:79` already lists `rank_sections` from `selector.py`).

## Design decisions

- `rank_sections` joins the existing selector import line instead of adding a second import, so the import stays inside the package (Decision D1, quoted in the module docstring).
- `__all__` keeps its sorted order as at HEAD, so the new name is placed between `frame` and `select`.

## Alternatives considered

- The caller imports `agent.repository_context.selector` directly: rejected, the companion test forbids a consumer importing an internal package module.
- No export, with the caller reading the candidate set from `select()`: rejected, the caller must know the candidates before it measures (REQ-001).

## Implementation
### Target file
`scripts/agent/repository_context/__init__.py`
### Procedure
Extend the re-export line, `__all__`, and the docstring entry list with the ranking entry point.
### Method
- Change `from agent.repository_context.selector import select` into `from agent.repository_context.selector import (rank_sections, select)` (`rank_sections` (new)), keeping the import inside the package.
- Add `"rank_sections"` to `__all__` at its sorted position.
- In the module docstring, add the ranking entry point to the sentence that lists the entries, keeping the statement that no function is defined here.
### Details
- `__all__` is a list as at HEAD; do not change its container type or ordering rule.
- The docstring must keep the "re-export surface only" claim true: only a name is added, no definition.
### Companion test files
- `tests/agent/repository_context/test_loader.py`
  - Procedure: add `rank_sections` to the names asserted by `test_the_public_api_exposes_the_entry_points` (`:482-490`), which currently pins `build_candidate`, `swap`, `select`, `frame` (REQ-003).
  - Validation: `uv run pytest tests/agent/repository_context/test_loader.py -q -m "repo_scan or not repo_scan"`.

## Compatibility considerations

- No consumer imports an internal package module, so adding an export cannot break an existing import path; no signature or return-shape change.
- Line length 88 and import order are enforced by ruff (`rules/coding.md`).

## Security considerations

N/A: a re-export only, no behavior and no trust boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the changed file.
- `uv run pytest tests/agent/repository_context/test_loader.py -q` (companion assertion) and `uv run lint-imports` (10 kept, 0 broken).

## Completion criteria

- `agent.repository_context.rank_sections` is reachable through the package surface and the companion test names it.
- The no-direct-internal-import scan still passes, so the caller's route is the package, not a module.

## Out of Scope

- `scripts/agent/repository_context/selector.py` and the ranking algorithm (reference row, unmodified).
- The pinned module list in `tests/agent/repository_context/test_selector.py` (reference row, authoritative).
- The caller-side measurement itself (frozen row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-155305 | 20261206-155305 | Changed file: `scripts/agent/repository_context/__init__.py` (re-export, `__all__` between `frame` and `select`, docstring entry list names the ranking entry point). The Plan is archived at `plans/done/20261206-134710_amem012_selector-exact-count-supply.md`. |
| 2 | Add or update tests per Validation plan (companion `tests/agent/repository_context/test_loader.py`) | Completed | 20261206-155305 | 20261206-155305 | Changed file: `tests/agent/repository_context/test_loader.py:485` names `rank_sections`; 27 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-155305 | 20261206-155305 | ruff format/check, mypy, `lint-imports` (10 kept, 0 broken), `check_module_size`, `check_docstrings`, `check_test_taxonomy` pass; end-of-batch run: 1 failed (baselined `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry`), 17609 passed, 4 skipped; 2 flaky failures in `tests/agent/test_agent_session.py::TestSessionIdConcurrency` pass in 3 isolated re-runs and are not baselined; diff-cover 100% on the 30 changed lines (threshold 90). |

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
- **Requirement ID**: `REQ-002` (package public-API entry point for the candidate set)
- **Source issue**: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-134710_amem012_selector-exact-count-supply.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-142500
- **Related target files**: `scripts/agent/repository_context/__init__.py`, `tests/agent/repository_context/test_loader.py`
