# Remove unused dependencies of turn-level collaborators

## Priority
Medium

## Summary
Drop constructor parameters and members of `AuditEventEmitter` and `BgTaskMonitor` that production code never uses.

## Background
Both classes were extracted from `Orchestrator` and kept parameters that other collaborators now handle.

## Problem
`Explicit in code`: `AuditEventEmitter` stores `diagnostic_store`, `tracer`, `on_error`, and `on_first_turn` and never reads them (first-turn handling is in `ConversationStateManager`). It defines `format_session_id` both as a module function and as an identical static method. `BgTaskMonitor` stores `ctx` and `on_discard` without reading them, and `register` with its `_identities` map is called only by `tests/agent/test_orchestrator_bg_failure_threshold.py`; production identity comes from `bind_task_identity`.

## Reason for Change
The signatures suggest responsibilities these classes do not have.

## Implementation Intent
Remove the unused parameters and members, keep one `format_session_id`, and move identity tests to `bind_task_identity`.

## Target Files or Areas
- `scripts/agent/audit_event_emitter.py`
- `scripts/agent/bg_task_monitor.py`
- `scripts/agent/orchestrator.py`
- `tests/agent/test_orchestrator_bg_failure_threshold.py`

## Required Changes
- Remove the four unused parameters of `AuditEventEmitter` and one of the two `format_session_id` definitions.
- Remove `ctx`, `on_discard`, `register`, and `_identities` from `BgTaskMonitor`; correct its class docstring.
- Update the `Orchestrator` construction calls and the affected tests.

## Constraints
- Audit event content, failure counting, threshold notification, and log text must not change.

## Acceptance Criteria
- `rg -n '_on_first_turn' scripts/agent/audit_event_emitter.py` and `rg -n '_identities' scripts/agent` return nothing.
- Typed-task grouping, instance, session, and generation are still tested through `bind_task_identity`.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Changes to `ConversationStateManager` or `LlmTurnExecutor` callbacks.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Refactor only; keep behavior assertions in tests.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164426
- **Related target files**: scripts/agent/audit_event_emitter.py, scripts/agent/bg_task_monitor.py, scripts/agent/orchestrator.py, tests/agent/test_orchestrator_bg_failure_threshold.py
