# Remove the startup routing_drift stage that can never report

## Priority
Medium

## Summary
The config-stage routing drift check runs before tool discovery, so its input is always empty.

## Background

- `check_config` runs before `_discover_tools`, the only production assignment of `runtime_tools`, so `check_routing_safety_tiers` returns an empty list.
- `rg -n check_routing_safety_tiers scripts tests config deploy docs tools` shows one production call.
- `check_tool_safety_tiers` in `shared/tool_routing_validation.py` is also called by `verify_tool_safety_tiers` in the same module and is cited by MCP documentation, so it stays.
- Coverage after removal: `validate_tool_schema_v2` rejects an entry without a declared `agent_safety_tier` (FATAL for a required server, otherwise the tool is not registered), and discovery reports live routing drift as FATAL.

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
- Keep `check_tool_safety_tiers`; `verify_tool_safety_tiers` uses it.
- Delete `tests/agent/services/test_routing_drift.py` and its line in `tools/test_taxonomy_baseline.txt`; update the other startup tests that patch or assert the stage.
- Update the startup documents, `mcp_03_02_tool-registry.md` (which names a nonexistent caller module), the registry manifest, and the generated reference.

## Constraints
- Before removal, confirm that the ADR-004 invariants mentioning routing drift and safety tier are covered by discovery ownership checks and the strict tier builder; if not, stop and report.

## Acceptance Criteria
- No production reference to the stage remains.
- Startup results are unchanged for every configuration.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact

Update `agent_10_01`, `agent_10_04`, `mcp_03_02_tool-registry.md`, and the generated reference; record which checks cover routing drift and safety tiers.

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
