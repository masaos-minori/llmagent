## Goal
Add the injector tests (``REQ-001`, `REQ-002`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Add the injector tests. Not in scope: the other documents of this Plan.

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
`tests/agent/test_conversation_state_manager.py`

### Procedure
1. Use a stub memory service returning `MemorySnippet` items. 2. Assert the appended message, its classification with `LLMTurnRunner._message_category` (no hand-written header), the empty and absent cases, the degraded transitions, and the order with the Repository Context block. 3. Assert that with both blocks in history the budget stage reduces the memory stage before Repository Context.

### Method
Write the tests first where a companion exists; run them after each step.

### Details
Lines `test_conversation_state_manager.py:120-500` cover the Repository Context half only.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261214-192208_memrev008_address-unreachable-budget-stage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-111037_memrev008_address-unreachable-budget-stage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-113245
- **Related target files**: `tests/agent/test_conversation_state_manager.py`
