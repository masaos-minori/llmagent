## Goal
The pre-bind posture build passes `None` for the backend and does not read `_service` (REQ-001, REQ-002).

## Scope
**Release unit**: backend-arg
- In scope: `scripts/mcp_servers/cicd/cicd_server.py`.
- Out of scope: `validate_cicd_security` and its backend branch.

## Assumptions
- srvref007 is implemented, so `_lifespan` already owns the client with `async with`; this change touches only `_build_security_posture`.
- The validation flow never raises, so the new test asserts that `server.backend_available` is published as `not_applicable`, not that an exception escapes.

## Design decisions
- Pass `None` explicitly as the backend and say so in the docstring; the parameter of `validate_cicd_security` stays for its own tests.

## Alternatives considered
N/A: the Plan keeps the parameter, which the validation tests use.

## Implementation
### Target file
`scripts/mcp_servers/cicd/cicd_server.py`

### Procedure
Replace the conditional backend expression in `_build_security_posture` with `None` and adjust its docstring.

### Method
Edit the file.

### Details
- In the `validate_cicd_security(...)` call replace `_service._backend if _service is not None else None` with `None`.
- Docstring: state that the posture is built at import, before the lifespan builds the service, so the backend argument is always `None` and `server.backend_available` is reported `not_applicable`; keep the sentence about the reachability dimension coming from the lifespan probe.
- Check ids and the fingerprint are untouched.

### Companion test files
- `tests/mcp_servers/cicd/test_cicd_health_posture.py`
  - Procedure: Add a test next to `test_backend_availability_is_published_as_not_applicable`: set `cicd_server._service` to `object()` with `monkeypatch.setattr`, rebuild with `_posture_with(monkeypatch)`, and assert that the check with id `server.backend_available` has status `not_applicable`. Run it before the source change to confirm it fails (the current code reads `_service._backend`).
  - Validation: `uv run pytest tests/mcp_servers/cicd/test_cicd_health_posture.py -q -p no:randomly`: pass; the new test fails on the unchanged source.

## Compatibility considerations
The posture published today already has `not_applicable` for the backend check.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/cicd -q -p no:randomly -n logical`: pass.
- `uv run mypy scripts/mcp_servers/cicd/cicd_server.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: `_service` is not read by the builder; check ids and fingerprint unchanged.

## Out of Scope
- `validate_cicd_security` and its backend branch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161603 | 20261223-161603 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-161603 | 20261223-161603 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161603 | 20261223-161603 | Implemented; tests pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-004353_srvref008_cicd-posture-backend-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024752_srvref008_cicd-posture-backend-branch.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161431
- **Related target files**: `scripts/mcp_servers/cicd/cicd_server.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`
