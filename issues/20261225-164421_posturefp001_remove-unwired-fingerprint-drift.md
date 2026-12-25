# Remove the unwired posture fingerprint drift code

## Priority
Medium

## Summary
Remove `compare_fingerprint`, `reset_fingerprint_state`, and their module state from the posture validator.

## Background
`implementations/done/20261016-073146_18_scripts_agent_services_mcp_health.py.md` records that the drift comparison is not consumed by the health path and is meant for shadow rows. No consumer was added.

## Problem
`Explicit in code`: `rg -n 'compare_fingerprint|reset_fingerprint_state' scripts` matches only `agent/services/posture_validator.py`; the other callers are in `tests/agent/services/test_posture_validator.py`. `agent/services/mcp_health.py` imports only the parsing side. The module docstring still says the function reports drift between probes.

## Reason for Change
The code reads as an active security check although nothing runs it. It also keeps unused process-global state and a lock.

## Implementation Intent
Delete the unused functions and state and their tests, and correct the module docstring.

## Target Files or Areas
- `scripts/agent/services/posture_validator.py`
- `tests/agent/services/test_posture_validator.py`

## Required Changes
- Remove `compare_fingerprint`, `reset_fingerprint_state`, `_last_fingerprints`, `_fingerprint_lock`, and the `threading` import if nothing else uses it.
- Remove `TestCompareFingerprint` and its imports; correct both module docstrings.

## Constraints
- Posture parsing and validation behavior must not change.
- Keep the fingerprint field of `SecurityPosture` and `REASON_FINGERPRINT_MISMATCH` in `scripts/shared/`, which `mcp_health` still references.

## Acceptance Criteria
- `rg -n 'compare_fingerprint|_last_fingerprints' scripts tests` returns nothing.
- The remaining posture tests pass unchanged.

## Testing Expectations
`uv run ruff check scripts/ tests/`, `uv run ruff format --check scripts/ tests/`, `uv run mypy scripts/`, `PYTHONPATH=scripts uv run lint-imports`, and `uv run pytest tests/agent`.

## Documentation Impact
Regenerate the generated reference tables; `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` must pass.

## Out of Scope
- Wiring drift detection into health probes; that is a new behavior and needs its own issue.

## Dependencies
N/A: none

## Unresolved Questions
- Does the owner still want drift detection? If yes, close this issue and file a wiring issue instead.

## AI Implementation Instruction
Confirm the unresolved question with the owner before deleting.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164421
- **Related target files**: scripts/agent/services/posture_validator.py, tests/agent/services/test_posture_validator.py
