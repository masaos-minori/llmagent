# Replace the hardcoded log path in `services/routing_drift.py` with `AGENT_LOG_PATH`

## Priority
Low

## Summary
`scripts/agent/services/routing_drift.py` constructs its logger with the hardcoded path `/opt/llm/logs/agent.log` instead of `AGENT_LOG_PATH` from `shared.logger`, which every comparable module uses.

## Background
`Explicit in code`: the module-level logger line is a literal path. Other agent modules (e.g. `agent/shared/retry_helper.py`) read `AGENT_LOG_PATH` from `shared.logger` (`Confirmed by repository evidence`).

## Problem
The module writes to a fixed production path regardless of the configured log location, so test environments and non-default deployments misdirect its output (`Explicit in code`, Confidence High).

## Reason for Change
Silent divergence from the repository logging convention; a one-line fix that prevents a class of test/operational drift.

## Implementation Intent
Use `AGENT_LOG_PATH` like the other modules; no behavior change otherwise.

## Target Files or Areas
- `scripts/agent/services/routing_drift.py`

## Required Changes
- Replace the hardcoded path with `AGENT_LOG_PATH` from `shared.logger`.

## Constraints
- Respect the import-layer contract (`services` importing `shared` is allowed per `.importlinter`).

## Acceptance Criteria
- The module has no hardcoded log path; the logger resolves through `AGENT_LOG_PATH`.

## Testing Expectations
Existing tests for routing drift keep passing; optionally assert the resolved path in a redirected-log-path test setup.

## Documentation Impact
None beyond keeping module comments consistent.

## Out of Scope
Any change to the drift detection logic itself.

## Dependencies
None.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Single-line change; do not restructure the module.

## Traceability
- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-215114
- **Related target files**: `scripts/agent/services/routing_drift.py`
