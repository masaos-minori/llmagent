# Remove unused routing validation wrappers and registry methods

## Priority
Low

## Summary
Production uses only two routing validation functions; the rest are reached by tests.

## Background
- `verify_routing_against_live`, `verify_tool_safety_tiers`, `verify_unknown_tool_safety_tiers`, the outcome types, `check_unknown_tool_safety_tiers`, and the registry `get_servers` and `validate_tool_names_match` have no production caller.
- `check_tool_safety_tiers` loses its only production caller (`check_routing_safety_tiers`) with agentboot002, so it is removed too; the producer-declaration coverage in `tests/shared/test_tool_safety_tiers.py` (cited by ADR-003) is kept as a direct comparison in that test.

## Problem
Unused surface around a safety mechanism invites wrong assumptions about what is checked.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the unused members and their tests; keep `validate_routing_against_live`.

## Target Files or Areas
- `scripts/shared/tool_routing_validation.py`
- `scripts/shared/tool_registry.py`

## Required Changes
- Delete the unused functions, types, and methods.
- Update tests, docstrings, and documents.

## Constraints
- Check ADR-003 wording before removal; stop if it requires a listed function.

## Acceptance Criteria
- Only production-used validators remain.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/22_mcp/mcp_03_02_*`, `mcp_05_03`, `docs/40_shared/shared_02_02_*`, `shared_03_02_*`, and the `shared/tool_metadata.py` docstring.

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
Implement after agentboot002, which removes the last production caller of `check_tool_safety_tiers` (the function itself stays until this issue) and edits `mcp_03_02`.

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
- **Generated at**: 20261223-234826
- **Related target files**: `scripts/shared/tool_routing_validation.py`, `scripts/shared/tool_registry.py`
