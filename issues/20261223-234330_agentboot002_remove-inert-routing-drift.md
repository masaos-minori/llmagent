# Remove the startup routing_drift stage that can never report

## Priority
Medium

## Summary
The config-stage routing drift check runs before tool discovery, so its input is always empty.

## Background
- `check_config` runs before `_discover_tools`, the only assignment of `runtime_tools`, so `check_routing_safety_tiers` returns an empty list.
- `rg -n check_routing_safety_tiers scripts tests config deploy docs tools` shows one production call.

## Problem
A safety check appears to exist at startup but cannot fire.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Remove the stage and its wrapper. Do not move it after discovery: tools of unreachable optional servers would become fatal. Record in the documentation which checks cover routing drift and safety tiers.

## Target Files or Areas
- `scripts/agent/startup_validation.py`

## Required Changes
- Remove the `routing_drift` stage and `check_routing_safety_tiers`.
- Remove `check_tool_safety_tiers` in `shared/tool_routing_validation.py` if nothing else in production uses it.
- Update the startup tests and documents that describe the stage.

## Constraints
- Before removal, confirm that the ADR-004 invariants mentioning routing drift and safety tier are covered by discovery ownership checks and the strict tier builder; if not, stop and report.

## Acceptance Criteria
- No production reference to the stage remains.
- Startup results are unchanged for every configuration.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update the startup documents that list the stage.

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
- **Generated at**: 20261223-234330
- **Related target files**: `scripts/agent/startup_validation.py`
