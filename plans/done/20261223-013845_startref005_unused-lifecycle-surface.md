## Goal
- The lifecycle router, protocol, and manager expose no member without a production caller.

## Priority
Low

## Scope
- **In-Scope**: Remove `shutdown_idle`, `get_subprocess_server_configs`, `list_processes`, `remove_process_entry`, and the `tool_executor` argument; correct the protocol docstring, the two documents, and the tests.
- **Out-of-Scope**: Merging the collaborator class into the router; `get_process_info()` and `/mcp status`.
- **Dependencies**: Follows the outcome fix (startref003) and the predicate change (startref008).
  - **Depends on**: plans/20261223-013645_startref003_lifecycle-outcome-state-mismatch.md | phase all | the Issue orders it first; same router and tests
  - **Depends on**: plans/20261223-013754_startref008_subprocess-predicate-duplication.md | phase all | the Issue orders it first; it edits a method that is deleted here

## Background
The listed members are no-ops or are read only by tests.

## Problem
`shutdown_idle`, `get_subprocess_server_configs`, `list_processes`, and `remove_process_entry` have no production caller, the router classes never use `tool_executor`, and the protocol module docstring names a missing `HttpLifecycleProtocol`.

## Reason for Change
Dead members widen the protocol every implementation and mock must satisfy, and the docstrings describe things that are not there.

## Implementation Intent
Delete the members and their dedicated tests, retarget visibility checks to `get_process_info()`, and keep the two-class split.

