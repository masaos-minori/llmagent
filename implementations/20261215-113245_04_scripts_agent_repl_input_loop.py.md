## Goal
Show the one-shot memory-disabled warning before the next turn (``REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Show the one-shot memory-disabled warning before the next turn. Not in scope: the other documents of this Plan.

## Assumptions
- Owner decision of 2026-12-15 (wire the layer) and the answers recorded in the wiring Plan: the per-turn consumer is `ConversationStateManager.handle_memory_injection`, shared by the Orchestrator and the workflow engine adapter.
- The removed legacy step is recoverable with `git show 34e285b12^:scripts/agent/conversation_state_manager.py`; `agent_11_01:97-103` documents its degraded-state behavior.
- Procedures of this Plan are gated on the wiring Plan; the owner clears the marker in each Notes cell.

## Design decisions
- Restore the proven legacy shape in a smaller form; trimming stays in `injection.py`.

## Alternatives considered
The Plan records the rejected variants (forwarding into `ctx.stats` is a different Plan).

## Implementation
### Target file
`scripts/agent/repl_input_loop.py`

### Procedure
1. Before `_guarded_turn`, if `ctx.conv.memory_disabled and not ctx.conv.memory_warning_shown` set the flag and `self._view.write_warning(f"{OutputTag.NON_FATAL} Memory is disabled for this session.")`. 2. Restore the `OutputTag` import. 3. Add the companion test first.

### Method
Write the tests first where a companion exists; run them after each step.

### Details
Lines `repl_input_loop.py:425-445`; legacy hunk in `git show 34e285b12 -- scripts/agent/repl_input_loop.py`.

### Companion test files
- `tests/agent/test_repl.py`
  - Procedure: Add a test that the warning is written once when the flag is set and not yet shown, and not written when the flag is clear.
  - Validation: `uv run pytest tests/agent/test_repl.py` passes.

## Compatibility considerations
N/A: the step appends nothing when memory is absent or empty, so existing histories are unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_conversation_state_manager.py tests/agent/test_context_budget.py tests/agent/test_llm_turn_runner.py tests/agent/test_llm_turn_executor.py tests/agent/test_repl.py tests/agent/workflow/test_adapter_guards.py tests/agent/memory -q`
- `uv run ruff check .`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_docstrings.py`
- `rg -n "EPISODIC_MEMORY|low_ranked_episodic_memory" scripts`

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- `REDUCTION_ORDER`, protected categories, the classifier, `/context`, the label `source="memory_injection"`, trimming in `injection.py`, the counters, the construction.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |
| 3 | Update documentation: covered by the `agent_11_01` document of this Plan | Pending | — | — | Gated: plans/20261215-110330_memrev001_resolve-memory-layer-wiring.md phase 1 - the injector reads the optional `AppServices.memory` attribute that Plan adds |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261214-192208_memrev008_address-unreachable-budget-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111037_memrev008_address-unreachable-budget-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113245
- **Related target files**: `scripts/agent/repl_input_loop.py`, `tests/agent/test_repl.py`
