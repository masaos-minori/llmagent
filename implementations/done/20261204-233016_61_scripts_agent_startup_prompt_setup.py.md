## Goal

Carry out the frozen row 61 change on `scripts/agent/startup_prompt_setup.py` (Modify): Remove the memory startup path and its failure classification.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 61): Modify. Requirement: REQ-008 (runtime call sites that still depend on the legacy path); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-08, AC-10.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:12`, `:37`, `:52`, `:72-78` — startup still injects the memory block and marks `memory_disabled`.
- Verified at HEAD: `:12` is the `build_memory_block` import, `:37-49` `_classify_memory_failure()`, `:51-59` `_append_memory_block()`, and the memory half of `setup_prompt()` spans `:72-122` at HEAD (`:72-78` is the evidence-revision range for the injection, the rest is the failure classification and warning the row's Change Responsibility names). `:21-27` `_PROGRAMMING_ERROR_TYPES` is used only by the removed classifier; `scripts/agent/startup_validation.py:44` re-declares its own tuple, so row 62's mirror comment is unaffected.
- Corrected claim: the plan's caller-rewiring boundary says the three `snippet_filter` call sites are not rewired, but `:12` is one of them and its only user was the removed memory block, so this row removes the import; `scripts/agent/llm_turn_runner.py:31` stays.
- Imports removed with the block: `sqlite3`, `Sequence`, `OutputTag` and the local `Logger` (each had no other user in this file after the removal).
- Plan gap recorded: `agent_memory_max_startup_snippets` is a retained config field with no plan row; its only production consumer was the removed startup truncation, so after this row it has no consumer. The field is kept per the row 58 caller decision.

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/startup_prompt_setup.py`

### Procedure
- Remove the memory startup path and its failure classification.
- Apply the change at `scripts/agent/startup_prompt_setup.py:12`, `scripts/agent/startup_prompt_setup.py:37`, `scripts/agent/startup_prompt_setup.py:52`, `scripts/agent/startup_prompt_setup.py:72-78`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:12`, `:37`, `:52`, `:72-78` — startup still injects the memory block and marks `memory_disabled`.
- Companion test coverage: `tests/agent/test_startup_prompt_setup.py`.

### Companion test files
- `tests/agent/test_startup_prompt_setup.py`
  - Procedure: Remove the memory-setup fixture and the pinned-notes regression (frozen row 70, Modify). Row 70 executed in this cycle per the caller decision: the frozen claim names only the fixture and the pinned-notes case, but 17 memory-dependent cases lose their producer with this row, so `TestPromptSetupClassifyFailure` (7), the `TestPromptSetupSetupPrompt` memory cases (4: the pinned-notes regression, the injection case, the truncation case, the degraded-flag case), `TestPromptSetupMemoryFailures` (3) and `TestPromptSetupMemoryInjectionNeutralization` (3) are removed; the fixture's `memory`, `max_snippets` and `memory_disabled` parameters are removed; the 3 prompt-only cases are kept, with `test_no_memory_injection_when_disabled` renamed to `test_system_prompt_content_is_the_source_entry` because no injection path remains. The unused `sqlite3`, `OutputTag`, `patch` and `MEMORY_BLOCK_*` imports are dropped.
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_startup_prompt_setup.py -q`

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

- `scripts/agent/startup_prompt_setup.py` contains no reference to the retired names this row is responsible for, and AC-08, AC-10 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-145926 | 20261205-145926 |  memory half of setup_prompt() (:72-122 at HEAD), _classify_memory_failure(), _append_memory_block(), _PROGRAMMING_ERROR_TYPES and the module/class/method docstrings corrected; sqlite3, Sequence, OutputTag and the local Logger imports removed (:12 snippet_filter import had no other user); module docstring no longer names memory |
| 2 | Add or update tests per Validation plan | Completed | 20261205-145926 | 20261205-145926 |  row 70 executed in this cycle per caller decision - 17 memory-dependent cases removed, fixture parameters memory/max_snippets/memory_disabled removed, 3 prompt-only cases kept (one renamed); unused sqlite3/OutputTag/patch/MEMORY_BLOCK_* imports dropped |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-145926 | 20261205-145926 | tests/agent/test_startup_prompt_setup.py 3 passed; doc validation set 183 passed, 1 skipped, 2 failed in tests/agent/test_startup.py (memory injection cases owned by row 69, its own doc). Gap recorded: agent_memory_max_startup_snippets kept with no production consumer. Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-145926 | 20261205-145926 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-008 (runtime call sites that still depend on the legacy path); REQ-010 (startup and shutdown without a JSONL directory)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/startup_prompt_setup.py`, `tests/agent/test_startup_prompt_setup.py`
