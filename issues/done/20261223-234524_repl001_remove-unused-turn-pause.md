# Remove the never-enabled background-failure turn pause

## Priority
Low

## Summary
The orchestrator's pause on critical background failure has no way to be enabled.

## Background
- The only production construction, in `startup_component_init.py`, does not pass `pause_on_critical_failure`; `rg pause_on_critical scripts config deploy` hits only `orchestrator.py` and `bg_task_monitor.py`.
- `Orchestrator._tracer`, `_on_first_turn`, and `_pause_on_critical_failure` are assigned and not read.
- `OutputTag.WORKFLOW` is used only by the blocked-turn message, so it becomes unused with that block.

## Problem
An unreachable branch sits in the turn path.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the flag, the pause state, the turn block, and the unread attributes; keep failure counting and notification.

## Target Files or Areas
- `scripts/agent/orchestrator.py`
- `scripts/agent/bg_task_monitor.py`
- `scripts/agent/output_tags.py`

## Required Changes
- Remove the pause flag, state, and blocked-turn handling.
- Remove the unread attributes and the `OutputTag.WORKFLOW` member.
- Update the tests and the diagram and bullets that describe pausing.

## Constraints
- Failure counting and user notification must be unchanged.

## Acceptance Criteria
- `rg pause_on_critical scripts tests docs` finds nothing.
- Background-failure notification tests pass.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/23_agent/agent_03_01_*` pause bullets, heading, and diagram, and the two pause sentences in `docs/23_agent/agent_02_runtime-architecture.md`.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234524
- **Related target files**: `scripts/agent/orchestrator.py`, `scripts/agent/bg_task_monitor.py`
