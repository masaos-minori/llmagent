# split the complex validation functions in shared and eventbus config

## Priority
Medium

## Summary
Reduce branching in the readiness derivation and config checks without changing behaviour.

## Background
Second, deeper pass of the non-agent code review requested by the repository owner.

## Problem
`ruff check --select C901,PLR0911,PLR0912` reports `derive_readiness` (17), `_capability_states` (11), `_check_capacity_keys` (11), `apply_field_rule` (10 returns), `eventbus` `load_config` (11) and `_check_delivery_limits` (12).

## Reason for Change
The finding was confirmed against the current source in this pass.

## Implementation Intent
Change only the responsibility named here, with a test for each behaviour that changes.

## Target Files or Areas
- `scripts/shared/mcp_health_contract.py`
- `scripts/shared/config_field_types.py`
- `scripts/shared/config_validator.py`
- `scripts/eventbus/config.py`

## Required Changes
- Extract prerequisite tallying and count validation from `derive_readiness`.
- Extract one-entry parsing from `_capability_states`.
- Extract per-key checking from `_check_capacity_keys`.
- Replace the `apply_field_rule` chain with a table.
- Extract type validation and env resolution from `load_config`; group the minimum checks in `_check_delivery_limits`.

## Constraints
Keep public signatures, messages and behaviour not named in Required Changes.

## Acceptance Criteria
- The listed functions pass C901, PLR0911 and PLR0912.
- Existing tests pass unchanged; error messages and check order are unchanged.

## Testing Expectations
Full test run; ruff, mypy.

## Documentation Impact
None.

## Out of Scope
Vocabulary, messages and defaults.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change minimal. Do not edit `scripts/agent/`; another session is changing it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-235806
- **Related target files**: `scripts/shared/mcp_health_contract.py`, `scripts/shared/config_field_types.py`, `scripts/shared/config_validator.py`, `scripts/eventbus/config.py`
