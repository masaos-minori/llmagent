# Make startup readiness report its errors through one path

## Priority
Medium

## Summary
Startup calls a readiness wrapper that raises on errors, so the per-error fatal loop behind it never runs.

## Background
- `check_readiness` in `services/mcp_health.py` raises `RuntimeError` when `result.errors` is non-empty; `_check_service_readiness` in `startup_validation.py` then loops over `result.error_messages()`, which is unreachable.
- `rg -n 'check_readiness|check_service_health' scripts tests docs` shows startup as the only production caller.
- `check_service_health` keeps a `gates=None` self-probe that only former callers used.

## Problem
Errors reach the pipeline only through a broad exception handler, and the intended path is dead.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Call the health check directly, report each error as a fatal with the existing remediation text, and remove the wrapper and the optional self-probe.

## Target Files or Areas
- `scripts/agent/services/mcp_health.py`
- `scripts/agent/startup_validation.py`

## Required Changes
- Remove `check_readiness` and make `gates` required on `check_service_health`.
- Add one fatal per error, keeping the remediation text.
- Update the tests that patch the removed function.

## Constraints
- Required-service and Safety/Integrity failures must still stop startup.

## Acceptance Criteria
- A required-service failure still stops startup and names the service and remediation.
- No production or test reference to `check_readiness` remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact
Update `docs/` mentions of the removed function, including the ADR that names it, and regenerate the reference.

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
- **Generated at**: 20261223-234329
- **Related target files**: `scripts/agent/services/mcp_health.py`, `scripts/agent/startup_validation.py`
