# Give the mdq health probe result a named type and one posture builder call

## Priority
Low

## Summary
mdq passes its probe result as a 7-element tuple that is unpacked positionally in two places.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The two unpack sites are `mdq_server.py` (import-time posture) and `health_check.check_health`. `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` also imports the private `_collect_dependencies`. Both modules are well under the 32768 B limit.

## Problem
`Explicit in code`: `HealthProbe` in `mdq/health_check.py` is a `tuple` alias with seven elements; both the import-time posture build in `mdq_server.py` and `check_health` call the private `_collect_dependencies`, unpack all seven values and call `build_mdq_posture`.

## Reason for Change
Positional unpacking of same-typed booleans is easy to get wrong when a value is added.

## Implementation Intent
Turn `HealthProbe` into a frozen dataclass and add one helper that builds the posture from it.

## Target Files or Areas
- `scripts/mcp_servers/mdq/health_check.py`
- `scripts/mcp_servers/mdq/mdq_server.py`
- `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`

## Required Changes
- Define the dataclass.
- Make the two call sites use one helper and a public probe function name.

## Constraints
- `/health` body and posture fingerprint must be unchanged.

## Acceptance Criteria
- No positional unpacking of the probe result remains.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- What the probe checks.

## Dependencies
- `issues/20261223-004347_srvref002_server-key-config-literals.md` and `issues/20261223-004346_srvref001_server-startup-wiring.md` also edit `mdq_server.py`; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep module size under the limit; do not move probe logic.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004354
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`
