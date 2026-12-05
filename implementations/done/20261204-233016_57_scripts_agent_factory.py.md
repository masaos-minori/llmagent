## Goal

Carry out the frozen row 57 change on `scripts/agent/factory.py` (Modify): Remove the `MemoryServices` and `JsonlMemoryStore` construction.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 57): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-008 (runtime call sites that still depend on the legacy path). Acceptance criterion: AC-02, AC-08.

## Assumptions

- Verified at the current source: Step 2 deviation: `:45-49` and `:190-206` build the legacy services; the issue claims no caller remains, which is false at current source.
- amem003 keeps the legacy values until this cutover, so this row is follow-up work on the same file and not duplicate scope (the plan's Assumptions judge it compatible).
- Verified at HEAD: the frozen citation `:190-206` names `_build_memory_services` only. The retired names it reads are reached through the builder group at `:181-333` (`_resolve_branch_for_memory`, `_build_embedding_client`, `_build_retriever`, `_build_memory_services`, `_build_jsonl_store`, `_build_injection_service`, `_build_ingestion_service`) and through the `TYPE_CHECKING` block at `:44-49`, so the row's action covers the whole group, not only `:190-206`.
- Verified at HEAD: `memory_jsonl_dir` is no longer a `MemoryConfig` field (retired at row 11), yet `:280` still read it, so `_build_jsonl_store` was already broken; `:293` still passed the retired `max_semantic` to `InjectionPolicy` while `memory_max_inject_semantic` remained in the config registry.
- Plan gap recorded: `MemoryServices` is retained by row 46, but rows 58, 59, 61 and 63 remove its only production callers (`AppServices.memory`, `on_user_prompt`, `on_session_stop`), so after this row the retained services have no production consumer.

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.
- Caller decision (this cycle): the whole memory builder group is removed, not only the JSONL parts, because row 58 removes the `AppServices` slot that the builders' result was passed to, so keeping the builders would leave production dead code. `MemoryServices` itself stays retired-as-retained per row 46; the zero-production-consumer state is recorded as a plan gap.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
- Remove the `MemoryServices` and `JsonlMemoryStore` construction.
- Apply the change at `scripts/agent/factory.py:44-49` (the `TYPE_CHECKING` block that held only the memory service types), `scripts/agent/factory.py:181-333` (the memory builder group), `scripts/agent/factory.py:366` (`memory = _build_memory_services(ctx, http)`) and `scripts/agent/factory.py:377` (`memory=memory` passed to `AppServices`).
- Remove the imports whose only users were the removed builders: `Path`, `cast`, `get_embedding_dims`, `get_repo_info`, `build_embed_url`. `Callable` stays (used by `on_client_created` and the intent-store hook).
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 2 deviation: `:45-49` and `:190-206` build the legacy services; the issue claims no caller remains, which is false at current source.
- Companion test coverage: `tests/agent/test_agent_factory.py`.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Remove the legacy service construction assertions (frozen row 65, Modify). Row 65 has no procedure document, so it is executed in this cycle: `TestBuildJsonlStore` (3 cases) and `TestBuildIngestionServiceExtractionPolicy` (3 cases) test the deleted builders and are removed; `test_memory_layer_set_when_enabled` is the construction assertion and is removed; the fixture lines naming the retired config fields (`memory_jsonl_dir`, `memory_max_inject_semantic`) and the removed services slot (`ctx.services.memory = None`) are removed; the docstring bullet naming `MemoryServices` is removed. `test_memory_layer_not_set_when_disabled` is kept as a config-flag assertion with its comment corrected.
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_agent_factory.py -q`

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

- `scripts/agent/factory.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-08 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-131737 | 20261205-131737 |  TYPE_CHECKING block :44-49, memory builder group :181-333, call site :366 and the AppServices argument :377 removed; imports pruned (Path, cast, get_embedding_dims, get_repo_info, build_embed_url); ruff and ruff format clean on the changed file |
| 2 | Add or update tests per Validation plan | Completed | 20261205-131737 | 20261205-131737 |  row 65 executed in this cycle - TestBuildJsonlStore (3) and TestBuildIngestionServiceExtractionPolicy (3) cases removed with the deleted builders, test_memory_layer_set_when_enabled removed, fixture retired config fields and ctx.services.memory removed, docstring bullet removed; test_memory_layer_not_set_when_disabled kept as a config-flag assertion |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-131737 | 20261205-131737 | first targeted run 17 failed, 36 passed - AppServices still required the memory positional argument, resolved by row 58 in the next cycle; re-run after row 58 green (36 passed). Gates: run_validation_gates clean except the amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-131737 | 20261205-131737 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-008 (runtime call sites that still depend on the legacy path)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
