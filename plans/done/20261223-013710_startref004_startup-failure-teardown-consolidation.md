## Goal
- The confirm-or-retain teardown after a failed start exists once in the lifecycle manager, and the health checker uses only public members of the manager.

## Priority
Medium

## Scope
- **In-Scope**: One teardown method used by the three sites; public names for the manager members the health checker calls; retargeted tests.
- **Out-of-Scope**: Poll timings, readiness rules, termination semantics, and `SubprocessLauncher.handle_getpgid_failure()`.
- **Dependencies**: Follows the outcome fix (startref003).
  - **Depends on**: plans/20261223-013645_startref003_lifecycle-outcome-state-mismatch.md | phase all | the merged method must pass the real outcome, which that Plan fixes first

## Background
`HealthChecker.poll_until_ready` was extracted from the manager and receives the manager to call back into it.

## Problem
The shutdown and timeout branches of `poll_until_ready` and `_reterminate_recorded_failed_start` each terminate and then clean up and raise, or read the tail and raise unconfirmed. `HealthChecker` calls four private members of the manager.

## Reason for Change
A change to the teardown rule has to be made in several places, and one copy had already diverged.

## Implementation Intent
Add a public manager method that terminates and reports; move the termination helper into the manager; make the other two members the health checker needs public.

## Requirements
- `REQ-001`: One public manager method terminates with the no-masking rule, releases or retains the record, and raises on an unconfirmed exit; a flag selects whether a confirmed exit raises or returns.
- `REQ-002`: The three sites call that method, and `_terminate_for_startup_failure` no longer exists outside it.
- `REQ-003`: `HealthChecker` accesses no underscore-prefixed member of the manager and still does not import `http_lifecycle` at runtime.
- `REQ-004`: Startup-failure messages, outcomes, retained-record behavior, and the fall-through to a fresh launch are unchanged, and `_health_poll_until_ready` keeps its name.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Modify the manager: add the teardown method, rename `_raise_startup_failure` and `_mark_health_checked` to public names, and use the method in `_reterminate_recorded_failed_start`. | The rule is duplicated and private members are called from outside. | `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-3` | `scripts/agent/http_lifecycle.py` `_reterminate_recorded_failed_start`, `def _raise_startup_failure(`, `def _mark_health_checked(` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify the two failure branches and the early-exit and ready paths to call public manager members, and delete the termination helper. | They repeat the teardown and use private members. | `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/http_lifecycle_health_checker.py` `async def _terminate_for_startup_failure(`, `manager._stderr_log_manager.read_tail`, `manager._mark_health_checked` (checked in Step 2) | `tests/agent/test_http_lifecycle_health_check.py` | Verified |
| `tests/agent/test_http_lifecycle_integration.py` | Modify the confirmed failed-start release case to the public name. | It calls the renamed member. | `REQ-003` / `AC-3` | `tests/agent/test_http_lifecycle_integration.py` `mgr._raise_startup_failure("test", "boom", "")` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_http_lifecycle_health_check.py` | Drives the poll loop through `_health_poll_until_ready`. | `REQ-004` |
| `tests/agent/test_http_lifecycle.py` | Covers restart and failed-start behavior. | `REQ-004` |
| `tests/agent/test_startup_mcp_lifecycle.py` | Calls `_raise_startup_failure_unconfirmed`, which stays private. | `REQ-004` |
| `docs/10_adr/adr_02_02_004_mcp-server-process-isolation.md` | Cites `_health_poll_until_ready`. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): The terminate-then-report sequence appears once, in the manager method.
- `AC-2` (`REQ-003`): `rg -n 'manager\._' scripts/agent/http_lifecycle_health_checker.py` finds nothing and the module keeps its `TYPE_CHECKING`-only import.
- `AC-3` (`REQ-004`): Lifecycle and health-check tests pass, including the confirmed re-termination fall-through.

## Tests
- `REQ-001`, `REQ-002`, `REQ-004`: Existing failed-start, shutdown-during-poll, timeout, and re-termination cases.
- `REQ-003`: Search and `lint-imports`.

## Documentation Impact
N/A: internal restructuring; no document names the changed members, and public methods are not listed in the generated reference.

## Assumptions
- No test patches `_terminate_for_startup_failure` or `_mark_health_checked` (`rg` found none).
- The overlaps with the other lifecycle Plans (startref002, startref003, startref006) are compatible: they change statements that this Plan moves without changing their effect; implement this Plan after them or rebase the moved blocks.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: renames members that another module calls.

### Design decision
- Option chosen: a small public interface on the manager (`teardown_failed_start`, `raise_startup_failure`, `mark_health_checked`). The poll loop keeps its control flow, so existing tests keep their entry point.
- Alternative: the health checker returns why polling ended and the manager tears down. Rejected: it changes the loop contract and more tests for the same result.
- `_raise_startup_failure_unconfirmed` stays private; only the teardown method uses it.
- Method contract: inputs are the server key, process, reason, termination timeout, and `raise_on_confirmed`; it records the outcome; it returns only for a confirmed exit with `raise_on_confirmed=False`.
- Consumer scan (`rg`): renamed members are called only by the manager, the health checker, and one integration test.
- Predictable fallout check: `http_lifecycle.py` grows by moved lines and stays far below 32768 B.

## Implementation steps
1. **Phase 1: Manager**
   - [ ] Add the method, rename the two members, and use the method in re-termination (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/http_lifecycle.py`).
2. **Phase 2: Health checker**
   - [ ] Replace the branches and delete the helper (`REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/http_lifecycle_health_checker.py`).
3. **Phase 3: Tests**
   - [ ] Update the call (`REQ-003`; `tests/agent/test_http_lifecycle_integration.py`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/http_lifecycle.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/http_lifecycle_health_checker.py`).

### Release units
**Unit**: teardown interface | **Phases**: 1, 2, 3 | **Reason**: renaming the manager members breaks the health checker and the integration test until all three change

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle | Unit / Integration | `uv run pytest tests/agent/test_http_lifecycle*.py tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_lifecycle.py` | All pass | Pass (within 519 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: The merged method changes which exception reaches the caller. → **Mitigation**: Keep the no-masking catch around the terminator and the existing reason strings; existing cases pin them.
- **Risk**: `handle_getpgid_failure()` retains an unconfirmed process without `failed_start`, so a later start may reuse it. → **Mitigation**: Out of scope here and recorded by the Issue as unfiled; report it for a separate Issue.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the teardown method and public names | Completed | — | 20261223-131313 |  |
| 2 | Use the public interface | Completed | — | 20261223-131313 |  |
| 3 | Retarget the renamed call | Completed | — | 20261223-131313 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131313 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124118_01_scripts_agent_http_lifecycle.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124118_02_scripts_agent_http_lifecycle_health_checker.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-124118_03_tests_agent_test_http_lifecycle_integration.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002424_startref004_startup-failure-teardown-consolidation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013710
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_integration.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-004 | Constraints; Acceptance Criteria | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-3 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `scripts/agent/http_lifecycle_health_checker.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |
| REQ-003 | Required Changes; Constraints | `scripts/agent/http_lifecycle_health_checker.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |
| REQ-004 | Constraints; Acceptance Criteria | `scripts/agent/http_lifecycle_health_checker.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Explicit in issue |
| REQ-003 | Required Changes; Constraints | `tests/agent/test_http_lifecycle_integration.py` | 3 | AC-3 | `tests/agent/test_http_lifecycle_integration.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124118 -->
