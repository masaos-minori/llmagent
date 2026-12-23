# Remove the unreachable backend argument from the CI/CD posture build

## Priority
Low

## Summary
The pre-bind posture build reads the private backend of a service that does not exist yet.

## Background
`Explicit in code`: `_security_posture = _build_security_posture()` runs at import, while `_service` is assigned only in the lifespan. The builder passes `_service._backend if _service is not None else None` to `validate_cicd_security`. The docstring states the backend check is `not_applicable` at this stage.

Verification (2026-12-23, adversarial re-check): Confirmed. `_security_posture` is built once at import, before any lifespan, so production always passes `None`. `validate_cicd_security(None, ...)` reports `server.backend_available` as `not_applicable`; the fingerprint comes from the config view and does not depend on the argument. Tests call `_build_security_posture()` again (`test_cicd_health_posture.py`, `test_cicd_lifecycle.py::test_probe_failure_reaches_health_as_a_dependency`) but none sets up `_service` to assert the backend check; `tests/mcp_servers/cicd/test_cicd_security_validation.py` covers the backend branch directly.

## Problem
In production the non-`None` branch never runs, and the expression reaches into a private attribute.

## Reason for Change
It reads as if backend availability were checked at startup.

## Implementation Intent
Pass `None` explicitly, keeping the parameter of `validate_cicd_security` for its own tests.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_server.py`
- `tests/mcp_servers/cicd/`

## Required Changes
- Pass `None` and adjust the docstring.

## Constraints
- The posture check ids and fingerprint must be unchanged.

## Acceptance Criteria
- The builder does not read `_service`.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Adding a post-lifespan posture recheck.

## Dependencies
- `issues/20261223-004352_srvref007_cicd-lifespan-client-cleanup.md` and `issues/20261223-004355_srvref010_merge-cicd-service-init.md` edit the same module; do not run in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not change `validate_cicd_security`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004353
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/`
