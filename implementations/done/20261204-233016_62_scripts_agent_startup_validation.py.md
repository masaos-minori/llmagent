## Goal

Carry out the frozen row 62 change on `scripts/agent/startup_validation.py` (Modify): Remove the mirrored memory-failure classification comment and its severity case.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 62): Modify. Requirement: REQ-008 (runtime call sites that still depend on the legacy path); REQ-010 (startup and shutdown without a JSONL directory). Acceptance criterion: AC-08, AC-10.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:44` mirrors `PromptSetup._classify_memory_failure()`.
- Verified at HEAD: `:44-46` is the mirror sentence inside `_classify_rag_failure()`'s docstring; the function itself is the retained RAG consistency classifier (`:41`, called at `:291`), so only the mirror comment is removed here and the severity taxonomy stays.
- Corrected claim: "its severity case" is not in this file at HEAD. `_classify_rag_failure()` has no memory-failure severity case; the only RAG severity routing is the retained `FindingSeverity.FATAL` branch at `:88-91`. Frozen row 71 also has no memory-failure severity case at HEAD: `tests/agent/test_startup_severity_classification.py` covers the six `_check_services()` sources and reads the retained `memory_embed_dim` field, so row 71 changes nothing. The two `tests/agent/test_startup.py` cases that name the memory startup path are owned by row 69.

## Design decisions

- The row is a comment mirror plus one severity case, so no severity classification logic is re-parented; the retained severity taxonomy stays in this module.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
- Remove the mirrored memory-failure classification comment and its severity case.
- Apply the change at `scripts/agent/startup_validation.py:44`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:44` mirrors `PromptSetup._classify_memory_failure()`.
- Companion test coverage: `tests/agent/test_startup_severity_classification.py`.

### Companion test files
- `tests/agent/test_startup_severity_classification.py`
  - Procedure: Remove the memory-failure severity case (frozen row 71, Modify).
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_startup_severity_classification.py -q`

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

- `scripts/agent/startup_validation.py` contains no reference to the retired names this row is responsible for, and AC-08, AC-10 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-150100 | 20261205-150100 |  mirror comment (:44-46) removed from _classify_rag_failure()'s docstring; the function is the retained RAG consistency classifier (called at :291) and its severity taxonomy stays |
| 2 | Add or update tests per Validation plan | Completed | 20261205-150100 | 20261205-150100 |  row 71 executed in this cycle - no memory-failure severity case at HEAD, so the frozen claim does not reproduce and the file is unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-150100 | 20261205-150100 | tests/agent/test_startup_severity_classification.py 20 passed; doc validation set 183 passed, 1 skipped, 2 failed in tests/agent/test_startup.py (memory cases owned by row 69). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-150100 | 20261205-150100 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/startup_validation.py`, `tests/agent/test_startup_severity_classification.py`
