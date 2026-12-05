## Goal

Carry out the frozen row 59 change on `scripts/agent/conversation_state_manager.py` (Modify): Remove the memory-injection path and the degraded-warning behavior.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 59): Modify. Requirement: REQ-008 (runtime call sites that still depend on the legacy path). Acceptance criterion: AC-08.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:21` and `:137-175` read the retired services and state.
- Verified at HEAD: `handle_memory_injection` keeps its name, because `scripts/agent/workflow_engine_adapter.py:338` and the patch targets in `tests/agent/test_orchestrator.py` and `tests/integration/test_orchestrator_integration.py` name it; only the memory half inside the method (`:139-174`) is removed, and the retained `_inject_repository_reference()` call stays.
- Corrected claim: the plan's caller-rewiring boundary says the three `snippet_filter` call sites are not rewired, but `:21` is one of them and its only user was the removed memory block, so this row removes the import; `scripts/agent/llm_turn_runner.py:31` and `scripts/agent/startup_prompt_setup.py:12` stay.
- Method docstrings corrected with the removal: the method docstring and the `_inject_repository_reference()` paragraph that stated the candidate "must not set the memory degraded flag" no longer has a memory path to compare with.
- Plan gap handled in this cycle per the caller decision: `tests/agent/test_orchestrator.py` has no plan row; `TestEphemeralMessageLifecycle` (2 cases, the memory-injection turn lifecycle) and `test_handle_memory_injection_appends_unchanged_via_append_message` have no producer after this row and are removed. `test_retry_runs_turn_entry_once` keeps its coverage with the `on_user_prompt` witness dropped. `tests/agent/test_memory_local_only.py` `TestFactoryLocalOnlyPassthrough` (3 cases) names the builder removed at row 57 and is removed in that cycle.

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/conversation_state_manager.py`

### Procedure
- Remove the memory-injection path and the degraded-warning behavior.
- Apply the change at `scripts/agent/conversation_state_manager.py:21`, `scripts/agent/conversation_state_manager.py:137-175`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:21` and `:137-175` read the retired services and state.
- Companion test coverage: `tests/agent/test_conversation_state_manager.py`.

### Companion test files
- `tests/agent/test_conversation_state_manager.py`
  - Procedure: Remove the `memory_disabled` assertion at `tests/agent/test_conversation_state_manager.py:236` (frozen row 67, Modify). Row 67 is executed in this cycle: the case name `test_rejected_candidate_appends_nothing_and_keeps_the_memory_flag` names the removed field and is renamed to `test_rejected_candidate_appends_nothing`; the fixture's `memory=None` slot at `:69` and the docstring sentence pointing at `tests/agent/test_memory_injection_recovery.py` (deleted in the row 58 cycle) are removed.
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_conversation_state_manager.py -q`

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

- `scripts/agent/conversation_state_manager.py` contains no reference to the retired names this row is responsible for, and AC-08 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-133932 | 20261205-133932 |  memory half at :139-174 removed (the method keeps its name and the retained _inject_repository_reference call); the snippet_filter import at :21 removed; method docstring and the _inject_repository_reference paragraph naming the memory degraded flag corrected |
| 2 | Add or update tests per Validation plan | Completed | 20261205-133932 | 20261205-133932 |  row 67 executed in this cycle - assertion at :236 removed, case renamed to test_rejected_candidate_appends_nothing, fixture memory=None and the docstring sentence naming the deleted test_memory_injection_recovery.py removed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-133932 | 20261205-133932 | validation set 209 passed, 1 skipped (green). Gap files handled per caller decision: tests/agent/test_orchestrator.py (TestEphemeralMessageLifecycle 2 cases + test_handle_memory_injection_appends_unchanged_via_append_message removed; test_retry_runs_turn_entry_once keeps its other witnesses) and tests/agent/test_memory_local_only.py TestFactoryLocalOnlyPassthrough (3 cases, row 57 gap). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-133932 | 20261205-133932 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-008 (runtime call sites that still depend on the legacy path)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`
