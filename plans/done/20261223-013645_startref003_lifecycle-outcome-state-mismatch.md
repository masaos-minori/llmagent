## Goal
- The failed-start re-termination and the blocked restart report the termination outcome that actually occurred.

## Priority
Low

## Scope
- **In-Scope**: Pass the outcome into the unconfirmed-failure helper, settle the record in `restart()`, carry the outcome on `RestartBlockedError`, and map it in the router.
- **Out-of-Scope**: Teardown consolidation (startref004); cooldown behavior; record retention rules.
- **Dependencies**: The teardown consolidation (startref004) follows this Plan.

## Background
`TerminationOutcome` separates an undelivered signal from an unconfirmed exit, and `LifecycleState` has a state for each.

## Problem
`_reterminate_recorded_failed_start` calls `_raise_startup_failure_unconfirmed` without the outcome, which overwrites it with `EXIT_UNCONFIRMED`; `restart()` assigns that state directly, and the router maps every `RestartBlockedError` to it.

## Reason for Change
Snapshots and transport state tell the operator that a signal was sent when none was.

## Implementation Intent
Carry the real outcome through both paths using the existing `ManagedProcessRecord.settle()`.

## Requirements
- `REQ-001`: A failed re-termination records its own outcome on the record.
- `REQ-002`: `restart()` applies the outcome with `record.settle()`.
- `REQ-003`: `RestartBlockedError` carries the outcome, and the router sets `SIGNAL_NOT_DELIVERED` for that outcome and `EXIT_UNCONFIRMED` otherwise.
- `REQ-004`: Records stay retained until exit is confirmed, and cooldown behavior is unchanged.
- `REQ-005`: The lifecycle document states the mapping.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_errors.py` | Modify `RestartBlockedError` to accept and expose an optional termination outcome. | The router cannot tell the outcomes apart. | `REQ-003` / `AC-2` | `scripts/agent/http_lifecycle_errors.py` `class RestartBlockedError(RuntimeError):` has no attribute (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify `_reterminate_recorded_failed_start` and `restart()` to pass and settle the outcome. | Both lose the outcome. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/http_lifecycle.py` call without `outcome` in `_reterminate_recorded_failed_start`; `record.state = LifecycleState.EXIT_UNCONFIRMED` in `restart` (checked in Step 2) | `tests/agent/test_http_lifecycle.py` | Verified |
| `scripts/agent/lifecycle_router.py` | Modify the `RestartBlockedError` branch of `_run_lifecycle_transition` to select the state from the outcome. | It always sets one state. | `REQ-003`, `REQ-004` / `AC-2` | `scripts/agent/lifecycle_router.py` `except RestartBlockedError:` then `self._set_state(server_key, LifecycleState.EXIT_UNCONFIRMED)` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `tests/agent/test_lifecycle.py` | Add router state cases for both outcomes. | Only the unconfirmed case exists. | `REQ-003`, `REQ-004` / `AC-2` | `tests/agent/test_lifecycle.py` `with pytest.raises(RestartBlockedError):` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle.py` | Add re-termination and restart record cases for both outcomes. | No case checks the stored outcome on these paths. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `tests/agent/test_http_lifecycle.py` `raises RestartBlockedError and starts no second process` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify the shutdown-guard paragraph so the blocked-restart state follows the outcome. | It says the router maps it to `EXIT_UNCONFIRMED`. | `REQ-005` / `AC-3` | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` `the router maps it to the `EXIT_UNCONFIRMED` transport state` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/lifecycle.py` | `STARTING` may move to either unconfirmed state. | `REQ-003` |
| `scripts/agent/http_lifecycle_process_record.py` | `settle()` maps outcomes to states. | `REQ-002` |
| `scripts/agent/http_lifecycle_health_checker.py` | Its two failure sites already pass the outcome. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After a failed re-termination with `SIGNAL_NOT_DELIVERED`, the process snapshot reports that outcome.
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`): A blocked restart yields a transport state and `record.state` matching the outcome, for both unconfirmed outcomes, with the record retained and no second process.
- `AC-3` (`REQ-005`): The document states the mapping and documentation gates pass.

## Tests
- `REQ-001`, `REQ-002`: One manager-level case per outcome for both paths.
- `REQ-003`, `REQ-004`: Router `get_transport_state()` case per outcome.
- `REQ-005`: Documentation gates.

## Documentation Impact
Correct one sentence in `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` (`REQ-005`). The generated reference keeps the class summary.

## Assumptions
- Overlaps with the rotation (startref002) and record-ownership (startref006) Plans on the manager, the document, and the tests are compatible: they edit other statements.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/http_lifecycle_errors.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/lifecycle_router.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: adds an attribute to a public exception and touches six files.
- `RestartBlockedError` is raised only in `HttpServerLifecycleManager.restart()` (`rg`), so the optional argument breaks no caller.
- An error without an outcome maps to `EXIT_UNCONFIRMED`, the current behavior.
- The re-termination path keeps the router state `FAILED`; only the record outcome is wrong there.
- Predictable fallout check: `http_lifecycle.py` stays under the module size gate.

## Implementation steps
1. **Phase 1: Error and manager**
   - [ ] Add the outcome attribute (`REQ-003`; `scripts/agent/http_lifecycle_errors.py`).
   - [ ] Pass the outcome and use `settle()` (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/http_lifecycle.py`).
2. **Phase 2: Router**
   - [ ] Change the except branch (`REQ-003`, `REQ-004`; `scripts/agent/lifecycle_router.py`).
3. **Phase 3: Tests and documentation**
   - [ ] Add router cases (`REQ-003`; `tests/agent/test_lifecycle.py`).
   - [ ] Add manager cases (`REQ-001`, `REQ-002`; `tests/agent/test_http_lifecycle.py`).
   - [ ] Correct the sentence (`REQ-005`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `tests/agent/test_lifecycle.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-002`; `scripts/agent/http_lifecycle.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle | Unit | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle.py` | All pass | Pass (within 519 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A status consumer expects only `EXIT_UNCONFIRMED` after a blocked restart. → **Mitigation**: `/mcp status` already gives the same reason for both unconfirmed states; the existing shutdown path already produces both.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Carry the outcome | Completed | — | 20261223-131247 |  |
| 2 | Select the state from the outcome | Completed | — | 20261223-131247 |  |
| 3 | Cover both outcomes | Completed | — | 20261223-131247 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131247 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124102_01_scripts_agent_http_lifecycle_errors.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124102_02_scripts_agent_http_lifecycle.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124102_03_scripts_agent_lifecycle_router.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124102_04_tests_agent_test_lifecycle.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261223-124102_06_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002423_startref003_lifecycle-outcome-state-mismatch.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013645
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/http_lifecycle_errors.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/lifecycle_router.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle.py`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Required Changes; Implementation Intent | `scripts/agent/http_lifecycle_errors.py` | 1 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-003 | Required Changes; Implementation Intent | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `scripts/agent/http_lifecycle.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-003 | Required Changes; Implementation Intent | `scripts/agent/lifecycle_router.py` | 2 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `scripts/agent/lifecycle_router.py` | 2 | AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-003 | Required Changes; Implementation Intent | `tests/agent/test_lifecycle.py` | 3, 4 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-004 | Constraints | `tests/agent/test_lifecycle.py` | 3, 4 | AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-001 | Required Changes; Acceptance Criteria | `tests/agent/test_http_lifecycle.py` | 3 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/test_http_lifecycle.py` | 3 | AC-1, AC-2 | `tests/agent/test_http_lifecycle.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-3 | Documentation gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124102 -->
