## Goal

Carry out the frozen row 58 change on `scripts/agent/context.py` (Modify): Remove the retired services slot and the memory-degraded state fields.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 58): Modify. Requirement: REQ-008 (runtime call sites that still depend on the legacy path). Acceptance criterion: AC-08.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:51` holds `MemoryServices`, `:116-117` hold `memory_disabled` and `memory_warning_shown`.
- Verified at HEAD: the slot itself is `:342-343` (docstring), `:362` (constructor parameter) and `:389` (`self.memory = memory`), which the frozen citation does not name; the required-services invariant loop at `:372-381` never listed `memory`, so the slot was already optional at HEAD while the docstring called the services "all required".
- Corrected claim: `RuntimeStats` `:289-291` (`stat_memory_consistency_failures`, `stat_memory_circuit_open`, `stat_memory_fts_fallback_count`) are not part of this row's action. Their producers were removed by rows 36-43; the only remaining reader is `scripts/agent/commands/cmd_config_stats.py:93` via `getattr(..., 0)`, and no plan row owns the fields. Caller decision: keep them and record the orphan state as a plan gap.
- Consumer scan at HEAD for the removed state fields: `scripts/agent/repl.py:182-185` (row 60), `scripts/agent/startup_prompt_setup.py:91` (row 61), `scripts/agent/conversation_state_manager.py:141,167-175` (row 59), `scripts/agent/repl_input_loop.py:443-446` (no plan row), `tests/agent/test_repl.py:907` (no plan row), `tests/agent/test_repl_shutdown_machine.py:47-48` (no plan row), `tests/agent/test_memory_injection_recovery.py` (142 lines, the state-transition regression for `handle_memory_injection`, no plan row). Caller decision: the unplanned consumers are handled in this cycle and recorded as a plan gap.

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
- Remove the retired services slot and the memory-degraded state fields.
- Apply the change at `scripts/agent/context.py:51`, `scripts/agent/context.py:116-117`, `scripts/agent/context.py:342-343`, `scripts/agent/context.py:362` and `scripts/agent/context.py:389`.
- Keep `scripts/agent/context.py:289-291` (the `RuntimeStats` memory counters) per the caller decision above.
- Unplanned consumers handled in this cycle per the caller decision: the degraded-warning block at `scripts/agent/repl_input_loop.py:443-446` and the `OutputTag` import it was the only user of; the fixture lines at `tests/agent/test_repl.py:907` and `tests/agent/test_repl_shutdown_machine.py:47-48`; `tests/agent/test_memory_injection_recovery.py` deleted with the state it tested.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:51` holds `MemoryServices`, `:116-117` hold `memory_disabled` and `memory_warning_shown`.
- Companion test coverage: `tests/agent/test_context.py`.

### Companion test files
- `tests/agent/test_context.py`
  - Procedure: Remove the retired services slot and memory-state defaults (frozen row 66, Modify). Corrected claim: the file carries no `memory_disabled` reference at HEAD, so the frozen evidence does not reproduce; the executable references are the 9 `memory=None` constructor arguments and `test_allows_none_memory_service` at `tests/agent/test_context.py:211-223`, which is the slot assertion and is removed with its `memory=None` argument. Row 66 has no procedure document, so this is executed in this cycle. Prose at `:228` and `:257` names the TurnState memory image and message rollback, which are unrelated to the removed slot and stay.
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_context.py -q`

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

- `scripts/agent/context.py` contains no reference to the retired names this row is responsible for, and AC-08 holds.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-131827 | 20261205-131827 | slot removed at :342-343, :362, :389 and the MemoryServices import at :51; state fields at :116-117 removed; RuntimeStats memory counters kept per caller decision (orphan, no plan row); unplanned consumers handled in this cycle per caller decision (repl_input_loop.py:443-446 + OutputTag import, test_repl.py:907, test_repl_shutdown_machine.py:47-48, tests/agent/test_memory_injection_recovery.py deleted)  plan gap (unplanned consumer handled at the unit end in this cycle): scripts/agent/commands/cmd_debug.py:60 read the retired services slot through ctx.services_required.memory for the /debug verbose fallback reason group. The group has no aggregate source after this row, so it prints the same not-tracked form as the groups without a source. tests/agent/commands/test_cmd_debug.py is the companion test of row 66: the memory fixture and the three retrieval-counter cases are removed, and the empty-group case is re-pointed at the exclusion line, which still pins the none form. 16 passed, ruff and mypy clean. |
| 2 | Add or update tests per Validation plan | Completed | 20261205-131827 | 20261205-131827 |  row 66 executed in this cycle - 9 memory=None constructor arguments and test_allows_none_memory_service removed from tests/agent/test_context.py |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-131827 | 20261205-131827 | tests/agent/test_context.py 22 passed, 1 skipped. Validation set 208 passed, 1 skipped, 1 failed: test_conversation_state_manager.py:236 reads the removed field and is owned by row 67 (doc 59). test_repl.py 4 failed via the deleted agent.memory.config_path reached through memory_data_ops.py, owned by row 76. Gates clean except the amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-131827 | 20261205-131827 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Related target files**: `scripts/agent/context.py`, `tests/agent/test_context.py`
