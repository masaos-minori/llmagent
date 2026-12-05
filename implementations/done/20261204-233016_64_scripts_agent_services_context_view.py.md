## Goal

Carry out the frozen row 64 change on `scripts/agent/services/context_view.py` (Modify): Remove the memory status formatting that calls the retired counters.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 64): Modify. Requirement: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-008 (runtime call sites that still depend on the legacy path). Acceptance criterion: AC-04, AC-08.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:184-190` and `:282` format the memory status line from `count_by_type` and `count_entries`.
- Verified at HEAD: the formatter is `:184-197` and `:186` imports `agent.memory.count_ops`, which row 45 deleted, so the whole function has no data source and is removed, not only `:184-190`; `MemoryStore.count_vec()` at `:196` is gone with the retired store shape, so no part of the line can be kept. `:282` is the `mem_status=` argument.
- Plan gap handled in this cycle per the caller decision (whole retired shape's accessors, as at row 43): the `mem_status` consumers `scripts/agent/services/models.py:192` (`ContextStateView.mem_status`), `scripts/agent/commands/cmd_context.py:93` (the print row) and `tests/agent/commands/test_cmd_context_refactor.py:44` have no plan row and are removed here; `format_repository_context_status()`'s "same shape as `mem_status`" comparison is corrected. `tests/agent/commands/test_agent_cmd_context.py` is row 89's own procedure doc and stays red at this point (ImportError on the removed formatter).

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/services/context_view.py`

### Procedure
- Remove the memory status formatting that calls the retired counters.
- Apply the change at `scripts/agent/services/context_view.py:184-190`, `scripts/agent/services/context_view.py:282`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:184-190` and `:282` format the memory status line from `count_by_type` and `count_entries`.
- Related Tests (frozen row 64): `tests/agent/commands/test_agent_cmd_context.py`.

## Compatibility considerations

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py` are unchanged, so startup and shutdown behavior is only trimmed by the retired state fields.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/services/context_view.py` contains no reference to the retired names this row is responsible for, and AC-04, AC-08 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-152729 | 20261205-152729 |  _format_memory_status() (:184-197 at HEAD, its :186 import names the deleted agent.memory.count_ops) and the mem_status= argument removed; the mem_status consumers models.py:192, cmd_context.py:93 and test_cmd_context_refactor.py:44 are removed here per the caller decision, and format_repository_context_status()'s 'same shape as mem_status' comparison is corrected |
| 2 | Add or update tests per Validation plan | Completed | 20261205-152729 | 20261205-152729 |  no test of its own in this row; test_cmd_context_refactor.py's mem_status= fixture line removed. test_agent_cmd_context.py is row 89's own procedure doc and stays red (ImportError on _format_memory_status) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-152729 | 20261205-152729 | tests/agent/commands/test_cmd_context_refactor.py 18 passed; doc validation set 201 passed, 1 skipped, 2 failed in tests/agent/test_startup.py. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-152729 | 20261205-152729 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-004 (pin, manual CRUD and the retired configuration keys); REQ-008 (runtime call sites that still depend on the legacy path)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/services/context_view.py`
