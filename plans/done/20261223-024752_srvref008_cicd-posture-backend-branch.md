## Goal
- The pre-bind CI/CD posture build passes `None` for the backend and no longer reads `_service`.

## Priority
Low

## Scope
- **In-Scope**: The backend argument and docstring of `_build_security_posture`, and one test.
- **Out-of-Scope**: `validate_cicd_security`, its backend branch, and any post-lifespan posture recheck.
- **Dependencies**: Runs after the srvref007 Plan, which restructures the lifespan in the same module. The srvref002 and srvref010 Issues are planned after this one.
  - **Depends on**: plans/20261223-024733_srvref007_cicd-lifespan-client-cleanup.md | phase all | both edit `scripts/mcp_servers/cicd/cicd_server.py`

## Background
The posture is built once at import, while `_service` is assigned only in the lifespan, so the builder always passes `None` in production.

## Problem
The non-`None` branch never runs and the expression reaches into the private `_backend`.

## Reason for Change
The code reads as if backend availability were checked at startup.

## Implementation Intent
Pass `None` explicitly and say so in the docstring.

## Requirements
- `REQ-001`: `_build_security_posture` passes `None` as the backend and does not read `_service`.
- `REQ-002`: The posture check ids and the fingerprint are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Modify: add a test that rebuilds the posture with `_service` set to an object whose attribute access fails. | No test pins that the builder ignores the service. | REQ-001 / AC-1 | `_posture_with` rebuilds through `cicd_server._build_security_posture()`; no case sets `_service` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: replace the conditional backend expression with `None` and adjust the docstring of `_build_security_posture`. | It reads a private attribute of a service that does not exist yet. | REQ-001, REQ-002 / AC-1, AC-2 | `_service._backend if _service is not None else None` inside `_build_security_posture` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | `validate_cicd_security` accepts `None` and reports the backend check as not applicable. | REQ-002 |
| `tests/mcp_servers/cicd/test_cicd_security_validation.py` | Covers the backend branch directly and stays unchanged. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): The new test fails on the current code and passes after the change.
- `AC-2` (REQ-002): The existing posture, fingerprint and security-validation tests pass unchanged.

## Tests
- `REQ-001`: `monkeypatch.setattr(cicd_server, "_service", object())` then build the posture; `object()` has no `_backend`, so the current code raises inside the check.
- `REQ-002`: existing `tests/mcp_servers/cicd` tests.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- The validation flow never raises, so the new test asserts that the `server.backend_available` check is published as `not_applicable`, not that an exception escapes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: two files, no interface change; the parameter of `validate_cicd_security` stays for its own tests.

## Implementation steps
1. **Phase 1: Add the test**
   - [ ] Add the test to `tests/mcp_servers/cicd/test_cicd_health_posture.py` and confirm it fails on the current code (REQ-001).
2. **Phase 2: Pass None**
   - [ ] Change `_build_security_posture` in `scripts/mcp_servers/cicd/cicd_server.py` (REQ-001, REQ-002).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/cicd/cicd_server.py` (REQ-002).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/cicd/cicd_server.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: backend-arg | **Phases**: 1, 2 | **Reason**: the new test fails until the change lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Builder search | Static | `rg -n '_service\._backend' scripts/mcp_servers/cicd/cicd_server.py` | No match | 1 match |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The new test passes for the wrong reason because the flow swallows errors. → **Mitigation**: Assert the published status of `server.backend_available` and confirm the test fails first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add builder test | Completed | — | 20261223-161603 |  |
| 2 | Change the builder | Completed | — | 20261223-161603 |  |
| 3 | Run the checks | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-161431_2_scripts_mcp_servers_cicd_cicd_server.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004353_srvref008_cicd-posture-backend-branch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024752
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/cicd/test_cicd_health_posture.py`, `scripts/mcp_servers/cicd/cicd_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Acceptance Criteria | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Explicit in issue |
| REQ-001 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_server.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/cicd/cicd_server.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_health_posture.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-161431 -->
