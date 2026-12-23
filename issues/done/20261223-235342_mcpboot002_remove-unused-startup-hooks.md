# Remove unused startup-flow extension points

## Priority
Low

## Summary
The startup flow defines hooks and stages that no server uses.

## Background
- Server modules pass only `declared_tools` and `server_checks`; three stages are never executed and `StageOutcome` is local.

## Problem
Unused surface in the security startup flow.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Keep the common checks and `server_checks`; drop the rest.

## Target Files or Areas
- `scripts/shared/security/startup_flow.py`

## Required Changes
- Remove the `schema_checks`, `dependency_checks`, `tool_capability_checks`, and `policy_version` parameters, the `StartupStage` enum, `EXECUTED_STAGES`, and `StageOutcome`.
- Keep the check ids, stage names in messages and log lines, and the posture `policy_version` field.
- Update the flow tests.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- Gate outcomes are unchanged for every server.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
None found.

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
- **Generated at**: 20261223-235342
- **Related target files**: `scripts/shared/security/startup_flow.py`
