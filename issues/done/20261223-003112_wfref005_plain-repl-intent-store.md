# Remove the plain-REPL intent store wiring that no tool execution uses

## Priority
Low

## Summary
The process-lifetime recorder wired at startup is replaced by workflow activation before any tool runs.

## Background
`plans/done/20261120-222144_mcpdl001_approval-grant-intent.md` (REQ-007, AC-5) added this wiring so that a plain REPL session (no workflow) could persist intent rows. The workflow engine is mandatory, so every tool round now runs inside an activated workflow.

Verification 2026-12-23: **Confirmed**.
- The only caller of `execute_all_tool_calls` is `LLMTurnRunner`, built only by `LlmTurnExecutor`, which only the workflow adapter calls. No command executes recorded tool calls; the approval dry-run calls `tools.execute` directly and records nothing.
- `_activate_workflow` overwrites the recorder and task id and `deactivate_workflow` sets both to `None`, so after the first turn the wiring could not serve a non-workflow path even if one existed.
- The only visible effect is the `repl-session-*` task id on events emitted before the first activation (for example the first `turn_start`).
- Removal supersedes mcpdl001 REQ-007 / AC-5.

## Problem
`factory._wire_plain_repl_intent_store` sets `ctx.workflow.tool_call_recorder` and a session task id. All turns go through the workflow adapter, whose activation overwrites both and whose deactivation sets them to `None` (Explicit in code). The observable remainder is that the first turn-start audit event carries the placeholder task id, and a `workflow.sqlite` connection stays open for the process lifetime.

## Reason for Change
Dead wiring with its own shutdown step and tests, which also suggests a non-workflow execution path.

## Implementation Intent
Remove the wiring, `AppServices.session_intent_close` and the shutdown step.

## Target Files or Areas
- `scripts/agent/factory.py`
- `scripts/agent/context.py`
- `scripts/agent/resource_shutdown_coordinator.py`
- `tests/agent/test_agent_factory.py`
- `tests/agent/test_resource_shutdown_coordinator.py`

## Required Changes
- Remove the wiring, field, shutdown step and tests.

## Constraints
N/A: no constraint beyond preserving existing behavior

## Acceptance Criteria
- Every tool call that records intent still has a recorder.
- No workflow database connection is opened only for the placeholder.

## Testing Expectations
Factory, shutdown and tool-runner tests.

## Documentation Impact
None expected: `agent_06_01` already describes only the adapter's recorder.

## Out of Scope
Workflow activation behavior.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-run the caller search for `execute_all_tool_calls` before removal; stop if a non-workflow tool path has appeared.

## Traceability
- **Workflow phase**: `python-code-review`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003112
- **Related target files**: `scripts/agent/factory.py`, `scripts/agent/context.py`, `scripts/agent/resource_shutdown_coordinator.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_resource_shutdown_coordinator.py`
