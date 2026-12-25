## Goal
- Let `_ServerLifecycleRouter` hold `HttpServerLifecycleManager` directly and delete the pass-through `_SubprocessLifecycleManager`.

## Priority
Medium

## Scope
- **In-Scope**: The class, router call sites, docstrings in three modules, test patch points, generated tables.
- **Out-of-Scope**: `HttpServerLifecycleManager` and cooldown logic.
- **Dependencies**: N/A: none

## Background
`agent/lifecycle_router.py` has three layers: the router, `_SubprocessLifecycleManager`, and `HttpServerLifecycleManager`. Only the router implements `LifecycleManagerProtocol`.

## Problem
`Explicit in code`: every method of `_SubprocessLifecycleManager` forwards to `HttpServerLifecycleManager`. The only added logic is a `server_configs` lookup in `restart` (the router already holds and checks the same mapping) and a record lookup after `start` in `start_http_subprocess`.

## Reason for Change
The layer adds indirection to every start and restart path and makes tests reach through `router._subprocess_mgr._http_mgr`.

## Implementation Intent
Call the HTTP manager directly; keep the post-start record lookup as a router helper.

## Requirements
- `REQ-001`: Remove `_SubprocessLifecycleManager`; the router owns an `HttpServerLifecycleManager` built with the injected `process_terminator`.
- `REQ-002`: Cooldown, shutdown suppression, state transitions, exception types, public router methods, and the returned `Popen` stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Replace `_subprocess_mgr` with `_http_mgr`, add `_start_subprocess`, delete the class, fix docstrings. | The layer only forwards. | `REQ-001`, `REQ-002`; AC-1, AC-2 | `scripts/agent/lifecycle_router.py` `_SubprocessLifecycleManager` (checked in Step 3) | `tests/agent/test_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py` | Verified |
| `scripts/agent/lifecycle_protocol.py` | Delete the class mentions in docstrings. | They name the removed class. | `REQ-001`; AC-1 | `scripts/agent/lifecycle_protocol.py` `LifecycleManagerProtocol` (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/factory.py` | Delete the class mention in the module docstring. | It names the removed class. | `REQ-001`; AC-1 | `scripts/agent/factory.py` module docstring (checked in Step 3) | N/A | Verified |
| `tests/agent/test_agent_factory.py` | Retarget patch points to `router._http_mgr`. | They reach through the removed layer. | `REQ-002`; AC-2 | `tests/agent/test_agent_factory.py` `_make_router` (checked in Step 3) | itself | Verified |
| `tests/agent/test_lifecycle.py` | Retarget patch points and move the manager guard tests to the router. | They name the removed class. | `REQ-002`; AC-2 | `tests/agent/test_lifecycle.py` `TestSubprocessManagerGuardAndDelegation` (checked in Step 3) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Retarget the fake manager injection. | It reaches through the removed layer. | `REQ-002`; AC-2 | `tests/agent/test_startup_mcp_starter.py` `_real_router_ctx` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/http_lifecycle.py` | The manager's `restart`, `start`, `iter_records` signatures. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `_SubprocessLifecycleManager` or `_subprocess_mgr` match in `scripts`, `tests`, `docs`.
- `AC-2` (`REQ-002`): lifecycle, factory, and MCP starter tests pass with the same behavior assertions.

## Tests
- (`REQ-002`) Existing tests with retargeted patch points.

## Documentation Impact
Regenerate the generated reference tables; no authored document names the class.

## Assumptions
- The router and the removed class read the same `server_configs` mapping, so the second lookup in `restart` is redundant.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/lifecycle_protocol.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B check: only the router constructed the class; the protocol is implemented by the router alone. One fewer coroutine frame per call, no behavior change.

## Implementation steps
1. **Phase 1: Remove the layer**
   - [ ] Replace the attribute and calls, delete the class (`REQ-001`, `REQ-002`; `scripts/agent/lifecycle_router.py`)
2. **Phase 2: Fix docstrings**
   - [ ] Delete the mentions (`REQ-001`; `scripts/agent/lifecycle_protocol.py`, `scripts/agent/factory.py`)
3. **Phase 3: Retarget tests**
   - [ ] Retarget patch points (`REQ-002`; `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`)

### Release units
**Unit**: remove-passthrough | **Phases**: 1, 3 | **Reason**: the tests import the class the first phase deletes.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/` | Unit | `uv run pytest tests/agent -n logical -q` | Pass | `tests/agent` 5922 passed |

## Risks
- **Risk**: A retargeted test stops exercising the behavior. → **Mitigation**: Keep assertions unchanged and change only patch targets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the layer | Completed | — | 20261225-172146 |  |
| 2 | Fix docstrings | Completed | — | 20261225-172146 |  |
| 3 | Retarget tests | Completed | — | 20261225-172146 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-171905_01_scripts_agent_lifecycle_router.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-171905_02_scripts_agent_lifecycle_protocol.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-171905_03_scripts_agent_factory.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164424_lcindir001_remove-subprocess-lifecycle-passthrough.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-171859
- **Evidence revision**: 992612558ff318af3c0de19d35b6585113d75023
- **Related target files**: `scripts/agent/lifecycle_router.py`, `scripts/agent/lifecycle_protocol.py`, `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/lifecycle_router.py` | 1 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/lifecycle_router.py` | 1 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/lifecycle_protocol.py` | 2 | AC-1 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `scripts/agent/factory.py` | 2 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_agent_factory.py` | 3 | AC-2 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_lifecycle.py` | 3 | AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `tests/agent/test_startup_mcp_starter.py` | 3 | AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-171905 -->
