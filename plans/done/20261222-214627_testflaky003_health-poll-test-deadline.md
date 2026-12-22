## Goal
- The health-poll timeout tests give the same result no matter how long `httpx.AsyncClient` construction takes.

## Priority
Medium

## Scope
- **In-Scope**: The five `time.monotonic() + 0.05` deadline sites in one test module.
- **Out-of-Scope**: Production health-poll behavior and other flaky tests.
- **Dependencies**: N/A: none

## Background
`HealthChecker.poll_until_ready` builds the client before its deadline loop. The first construction in a process takes about 105 ms in the environment the Issue observed.

## Problem
A 50 ms real deadline can expire before the loop body runs. With a 100 ms delay injected into `httpx.AsyncClient.__init__`, 2 of 36 tests fail. Other tests at the same sites pass without running the loop.

## Reason for Change
A flaky test lowers trust in the validation gates, and a vacuous pass hides regressions.

## Implementation Intent
Drive the deadline with the module's existing `_FakeClock`, so only the poll sleep advances time.

## Requirements
- `REQ-001`: The five timeout-path sites use a clock that client construction cannot advance.
- `REQ-002`: Each of these tests proves that at least one health request was issued.
- `REQ-003`: Production code is unchanged, and the module run time does not grow by more than 2 seconds.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_http_lifecycle_health_check.py` | Modify the five timeout-path sites to share one fake-clock helper. | Remove the dependency on real elapsed time at `_timeout_reason`, `_connect_error_reason`, and the other three sites. | `REQ-001`, `REQ-002`, `REQ-003` | `_FakeClock` and `test_request_timeout_is_capped_by_the_remaining_deadline` in the same file; sites near lines 549, 639, 687, 717, 1187 (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle_health_checker.py` | Owns the loop, the `time` and `interruptible_sleep` names the helper patches. | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): With the 100 ms construction delay injected, the module passes.
- AC-2 (`REQ-001`): 30 random-order runs of the module with every CPU core busy end with 0 failures.
- AC-3 (`REQ-002`): Each changed test asserts a recorded request.
- AC-4 (`REQ-003`): The module passes and its run time grows by 2 seconds at most.

## Tests
- `REQ-001`: Run the module with and without a scratch pytest plugin that sleeps 100 ms in `httpx.AsyncClient.__init__` (not committed).
- `REQ-001`: Run the stress loop before and after the change and record both failure counts.
- `REQ-002`, `REQ-003`: `uv run pytest` on the module.

## Documentation Impact
N/A: test-only change.

## Assumptions
- Patching the `time` and `interruptible_sleep` names of the checker module is enough; the existing T-02 test already does this.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the unloaded stress loop still reproduces failures on this verification host. | No stress run was made during planning. | Run it before the change. The injected delay is the primary detector. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Add one context manager in the test module that patches `hc_module.time` with the fake clock and `hc_module.interruptible_sleep` with a function that advances it. The deadline becomes `clock.now + 0.05`. No real sleep occurs. The termination-window test currently sends a real request to `localhost:8080`; give it a `respx` route so a local server cannot change the result. Rejected: a 1 s real deadline, which adds real time to every timeout test.

## Implementation steps
1. **Phase 1: Baseline**
   - [ ] Record failure counts with the injected delay and the stress loop (REQ-001; `tests/agent/test_http_lifecycle_health_check.py`).
2. **Phase 2: Test change**
   - [ ] Add the fake-clock helper, apply it to the five sites, and assert recorded requests (REQ-001, REQ-002; `tests/agent/test_http_lifecycle_health_check.py`).
3. **Phase 3: Verification**
   - [ ] Repeat both detectors, ruff, mypy, and `uv run python tools/run_validation_gates.py`. No deploy step: no `scripts/` or `config/` change (REQ-003; `tests/agent/test_http_lifecycle_health_check.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_http_lifecycle_health_check.py` | Unit | `uv run pytest tests/agent/test_http_lifecycle_health_check.py -q` | All pass |
| `tests/agent/test_http_lifecycle_health_check.py` | Regression | Same command with the delay plugin, and the 30-run stress loop | 0 failed |

## Risks
- **Risk**: `test_poll_fails_when_token_differs` also expects a timeout on a real 0.3 s deadline, so a very slow host could pass it vacuously. → **Mitigation**: Out of scope; 0.3 s exceeds the observed 105 ms construction cost. Report it to the owner.
- **Risk**: The fake clock makes a test pass without exercising the loop. → **Mitigation**: `REQ-002` request assertion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Baseline | Completed | — | — |  |
| 2 | Test change | Completed | — | 20261222-224334 |  |
| 3 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-220514_01_tests_agent_test_http_lifecycle_health_check.py.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-191705_testflaky003_health-poll-test-deadline.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-214627
- **Evidence revision**: 9ea62586a426042316ada1f405d678b259d7335c
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Issue verification results | `tests/agent/test_http_lifecycle_health_check.py` | 1, 2, 3 | AC-1, AC-2 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Issue verification results | `tests/agent/test_http_lifecycle_health_check.py` | 1, 2, 3 | AC-3 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Issue verification results | `tests/agent/test_http_lifecycle_health_check.py` | 1, 2, 3 | AC-4 | `tests/agent/test_http_lifecycle_health_check.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-220514 -->