## Requirements
- `REQ-001`: The router, collaborator, and protocol no longer define `shutdown_idle`; the router no longer defines `get_subprocess_server_configs`.
- `REQ-002`: `list_processes()` is removed from the router, the collaborator, and the manager, and `remove_process_entry()` from the manager.
- `REQ-003`: Neither router class takes a `tool_executor` argument, and the factory passes none.
- `REQ-004`: Retained records stay visible through `get_process_info()` and `/mcp status`, and tests that checked visibility use `get_process_info()`.
- `REQ-005`: Docstrings and the two documents describe only existing members.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify the router module: delete the members and the parameter, and update the class docstring. | No production caller. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005` / `AC-1`, `AC-2` | `scripts/agent/lifecycle_router.py` `async def shutdown_idle(`, `def list_processes(`, `def get_subprocess_server_configs(`, `tool_executor: ToolExecutor` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/lifecycle_protocol.py` | Modify the protocol: delete `shutdown_idle` and correct the module docstring. | A no-op member and a protocol that does not exist. | `REQ-001`, `REQ-005` / `AC-1` | `scripts/agent/lifecycle_protocol.py` `HttpLifecycleProtocol    — HTTP-only`, `async def shutdown_idle(` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify the manager: delete `list_processes` and `remove_process_entry`. | No production caller. | `REQ-002` / `AC-1` | `scripts/agent/http_lifecycle.py` `def remove_process_entry(`, `def list_processes(` (checked in Step 2) | `tests/agent/test_http_lifecycle_integration.py` | Verified |
| `scripts/agent/factory.py` | Modify the router construction to stop passing the tool executor. | The parameter is removed. | `REQ-003` / `AC-2` | `scripts/agent/factory.py` `_ServerLifecycleRouter(` passes `tools` (checked in Step 2) | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify: delete the config-listing and `shutdown_idle` cases and drop the constructor argument. | They use removed members. | `REQ-001`, `REQ-003` / `AC-3` | `tests/agent/test_agent_factory.py` `get_subprocess_server_configs()`, `tool_executor=MagicMock()` (checked in Step 2) | itself | Verified |
| `tests/agent/test_lifecycle.py` | Modify: delete the delegation cases for `list_processes` and drop the constructor argument everywhere. | They use removed members. | `REQ-002`, `REQ-003` / `AC-3` | `tests/agent/test_lifecycle.py` `mgr._http_mgr.list_processes = listing`, `_mock_tool_executor` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle_integration.py` | Retarget the visibility checks to `get_process_info()` and drop the `remove_process_entry` step. | They use removed members. | `REQ-004` / `AC-3` | `tests/agent/test_http_lifecycle_integration.py` `mgr.list_processes()`, `mgr.remove_process_entry("test")` (checked in Step 2) | itself | Verified |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Modify: delete the `remove_process_entry` mock and its assertions. | The member no longer exists. | `REQ-002` / `AC-3` | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` `manager.remove_process_entry = MagicMock()` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify the real-router fixture to drop the positional executor argument. | The parameter is removed. | `REQ-003` / `AC-3` | `tests/agent/test_startup_mcp_starter.py` `_ServerLifecycleRouter({"srv": cfg}, MagicMock())` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify the shutdown-guard sentence to drop `shutdown_idle()`. | It names a removed member. | `REQ-005` / `AC-4` | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` `and `shutdown_idle()` returns immediately` (checked in Step 2) | `N/A: documentation` | Verified |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify the Process Introspection bullet to drop the listing of all managed servers. | It describes the removed method. | `REQ-005` / `AC-4` | `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` `and a listing of all managed servers` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_status.py` | Uses `get_process_info()` only. | `REQ-004` |
| `plans/done/20261125-232847_cliplc007_mcp-process-ownership.md` | Its visibility requirement names `list_processes()`. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-005`): `rg -w "shutdown_idle|get_subprocess_server_configs|list_processes|remove_process_entry|HttpLifecycleProtocol" scripts tests docs` finds nothing.
- `AC-2` (`REQ-003`): Neither router class takes `tool_executor` and `mypy` passes.
- `AC-3` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`): All lifecycle, factory, and starter tests pass, including retained-record visibility through `get_process_info()`.
- `AC-4` (`REQ-005`): Documentation gates pass.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: Remaining lifecycle, factory, and starter tests.
- `REQ-004`: Retargeted retained-record cases.
- `REQ-005`: Documentation gates.

## Documentation Impact
Update `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` and `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` (`REQ-005`), in English. The Issue names only the first; the second describes the removed listing.

## Assumptions
- No code outside the repository calls these private-module members.
- Overlaps with the other lifecycle Plans (startref002, startref003, startref004, startref006, startref008) are compatible: they edit other statements.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/lifecycle_protocol.py` | Modify | Low | 4 | High (87% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 8 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_integration.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: removes public methods and a constructor parameter.

### Owner decision: keep or remove `list_processes()`
- The Issue marks a possible future status surface `Needs confirmation`. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): remove. It has no production caller (`rg` over `scripts`, `tools`, `config`, `deploy`, `init.d`), and `/mcp status` uses `get_process_info()` per server.
- Option B: keep for a future surface. Rejected: speculative code contrary to the zero-caller rule; re-adding it is a few lines.
- The archived cliplc007 Plan REQ-009 names `list_processes()`/`get_process_info()` snapshots and `/mcp status`; its visibility guarantee stays through the latter two.

### Change
- Consumer scan (`rg`): test users are the five test modules above; the Issue names only the factory test as a row.
- The factory keeps building the tool executor and calling `set_lifecycle()`.
- Predictable fallout check: files shrink; no module-level public symbol changes, so the generated reference is unaffected.

## Implementation steps
1. **Phase 1: Production code**
   - [ ] Delete the router members (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; `scripts/agent/lifecycle_router.py`).
   - [ ] Delete the protocol member and correct the docstring (`REQ-001`, `REQ-005`; `scripts/agent/lifecycle_protocol.py`).
   - [ ] Delete the manager methods (`REQ-002`; `scripts/agent/http_lifecycle.py`).
   - [ ] Remove the argument (`REQ-003`; `scripts/agent/factory.py`).
2. **Phase 2: Tests**
   - [ ] Update the five modules (`REQ-002`, `REQ-003`, `REQ-004`; `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_startup_mcp_starter.py`).
3. **Phase 3: Documentation**
   - [ ] Update the sentences (`REQ-005`; `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-004`; `scripts/agent/lifecycle_router.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/factory.py`).

### Release units
**Unit**: lifecycle surface removal | **Phases**: 1, 2 | **Reason**: the tests use the removed members until both change

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Lifecycle, factory, starter | Unit / Integration | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_agent_factory.py tests/agent/test_http_lifecycle*.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` | All pass | Pass (519 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A caller added by parallel work would break. → **Mitigation**: Re-run the `rg` search and `mypy` before deleting; stop on a production caller.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete members and the parameter | Completed | — | 20261223-131357 |  |
| 2 | Delete and retarget cases | Completed | — | 20261223-131357 |  |
| 3 | Correct both documents | Completed | — | 20261223-131357 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131357 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124359_01_scripts_agent_lifecycle_router.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124359_02_scripts_agent_lifecycle_protocol.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124359_03_scripts_agent_http_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-124359_04_scripts_agent_factory.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124359_06_tests_agent_test_lifecycle.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124359_08_tests_agent_test_http_lifecycle_shutdown_coordinator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124359_09_tests_agent_test_startup_mcp_starter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-124359_10_docs_22_mcp_mcp_03_04_tool-call-tracing-and-lifecycle.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-124359_11_docs_22_mcp_mcp_03_05_lifecycle-and-new-server.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002425_startref005_unused-lifecycle-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013845
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/lifecycle_router.py`, `scripts/agent/lifecycle_protocol.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_shutdown_coordinator.py`, `tests/agent/test_startup_mcp_starter.py`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`, `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes; Unresolved Questions | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/lifecycle_protocol.py` | 1 | AC-1 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `scripts/agent/lifecycle_protocol.py` | 1 | AC-1 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Unresolved Questions | `scripts/agent/http_lifecycle.py` | 1 | AC-1 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `scripts/agent/factory.py` | 1, 4 | AC-2 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/test_agent_factory.py` | 2 | AC-3 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/agent/test_agent_factory.py` | 2 | AC-3 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-002 | Required Changes; Unresolved Questions | `tests/agent/test_lifecycle.py` | 2 | AC-3 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_lifecycle.py` | 2 | AC-3 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-004 | Required Changes; Constraints | `tests/agent/test_http_lifecycle_integration.py` | 2 | AC-3 | `tests/agent/test_http_lifecycle_integration.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Unresolved Questions | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | 2 | AC-3 | `tests/agent/test_http_lifecycle_shutdown_coordinator.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `tests/agent/test_startup_mcp_starter.py` | 2 | AC-3 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-005 | Documentation Impact | `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md` | 3 | AC-4 | Documentation gates | Confirmed by repository evidence |
| REQ-005 | Documentation Impact | `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` | 3 | AC-4 | Documentation gates | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124359 -->
