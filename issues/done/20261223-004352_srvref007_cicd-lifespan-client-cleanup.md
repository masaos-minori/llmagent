# Close the CI/CD HTTP client when lifespan startup fails

## Priority
Low

## Summary
`cicd_server._lifespan` creates the shared client, then builds the service and runs the probe outside the `try` that closes it.

## Background
Verification (2026-12-23, adversarial re-check): Confirmed. The client is created, `build_service()` and `run_read_permission_probe()` run before the `try`. The probe handles `httpx.HTTPError` only. The impact stays small, as stated, so Low is correct. No existing decision requires the current order; `tests/mcp_servers/cicd/test_cicd_lifecycle.py` covers normal startup and shutdown only.

## Problem
`Explicit in code`: `_http_client = httpx.AsyncClient(...)`, `build_service(...)` and `run_read_permission_probe(...)` precede `try: yield finally: aclose()`. An exception from the build, or a non-`httpx` exception from the probe, leaves the client open.

## Reason for Change
Resource ownership should be structural. The impact is small because a failed startup ends the process.

## Implementation Intent
Own the client with `async with` or move the build and probe inside the `try`.

## Target Files or Areas
- `scripts/mcp_servers/cicd/cicd_server.py`
- `tests/mcp_servers/cicd/test_cicd_lifecycle.py`

## Required Changes
- Restructure the lifespan so every exit path closes the client.
- Add a test where the service build raises.

## Constraints
- The globals `_http_client`, `_service`, `_probe_outcome` are read by tests; keep their names.

## Acceptance Criteria
- The client is closed when the build or the probe raises.

## Testing Expectations
- Run `ruff`, `mypy`, `PYTHONPATH=scripts lint-imports`, and `pytest tests/mcp_servers tests/shared`.

## Documentation Impact
N/A: no documentation change is expected

## Out of Scope
- Probe policy.

## Dependencies
- `issues/20261223-004355_srvref010_merge-cicd-service-init.md` edits the same module; do this issue first.
- `issues/20261223-004353_srvref008_cicd-posture-backend-branch.md`, `issues/20261223-004347_srvref002_server-key-config-literals.md`: same file, not in parallel.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Small structural change only.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-004352
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/test_cicd_lifecycle.py`
