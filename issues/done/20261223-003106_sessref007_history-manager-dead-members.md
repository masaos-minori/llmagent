# Remove dead members and an unreachable branch in `HistoryManager`

## Priority
Low

## Summary
`HistoryManager` keeps a reload method with no production caller, a test-only reset helper, an unreachable return, and a call into a private method of its selection policy.

## Background
Verification 2026-12-23: **Confirmed**.
- `apply_config` is called only by `tests/agent/test_history_manager.py`. The `replrev007` plan recorded it as an unowned surface for a separate issue.
- Runtime reload is already decided against: `services/config_reload.py` states that every history value is startup-only (REQ-003, AC-2), from the staged-reload work. No owner question remains. The `apply_config` text in `docs/23_agent/agent_05_llm-and-streaming.md` belongs to the LLM client and stays.
- `_reset_for_testing` is called only by the test of that helper itself.
- `compress()` returns early when neither limit is exceeded, so the `compression returned None` return is unreachable.
- `_build_protected_ids` calls the private `_protect_tail_start`.

## Problem
`apply_config` has no production caller (`config_reload.py` states that no history manager step exists because every value is startup-only). `_reset_for_testing` is used by tests only. The final `compression returned None` return in `compress()` cannot be reached because an earlier return already covers the negation of the preceding condition. `_build_protected_ids` calls `_selection_policy._protect_tail_start` (Explicit in code).

## Reason for Change
The reload method implies runtime reconfiguration that does not happen.

## Implementation Intent
Delete the unused members, flatten the unreachable branch, and give the selection policy a public method for the tail start.

## Target Files or Areas
- `scripts/agent/history.py`
- `scripts/agent/history_selection_policy.py`
- `tests/agent/test_history_manager.py`
- `docs/23_agent/agent_12_reference-api.md`

## Required Changes
- Remove `apply_config` and its test block.
- Remove `_reset_for_testing` and the test that only exercises it.
- Replace the inner `if over_char or over_token` with an unconditional fallback return.
- Make the tail-start method public.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- No production-unused reload method remains.
- `compress()` behaves the same for every existing test.

## Testing Expectations
History manager, selection policy and compression tests.

## Documentation Impact
Remove `apply_config` from the API reference.

## Out of Scope
`compress_turns` and `on_compress` (both live); the compression result fields described by the docs.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-check the call sites before deleting. Do not touch `LLMClient.apply_config`.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003106
- **Related target files**: `scripts/agent/history.py`, `scripts/agent/history_selection_policy.py`, `tests/agent/test_history_manager.py`, `docs/23_agent/agent_12_reference-api.md`
