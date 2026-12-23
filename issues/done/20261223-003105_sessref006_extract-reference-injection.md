# Move Repository Context reference injection out of the conversation state manager

## Priority
Low

## Summary
`ConversationStateManager` mixes history appends, memory injection, Repository Context selection and token counting, first-turn handling and compression.

## Background
Verification 2026-12-23: **Confirmed**.
- The three methods have no caller outside `handle_memory_injection` in `scripts/`. No document names them.
- `tests/agent/test_conversation_state_manager.py` replaces `manager._inject_repository_reference` with a test double and patches `agent.conversation_state_manager.get_exact_token_count`; both must be retargeted to the new module, or the patches silently stop applying.
- The manager is 333 lines and under the module size limit, so this is a maintainability proposal, not a gate violation.

## Problem
`_inject_repository_reference`, `_exact_count_lookup` and `_measure_candidate_counts` form a self-contained concern (snapshot access, exact counting, framing) inside `scripts/agent/conversation_state_manager.py` (Strongly implied by code).

## Reason for Change
The concern can be read and tested on its own and the manager becomes a history owner.

## Implementation Intent
Extract a module (function or small class) that returns the block to append; the manager keeps the append and the failure boundary order.

## Target Files or Areas
- `scripts/agent/conversation_state_manager.py`
- `tests/agent/test_conversation_state_manager.py`

## Required Changes
- Create the extracted module under `scripts/agent/`.
- Delegate from the manager.
- Move the related tests.

- Retarget the `get_exact_token_count` patches and the `_inject_repository_reference` test double; run `tools/check_mock_patch_targets.py`.

## Constraints
Behavior-neutral: the same source label, ephemeral key, failure containment and ordering after the episodic step. Respect `.importlinter` and the module size check.

## Acceptance Criteria
- The three helpers no longer live in the manager.
- Appended messages are identical to before.

## Testing Expectations
Existing Repository Context injection tests, import-linter, module size check.

## Documentation Impact
Update module references that name the helpers, if any.

## Out of Scope
Selection or framing rules in the repository context package.

## Dependencies
Do after `issues/20261223-003104_sessref005_state-manager-unused-params.md` to avoid editing the constructor twice.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Move code without rewriting it.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003105
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`
