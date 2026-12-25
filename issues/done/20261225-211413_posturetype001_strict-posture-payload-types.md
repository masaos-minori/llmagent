# Parse the published security posture with strict types

## Priority
Low

## Summary
`SecurityPosture.from_dict` coerces values from another process, so `"validated": "false"` reads as True.

## Background
`agent.services.posture_validator` rebuilds the posture from the `/health` `security` block; the sibling `parse_health_body` refuses wrong types.

## Problem
- `SecurityPosture.from_dict` uses `bool(data["validated"])`, `bool(data["ready"])` and `str(...)` for text fields; `SecurityCheckResult.from_dict` also uses `str(...)`.

## Reason for Change
A gate input should not accept a malformed payload as a pass.

## Implementation Intent
Require `bool` and `str` and raise `ValueError` naming the key, which the validator already turns into a rejection.

## Target Files or Areas
- `scripts/shared/security/posture_contract.py`
- `scripts/shared/security/result_dto.py`
- `tests/shared/test_security_posture_contract.py`
- `tests/shared/test_security_result_dto.py`

## Required Changes
- Replace the coercions with type checks.
- Add wrong-type cases.

## Constraints
Payloads produced by `to_dict()` parse identically.

## Acceptance Criteria
- A string or integer in `validated` / `ready` raises `ValueError`.
- A non-string text field raises `ValueError`.

## Testing Expectations
`uv run pytest tests/shared tests/agent`, ruff, mypy.

## Documentation Impact
N/A: no documented behaviour changes.

## Out of Scope
- Reason-code vocabulary and posture validation rules.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not echo offending values in messages.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-211413
- **Related target files**: `scripts/shared/security/posture_contract.py`, `scripts/shared/security/result_dto.py`, `tests/shared/test_security_posture_contract.py`, `tests/shared/test_security_result_dto.py`
