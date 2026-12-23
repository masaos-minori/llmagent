## Goal
- The CI/CD lifespan closes its shared HTTP client on every exit path, including a failed startup.

## Priority
Low

## Scope
- **In-Scope**: The structure of `_lifespan` in `cicd_server.py` and tests for a failing service build and a failing probe.
- **Out-of-Scope**: Probe policy, the module globals' names, and the service factory.
- **Dependencies**: The srvref008, srvref002 and srvref010 Issues edit the same module and are planned after this one.

## Background
`_lifespan` creates the client, then builds the service and runs the probe before the `try` that closes the client. The probe handles `httpx.HTTPError` only.

## Problem
An exception from the build, or a non-`httpx` exception from the probe, leaves the client open.

## Reason for Change
Resource ownership should be structural; the impact is small because a failed startup ends the process.

## Implementation Intent
Own the client with `async with`.

## Requirements
- `REQ-001`: The client is closed when `build_service` or `run_read_permission_probe` raises, and the exception propagates unchanged.
- `REQ-002`: The globals `_http_client`, `_service` and `_probe_outcome` keep their names, and normal startup and shutdown behave as before.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Modify: add one test where `build_service` raises and one where the probe raises a non-`httpx` error, asserting the client is closed. | Only normal startup and shutdown are covered. | REQ-001 / AC-1 | `class TestLifespanOwnership` has no failure case (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify: put the build, the probe and the `yield` inside an `async with` block that owns the client, and remove the explicit `aclose` `try` block. | Startup work runs outside the block that closes the client. | REQ-001, REQ-002 / AC-1, AC-2 | `_http_client = httpx.AsyncClient(timeout=30.0)` followed by `build_service`, the probe and then `try:` with `await _http_client.aclose()` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/cicd/cicd_service_init.py` | `build_service` receives the client and never closes it. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): The two new tests fail on the current code and pass after the change.
- `AC-2` (REQ-002): `uv run pytest tests/mcp_servers tests/shared` passes with no existing test changed.

## Tests
- `REQ-001`: enter `_lifespan` with a raising stub, expect the exception, assert `_http_client.is_closed`; restore globals with the existing `lifespan_state` fixture.
- `REQ-002`: existing lifespan tests.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- `async with` on `httpx.AsyncClient` calls the same close as `aclose()`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: two files, no interface change. `async with` is chosen over widening the `try`, because it binds ownership to construction. Plan-time probe (checked in Step 3): with a raising `build_service` the client stays open.

## Implementation steps
1. **Phase 1: Add the failure tests**
   - [ ] Add the two tests to `tests/mcp_servers/cicd/test_cicd_lifecycle.py` and confirm they fail (REQ-001).
2. **Phase 2: Restructure the lifespan**
   - [ ] Change `_lifespan` in `scripts/mcp_servers/cicd/cicd_server.py` (REQ-001, REQ-002).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/cicd/cicd_server.py` (REQ-002).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/cicd/cicd_server.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: lifespan-fix | **Phases**: 1, 2 | **Reason**: the new tests fail until the change lands

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Unit | probe: enter `_lifespan` with a raising `build_service` | Client closed | Client not closed |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The test leaks the module globals into other tests. → **Mitigation**: Use the existing `lifespan_state` fixture.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add two tests | Completed | — | 20261223-161411 |  |
| 2 | Use async with | Completed | — | 20261223-161411 |  |
| 3 | Run the checks | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-161309_2_scripts_mcp_servers_cicd_cicd_server.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004352_srvref007_cicd-lifespan-client-cleanup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024733
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/cicd/test_cicd_lifecycle.py`, `scripts/mcp_servers/cicd/cicd_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Acceptance Criteria | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-001 | Issue Acceptance Criteria | `scripts/mcp_servers/cicd/cicd_server.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |
| REQ-002 | Issue Constraints | `scripts/mcp_servers/cicd/cicd_server.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/cicd/test_cicd_lifecycle.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-161309 -->
