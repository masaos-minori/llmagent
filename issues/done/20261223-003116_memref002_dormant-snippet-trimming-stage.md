# Wire or remove the dormant memory snippet trimming stage

## Priority
Medium

## Summary
`trim_to_budget` and its `budget_allowance` / `exact_count` pass-throughs run in tests only.

## Background
The implementation procedure for the injection stage (`implementations/done/20261204-102028_12_...`) built `trim_to_budget` as reduction stage 1 (amem007 `REQ-002`/`REQ-006`), recorded that production supplies no allowance, and said the supply gap would be reported separately.

Verification 2026-12-23: **Corrected** (premise, options and priority).
- The turn-level budget does **not** reduce the memory block. `LLMTurnRunner._check_final_payload_budget` performs no reduction: any payload that would need one raises `ContextBudgetExceededError`. This was a recorded deviation in the runner procedure (`..._10_scripts_agent_llm_turn_runner.py.md`), which left the reduction to the memory, selector and history modules.
- So `trim_to_budget` is the only implementation of the first stage that `agent_11_01` documents ("low-ranked Episodic Memory first"), and it never acts.
- `memrev008` (`plans/done/20261215-111037_...`, `REQ-004`, after the owner decision to wire memory) states that the turn path neither trims nor re-counts snippets. Supplying an allowance from `ConversationStateManager` would reverse that and needs the owner to say so.

## Problem
`ConversationStateManager` calls `on_user_prompt` without `budget_allowance` or `exact_count`, so `trim_to_budget` always returns its input, and nothing else reduces the Episodic Memory block (Explicit in code).

## Reason for Change
The documentation promises a reduction step that does not happen, and the code that implements it is unreachable.

## Implementation Intent
Owner decision: (A) delete the helper, result type and parameters and state in `agent_11_01` that an over-budget payload is refused; or (B) supply an allowance so stage 1 acts, explicitly revising `memrev008` `REQ-004`.

## Target Files or Areas
- `scripts/agent/memory/injection.py`
- `scripts/agent/memory/services.py`
- `scripts/agent/conversation_state_manager.py` (option B only)
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
- `registry/manifests/memory_api.yaml` and the generated memory reference
- `tests/agent/memory/test_injection.py`

## Required Changes
- Record the decision.
- Implement it; make `agent_11_01` match what the runtime does.
- Regenerate the memory API manifest and reference table.

## Constraints
The documented reduction order (Episodic Memory first) must keep a single owner.

## Acceptance Criteria
- No production-unreachable trimming parameter remains, or a production caller supplies it.
- `agent_11_01` does not describe a reduction the runtime does not perform.

## Testing Expectations
Injection, memory layer and context budget tests.

## Documentation Impact
`agent_11_01` reduction-order sentence; generated memory reference.

## Out of Scope
The history and Repository Context reduction stages and `context_budget.py` itself.

## Dependencies
Do before `issues/20261223-003119_memref005_memory-unused-parameters.md` edits the same module.

## Unresolved Questions
Option A or B: owner decision.

## AI Implementation Instruction
Do not implement either option without the decision.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003116
- **Related target files**: `scripts/agent/memory/injection.py`, `scripts/agent/memory/services.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/memory/test_injection.py`
