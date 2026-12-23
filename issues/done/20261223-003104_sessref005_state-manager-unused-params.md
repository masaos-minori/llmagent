# Remove the unused constructor parameters of `ConversationStateManager`

## Priority
Low

## Summary
`diagnostic_store`, `tracer` and `on_error` are accepted and stored but never read, and a history-manager `None` guard cannot be taken.

## Background
Verification 2026-12-23: **Confirmed** (test targets corrected).
- `_diagnostic_store`, `_tracer` and `_on_error` are only assigned. The only production construction is in `orchestrator.py`; `Orchestrator` still needs its own `DiagnosticStore`, tracer and `on_error`, which it passes to other collaborators.
- `AppServices` raises when `hist_mgr` is `None` (`context.py`), so the guard in `handle_history_compression` cannot be false in production.
- The test constructors (`test_history_compression_consistency.py`, `test_resource_shutdown_coordinator.py`, `test_conversation_state_manager.py`) pass none of the three parameters.
- No done issue or plan requires the parameters; the `flowrev011` plan notes that the manager only stores the tracer.

## Problem
`ConversationStateManager.__init__` stores `_diagnostic_store`, `_tracer` and `_on_error`; no method reads them. `ctx.services_required.hist_mgr` is checked against `None` although the services object rejects a missing history manager (Explicit in code).

## Reason for Change
The signature suggests diagnostics, tracing and error callbacks that do not exist.

## Implementation Intent
Delete the parameters, attributes, the arguments passed by `Orchestrator`, and the guard.

## Target Files or Areas
- `scripts/agent/conversation_state_manager.py`
- `scripts/agent/orchestrator.py`

## Required Changes
- Remove the three parameters and attributes.
- Remove the three arguments at the construction site in the orchestrator.
- Remove the `None` guard.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- `ConversationStateManager` has no unread constructor parameter.
- The test suite passes.

## Testing Expectations
Conversation state manager, orchestrator, compression consistency and shutdown tests.

## Documentation Impact
None expected.

## Out of Scope
Adding diagnostics or tracing to the manager.

## Dependencies
Related: `issues/20261223-003109_wfref002_adapter-dead-store-branch.md` edits the adapter and the same orchestrator construction block. Do before sessref006; sessref004 also edits the manager.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Grep every constructor call before changing the signature.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003104
- **Related target files**: `scripts/agent/conversation_state_manager.py`, `scripts/agent/orchestrator.py`
