## Goal
- `McpServerStarter` has no unreachable service guard and no unread return value.

## Priority
Low

## Scope
- **In-Scope**: Remove `_require_mcp_services`, make `start_servers` return `None`, drop `_spawned_subprocesses`, and update the tests that read them.
- **Out-of-Scope**: Start order, stagger, retry, interruption, and health verification.
- **Dependencies**: Follows the predicate Plan (startref008), which edits the same module.
  - **Depends on**: plans/20261223-013754_startref008_subprocess-predicate-duplication.md | phase all | same starter module; the predicate change lands first

## Background
The lifecycle manager became the termination owner in an earlier change (archived issue star001).

## Problem
`AppServices.__init__` rejects a `None` `tools` or `lifecycle`, so the guard is reachable only with a mock. `StartupOrchestrator.run` ignores the return of `start_servers`.

## Reason for Change
The guard and the list suggest that services can be partially built and that the caller owns processes.

## Implementation Intent
Delete both, and move test assertions to lifecycle calls and state.

## Requirements
- `REQ-001`: `_require_mcp_services` and its two calls are removed, with the two tests that exercise it.
- `REQ-002`: `start_servers` returns `None` and `_spawned_subprocesses` is removed.
- `REQ-003`: Tests that read the return value or list assert on lifecycle manager calls or state instead.
- `REQ-004`: Start order, stagger, retry, and interruption behavior are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify the starter: delete the guard, the list, and the return value. | Both are dead. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/startup_mcp_starter.py` `def _require_mcp_services(`, `self._spawned_subprocesses`, `-> list[subprocess.Popen]` (checked in Step 2) | `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py` | Verified |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify: delete the two guard tests and rewrite the assertions on the return value and list. | They read removed members. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `tests/agent/test_startup_mcp_lifecycle.py` `test_tools_service_none_raises`, `test_lifecycle_service_none_raises`, `assert result == [retried_proc]`, `_spawned_subprocesses == []` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify the real-router case to drop the return value assertion. | It reads the removed return value. | `REQ-003` / `AC-2` | `tests/agent/test_startup_mcp_starter.py` `assert started == [proc]` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context.py` | `AppServices.__init__` rejects `None` required services. | `REQ-001` |
| `scripts/agent/startup.py` | Ignores the return of `start_servers`. | `REQ-002` |
| `tests/agent/test_startup_rollback.py` | Only mocks a return value; no change, although the Issue lists it. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg` finds no `_require_mcp_services`.
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`): Starter, lifecycle-startup, and rollback tests pass, with retry cases asserting the number of lifecycle start calls.

## Tests
- `REQ-003`: Rewrite the retry-success and no-process cases to assert lifecycle start call counts.
- `REQ-004`: Existing stagger, retry, shutdown-event, and health cases.

## Documentation Impact
N/A: no document describes the return value or the guard; the generated reference lists only the class.

## Assumptions
- `StartupOrchestrator` is the only production caller of `start_servers`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: changes the return type of a public method.
- The `proc is not None` check stays, because it decides the stagger timestamp.
- Consumer scan (`rg`): the return value and list are read only by tests.

## Implementation steps
1. **Phase 1: Starter**
   - [ ] Remove them and the unused import (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/startup_mcp_starter.py`).
2. **Phase 2: Tests**
   - [ ] Delete the guard tests and rewrite assertions (`REQ-001`, `REQ-003`; `tests/agent/test_startup_mcp_lifecycle.py`).
   - [ ] Drop the return assertion (`REQ-003`; `tests/agent/test_startup_mcp_starter.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `tests/agent/test_startup_mcp_lifecycle.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/startup_mcp_starter.py`).

### Release units
**Unit**: starter return value | **Phases**: 1, 2 | **Reason**: the tests read the removed members until both change

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Starter | Unit | `uv run pytest tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_rollback.py` | All pass | Pass (starter and lifecycle-startup modules within 519 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A test rewrite weakens the retry coverage. → **Mitigation**: Assert the call count and resulting state, not only the absence of an exception.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the guard and list | Completed | — | 20261223-131350 |  |
| 2 | Assert on lifecycle calls | Completed | — | 20261223-131350 |  |
| 3 | Validate and hand off | Completed | — | 20261223-131350 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124348_01_scripts_agent_startup_mcp_starter.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002429_startref009_mcp-starter-dead-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013759
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-004 | Constraints | `scripts/agent/startup_mcp_starter.py` | 1, 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_startup_mcp_lifecycle.py` | 2, 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Explicit in issue |
| REQ-003 | Implementation Intent | `tests/agent/test_startup_mcp_lifecycle.py` | 2, 3 | AC-1, AC-2 | `tests/agent/test_startup_mcp_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `tests/agent/test_startup_mcp_starter.py` | 2 | AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124348 -->
