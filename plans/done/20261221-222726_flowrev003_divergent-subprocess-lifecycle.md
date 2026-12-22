## Goal
- Narrow `_SubprocessLifecycleManager` to its subprocess-collaborator role so only `_ServerLifecycleRouter` owns `ensure_ready` semantics: drop the dead duplicate `ensure_ready` and the constant-`UNKNOWN` `get_transport_state` stub, drop the protocol claim, and replace private reach-throughs into `HttpServerLifecycleManager` with public access.

## Priority
Low

## Scope
- **In-Scope**: remove `_SubprocessLifecycleManager.ensure_ready` and `get_transport_state` and the `LifecycleManagerProtocol` base/docstring claim; replace `_http_mgr._records.get` in `start_http_subprocess` with the public `iter_records` lookup; promote `HttpServerLifecycleManager._cleanup_server_resources` to a public `cleanup_server_resources` and update every call site (including the three in `http_lifecycle_health_checker.py`); update the protocol and factory docstring implementation claims; update the manager tests.
- **Out-of-Scope**: `_http_mgr` record structure itself; startup-path HTTP lifecycle modules (pass 1); server cooldown tuning; the router's production behavior (cooldown, suppression, transition recording) — unchanged.
- **Dependencies**: the landed startretry001 / startrev003 cooldown records (archived issues) whose router-only semantics this narrowing preserves. No `Depends on` bullet: already landed.

## Background
`_ServerLifecycleRouter.ensure_ready` runs check-then-start/restart through the collaborator methods (`verify_running`, `start_http_subprocess`, `restart`) plus shutdown suppression, cooldown, and `_run_lifecycle_transition` state recording. `_SubprocessLifecycleManager.ensure_ready` re-implements the same flow directly against `_http_mgr` and is never delegated to (only the router's `ensure_ready` is called from `scripts/shared/tool_transport_invoker.py` and router tests); its `get_transport_state` returns `LifecycleState.UNKNOWN` unconditionally while the router reads `self._states`. The manager also reads `self._http_mgr._records` privately despite the public `iter_records` accessor whose docstring names that exact intent.

## Problem
Two `LifecycleManagerProtocol` implementations of one flow invite drift: wiring the subprocess manager as the lifecycle manager would silently drop cooldown, shutdown suppression, and state recording, and `mcp_status` would report UNKNOWN for every server. Cross-module private reach-throughs (`http_lifecycle_health_checker.py` calls `manager._cleanup_server_resources` three times) bypass the collaborator's public-accessor contract.

## Reason for Change
Production wires only the router (`scripts/agent/factory.py` assigns `_ServerLifecycleRouter` to the `LifecycleManagerProtocol` slot); the parallel half-implementation is maintenance surface with no function today, and cooldown behavior was fixed only on the router (startretry001, startrev003).

## Implementation Intent
Reduce `_SubprocessLifecycleManager` to the collaborator role: delete `ensure_ready`/`get_transport_state` (callers keep the router path), remove the protocol base and the docstring claims naming the manager a protocol implementation, and use public access (`iter_records`, promoted `cleanup_server_resources`) instead of private reach-throughs. No behavior change to the router or `HttpServerLifecycleManager` semantics.

## Requirements
- `REQ-001`: `_SubprocessLifecycleManager` no longer defines `ensure_ready` or `get_transport_state` and no longer declares `LifecycleManagerProtocol`; its docstring describes the collaborator role only.
- `REQ-002`: `start_http_subprocess` reads the started record through the public `iter_records` accessor (same returned `Popen` value), not `_http_mgr._records`.
- `REQ-003`: `HttpServerLifecycleManager` exposes `cleanup_server_resources(server_key) -> str` publicly (behavior-identical promotion of `_cleanup_server_resources`); every former private call site — `lifecycle_router.py` (manager delegation), `http_lifecycle_health_checker.py` (x3), `http_lifecycle.py` internal — uses the public name, and `cleanup_server_key` keeps its public void role.
- `REQ-004`: `scripts/agent/lifecycle_protocol.py` and `scripts/agent/factory.py` docstrings no longer claim the manager as a protocol implementation; `lifecycle_router.py`'s module docstring matches.
- `REQ-005`: Manager-direct tests for `ensure_ready`/`get_transport_state` are removed (router coverage of the same flow already exists); the cleanup tests call the public name; router behavior tests pass unchanged.
- `REQ-006`: Verification hand-off: targeted lifecycle suites green, fast gates green, deploy hand-off.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-22 (fallout): added tests/agent/test_http_lifecycle_health_check.py — patch.object on the removed private name raises AttributeError once the checker calls the public name
Amended 2026-12-22 (fallout): added tests/agent/test_agent_factory.py — start_http_subprocess reads iter_records after REQ-002 and delegates cleanup to the public name; the AsyncMock manager provides neither
Amended 2026-12-22 (fallout): added tests/agent/test_startup_mcp_starter.py — start_http_subprocess reads iter_records after REQ-002; the AsyncMock fake manager only carries a _records dict

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify: delete `_SubprocessLifecycleManager.ensure_ready` and `get_transport_state`; drop the `LifecycleManagerProtocol` base and update the class/module docstrings; `start_http_subprocess` uses `iter_records`; `cleanup_server_resources` delegates to the promoted public method | Dead duplicate flow, constant stub, and private reach-throughs live here | REQ-001; REQ-002; REQ-003; REQ-004 | `scripts/agent/lifecycle_router.py` `class _SubprocessLifecycleManager(LifecycleManagerProtocol)` line 68, `async def ensure_ready` line 93, `def get_transport_state` lines 128-130 (`return LifecycleState.UNKNOWN`), `self._http_mgr._records.get(server_key)` line 140, `self._http_mgr._cleanup_server_resources(server_key)` line 145; router owns cooldown/suppression in `_ServerLifecycleRouter.ensure_ready` line 264 (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle.py` | Modify: promote `_cleanup_server_resources` to public `cleanup_server_resources` and update the internal call | Callers outside the class need its stderr-tail return; the public void `cleanup_server_key` does not cover it | REQ-003 | `scripts/agent/http_lifecycle.py` `def _cleanup_server_resources` line 168, internal `self._cleanup_server_resources(server_key)` line 423, public `def cleanup_server_key` line 176 returns None, `def iter_records` line 250 yields `(key, ManagedProcessRecord)` (checked in Step 2, Step 3) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify: call the promoted public `cleanup_server_resources` at the three sites | Cross-module private reach-through removed | REQ-003 | `scripts/agent/http_lifecycle_health_checker.py` `manager._cleanup_server_resources(server_key)` lines 195, 238, 262 (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/lifecycle_protocol.py` | Modify: docstring implementation list names only the router | The protocol stays the single contract definition without the false implementation claim | REQ-004 | `scripts/agent/lifecycle_protocol.py` "Implementations: _ServerLifecycleRouter (coordinator), _SubprocessLifecycleManager (subprocess operations)" line 7 and line 32 (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/factory.py` | Modify: module docstring line 6 "Both implement LifecycleManagerProtocol" updated to router-only | The claim becomes false after REQ-001 | REQ-004 | `scripts/agent/factory.py` line 12 docstring claim; `lifecycle: LifecycleManagerProtocol = _ServerLifecycleRouter(` line 128 (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/test_lifecycle.py` | Modify: delete the manager-direct `ensure_ready`/`get_transport_state` tests; call the promoted cleanup name | Tests pin the surfaces being narrowed | REQ-005 | `tests/agent/test_lifecycle.py` `TestSubprocessManagerGuardAndDelegation` (class at line 1531; manager `ensure_ready` calls lines 1540-1590; `test_get_transport_state_returns_unknown` near line 1604), cleanup pins `mgr._cleanup_server_resources("srv")` lines 1398, 1411 (checked in Step 2, Step 3) | itself | Verified |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify: patch the promoted public name cleanup_server_resources at the 13 patch.object sites | patch.object on the removed private name raises AttributeError once the checker calls the public name | REQ-003 / AC-3 | tests/agent/test_http_lifecycle_health_check.py patch.object(mgr, "_cleanup_server_resources", ...) at lines 169 204 342 537 568 597 627 675 705 891 947 1143 1182 (rg, Step 3a) | itself | Verified |
| `tests/agent/test_agent_factory.py` | Modify: the router test doubles expose iter_records instead of only a _records dict, and the cleanup delegation test injects the public cleanup_server_resources | start_http_subprocess reads iter_records after REQ-002 and delegates cleanup to the public name; the AsyncMock manager provides neither | REQ-002 / AC-2 | tests/agent/test_agent_factory.py _make_router sets _http_mgr._records = {} (line 377); router.start_http_subprocess calls at 550 561 595 607 737; cleanup injection at line 767 (rg, Step 3a) | itself | Verified |
| `tests/agent/test_startup_mcp_starter.py` | Modify: the fake HTTP manager exposes iter_records over its _records dict | start_http_subprocess reads iter_records after REQ-002; the AsyncMock fake manager only carries a _records dict | REQ-002 / AC-2 | tests/agent/test_startup_mcp_starter.py fake_http_mgr._records at lines 440 449 458 (rg, Step 3a) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/tool_transport_invoker.py` | the only production `ensure_ready` consumer (`self._lifecycle.ensure_ready`, the router slot) — must keep working unchanged | REQ-001 |
| `scripts/agent/context.py` | `LifecycleManagerProtocol` typing import for the services slot | REQ-004 |
| `docs/23_agent/agent_02_runtime-architecture.md` | suppression/cooldown wording describes the router behavior this Plan preserves (docs impact check) | REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001): no `ensure_ready` or constant-`UNKNOWN` `get_transport_state` remains on `_SubprocessLifecycleManager`; `rg "ensure_ready" scripts/agent/lifecycle_router.py` shows only the router implementation and its delegation points.
- `AC-2` (REQ-002): `start_http_subprocess` returns the same `Popen` value through a public accessor; no `_records` reference remains in `lifecycle_router.py`.
- `AC-3` (REQ-003): `rg "_cleanup_server_resources"` finds no match under `scripts/` or `tests/`; cleanup behavior (stderr tail returned) is unchanged in the kept tests.
- `AC-4` (REQ-004): protocol and factory docstrings no longer name the manager as an implementation.
- `AC-5` (REQ-005): `uv run pytest tests/agent/test_lifecycle.py -q` and the lifecycle startup tests pass; router pins (`TestEnsureReady*`, `TestRouterShutdownSuppression`, cooldown characterization) unchanged.

## Tests
- Kept/updated `tests/agent/test_lifecycle.py` (REQ-005): manager construction tests that remain (delegation pins: `verify_running`, `restart`, `start_http_subprocess`, cleanup) stay; `ensure_ready`/`get_transport_state` manager-direct tests are deleted because the same flow is pinned on the router (`TestEnsureReady` line 159, `TestEnsureReadySubprocess` line 178, `TestRouterShutdownSuppression` line 1733).
- Targeted run per the Issue (no full-suite run): `uv run pytest tests/agent/test_lifecycle.py -q` plus the startup-lifecycle test modules touched by the changed modules.

## Documentation Impact
N/A (verified): the lifecycle docs describe the router's suppression/cooldown behavior (`agent_02_runtime-architecture.md` suppression/cooldown paragraphs verified in Step 3) and already name only one owner of `ensure_ready`; no new content needed.

## Assumptions
- Deletion (not delegation) of the manager's `ensure_ready` is the narrowing form: delegating upward to the router would create a cycle since the router constructs the manager (`scripts/agent/lifecycle_router.py` line 183).
- The Issue's two `Needs confirmation` questions were resolved from repository evidence in Step 2/3: the public accessor gap is real for cleanup (`cleanup_server_key` returns None; three cross-module private calls need the stderr-tail return), so promotion to public is the recommended minimal resolution; `iter_records` does cover the `start_http_subprocess` record read (it yields the record carrying `.process`).
- Step 8b overlap judgment: no target file of this Plan appears in another Frozen Plan (report-only overlap check listed no finding naming this Plan).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: the Issue's Unresolved Questions were resolved with repository evidence (see Assumptions); none remain | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle.py` | Modify | Low | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/http_lifecycle_health_checker.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/lifecycle_protocol.py` | Modify | Low | 3 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_lifecycle.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_health_check.py` | Modify | Not assessed (amendment 2026-12-22) | N/A | N/A | Not assessed (amendment 2026-12-22) |
| `tests/agent/test_agent_factory.py` | Modify | Not assessed (amendment 2026-12-22) | N/A | N/A | Not assessed (amendment 2026-12-22) |
| `tests/agent/test_startup_mcp_starter.py` | Modify | Not assessed (amendment 2026-12-22) | N/A | N/A | Not assessed (amendment 2026-12-22) |

## Design
Architecture/dependency analysis (Path B, Step 5): consumers of the removed/renamed symbols were enumerated with `rg` plus `tools/scan_change_consumers.py` (seeds `ensure_ready`, `get_transport_state`, `_cleanup_server_resources`): `ensure_ready` production consumer is `scripts/shared/tool_transport_invoker.py` on the router slot (`not affected`: router keeps the method); `get_transport_state` consumers are the protocol definition, the router implementation, and `services/mcp_status` via the router slot (`not affected`: router path unchanged); `_cleanup_server_resources` direct consumers are `http_lifecycle.py` (internal), `lifecycle_router.py:145`, `http_lifecycle_health_checker.py:195/238/262`, and `tests/agent/test_lifecycle.py:1398/1411` — all recorded as target rows. ADR citation candidates (`startup_mcp_starter.py`, capacity/transport-crash integration tests) reference the router/manager public surface (`cleanup_server_resources` at `lifecycle_router.py:404`) which is unchanged in name and signature; `not affected`. `import-linter` contracts: no import changes (edits stay inside `agent.*`; `scripts/shared` untouched).

Predictable fallout check: module size — all five `scripts/` targets are well under the 32768 B gate (17076/20390/14443/4363/12619 B) and this change only shrinks them; none is recorded in `tools/check_module_size_baseline.txt` (grep for these names found no entry), so no baseline row tightens. Skill size: no covered instruction file gains text. Pinned counts: none found pinning lifecycle method counts. Tool inventory / generated blocks: none changed (`agent_13_reference-api-generated.md` lists exception classes, not the manager methods; docs gates in Verification re-check domain `agent`).

Decision D1 (Issue Required Changes offered remove-vs-delegate): remove. Delegate-to-router rejected — the router constructs the manager at `lifecycle_router.py:183`, so delegation would invert the ownership. Compatibility: no production caller of the removed methods (Step 3 consumer scan); the only removal-side consumers are the manager-direct tests (target row 6).
Decision D2 (cleanup accessor): promote `_cleanup_server_resources` to public `cleanup_server_resources` (rename-only, same signature/behavior). Rejected alternatives: adding a new parallel accessor while keeping the private (leaves the reach-throughs' owner ambiguous); changing `cleanup_server_key` to return the tail (overloads a void record-removal method used by the shutdown coordinator). The Issue's constraint "do not widen the public surface before confirming the accessor gap" is satisfied: the gap is confirmed by evidence (cross-module private calls needing the returned stderr tail).
Decision D3 (record read): use `iter_records()` filtering for the single key rather than adding a `get_record` public accessor, per the Issue's "where the public accessor covers the need".
Validation quality baseline (Step 5): tree clean against `master`, so `diff-cover` measures no changed lines before implementation; suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines. Operational dependency inspection: the running production agent currently holds MCP subprocess servers via the router; this Plan changes no wiring or ports, and the deploy step restarts the agent so the narrowed code takes effect (`ss`/lock check not required: no DB or port change; recorded as not needed).

## Implementation steps
1. **Phase 1: Promote the cleanup accessor**
   - [ ] Rename `_cleanup_server_resources` to public `cleanup_server_resources` and update the internal call in `scripts/agent/http_lifecycle.py` (`REQ-003`; `scripts/agent/http_lifecycle.py`).
   - [ ] Update the three call sites in `scripts/agent/http_lifecycle_health_checker.py` (`REQ-003`; `scripts/agent/http_lifecycle_health_checker.py`).
2. **Phase 2: Narrow the subprocess manager**
   - [ ] Delete `ensure_ready`/`get_transport_state` and the protocol base, update docstrings, switch `_records.get` to `iter_records` and the cleanup delegation in `scripts/agent/lifecycle_router.py` (`REQ-001`; REQ-002; REQ-003; REQ-004; `scripts/agent/lifecycle_router.py`).
3. **Phase 3: Fix the contract claims**
   - [ ] Update the implementation list in `scripts/agent/lifecycle_protocol.py` (`REQ-004`; `scripts/agent/lifecycle_protocol.py`).
   - [ ] Update the module docstring claim in `scripts/agent/factory.py` (`REQ-004`; `scripts/agent/factory.py`).
4. **Phase 4: Test updates**
   - [ ] Delete the manager-direct `ensure_ready`/`get_transport_state` tests and switch cleanup pins to the public name in `tests/agent/test_lifecycle.py` (`REQ-005`; `tests/agent/test_lifecycle.py`).
   - [ ] Modify: patch the promoted public name cleanup_server_resources at the 13 patch.object sites (REQ-003; `tests/agent/test_http_lifecycle_health_check.py`) — amendment 2026-12-22
   - [ ] Modify: the router test doubles expose iter_records instead of only a _records dict, and the cleanup delegation test injects the public cleanup_server_resources (REQ-002; `tests/agent/test_agent_factory.py`) — amendment 2026-12-22
   - [ ] Modify: the fake HTTP manager exposes iter_records over its _records dict (REQ-002; `tests/agent/test_startup_mcp_starter.py`) — amendment 2026-12-22
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/integration/test_mcp_transport_crash.py -q` (if present per collection) and `uv run python tools/run_validation_gates.py` (`REQ-006`; `scripts/agent/lifecycle_router.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/lifecycle_protocol.py`, `scripts/agent/factory.py`, `tests/agent/test_lifecycle.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` (deploy is the user's decision, approval gate; prerequisite: the change is committed and pushed first; the running agent restarts at deploy) (`REQ-006`; `scripts/agent/lifecycle_router.py`).

### Release units
**Unit**: cleanup-accessor rename | **Phases**: 1, 2, 4 | **Reason**: the rename breaks `lifecycle_router.py` (and the cleanup test pins) until Phase 2 switches the delegation, and Phase 1 alone leaves call sites split across two names; the three phases must land together to keep the suite green.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Unit router pins unchanged + narrowed manager construction | `uv run pytest tests/agent/test_lifecycle.py -q` | Router `ensure_ready`/cooldown/suppression pins pass; no manager `ensure_ready`/`get_transport_state` tests remain |
| `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py` | Unit cleanup characterization (stderr-tail pins) | `uv run pytest tests/agent/test_lifecycle.py -q` | Cleanup pins green against the public name |
| Whole Plan | Static grep contracts | `rg "ensure_ready" scripts/agent/lifecycle_router.py` and `rg "_cleanup_server_resources" scripts/ tests/` | Router-only `ensure_ready`; zero private-name matches |
| Whole Plan | Fast gates + mypy | `uv run python tools/run_validation_gates.py`; `uv run mypy --no-namespace-packages scripts/ tests/` | Gates Pass; no new typing finding from the rename |

## Risks
- **Risk**: deleting manager-direct tests could drop coverage of start-vs-restart decisioning if router pins miss an edge the manager pins held → **Mitigation**: compare the deleted pins against `TestEnsureReady`/`TestEnsureReadySubprocess`/`TestRouterShutdownSuppression` coverage during Phase 4; re-express any uncovered edge as a router test in the same file.
- **Risk**: the public rename of the cleanup method ripples to ADR-cited integration tests (`test_mcp_transport_crash.py`, capacity invariant) → **Mitigation**: those citations resolve through the unchanged router surface (`cleanup_server_resources` line 404); Phase 5 runs the integration modules touched by the changed files.
- **Risk**: `mypy` protocol conformance — the router is typed against `LifecycleManagerProtocol` while the manager loses its base → **Mitigation**: the router already structurally satisfies the protocol without the base; factory typing stays on the protocol slot; Phase 5 runs mypy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Promote the cleanup accessor (`scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py`) | Completed | — | 20261222-1825 |  |
| 2 | Phase 2: Narrow the subprocess manager (`scripts/agent/lifecycle_router.py`) | Completed | — | 20261222-1825 |  |
| 3 | Phase 3: Fix the contract claims (`scripts/agent/lifecycle_protocol.py`, `scripts/agent/factory.py`) | Completed | — | 20261222-1825 |  |
| 4 | Phase 4: Test updates (`tests/agent/test_lifecycle.py`) | Completed | — | 20261222-1825 |  |
| 5 | Phase 5: Verification and deployment hand-off | Pending | — | — | Verification done 20261222-1825; deployment not executed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-174349_1_scripts_agent_lifecycle_router.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_2_scripts_agent_http_lifecycle.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_3_scripts_agent_http_lifecycle_health_checker.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_4_scripts_agent_lifecycle_protocol.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_5_scripts_agent_factory.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_6_tests_agent_test_lifecycle.py.md | 4,5 | Procedure | Completed | — | — |
| implementations/20261222-174349_7_tests_agent_test_http_lifecycle_health_check.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-174349_8_tests_agent_test_agent_factory.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-174349_9_tests_agent_test_startup_mcp_starter.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-222726
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `scripts/agent/lifecycle_router.py`, `scripts/agent/http_lifecycle.py`, `scripts/agent/http_lifecycle_health_checker.py`, `scripts/agent/lifecycle_protocol.py`, `scripts/agent/factory.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_startup_mcp_starter.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Required Changes; dead flow verified at `lifecycle_router.py:93/128` | `scripts/agent/lifecycle_router.py` | 2 | AC-1 | `tests/agent/test_lifecycle.py` router pins | Explicit in issue |
| REQ-002 | Issue Background (`_records` reach-through at line 140) | `scripts/agent/lifecycle_router.py` | 2 | AC-2 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-003 | Issue Unresolved Questions resolved: gap confirmed (`cleanup_server_key` returns None; `http_lifecycle_health_checker.py:195/238/262`) | `scripts/agent/http_lifecycle.py` | 1 | AC-3 | `tests/agent/test_lifecycle.py:1398/1411` pins on the public name | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes (public record/cleanup access) | `scripts/agent/http_lifecycle_health_checker.py` | 1 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-003 | Issue Unresolved Questions (cleanup delegation at `lifecycle_router.py:145`) | `scripts/agent/lifecycle_router.py` | 2 | AC-3 | `tests/agent/test_lifecycle.py` delegation pins | Confirmed by repository evidence |
| REQ-004 | Issue Constraints (protocol single contract) | `scripts/agent/lifecycle_protocol.py` | 3 | AC-4 | Validation plan row 3 (grep) | Explicit in issue |
| REQ-004 | Step 3 finding: `factory.py` docstring claim at line 12 | `scripts/agent/factory.py` | 3 | AC-4 | Validation plan row 3 (grep) | Derived from confirmed evidence |
| REQ-005 | Issue Target Files (tests constructing the manager) | `tests/agent/test_lifecycle.py` | 4 | AC-5 | `uv run pytest tests/agent/test_lifecycle.py -q` | Confirmed by repository evidence |
| REQ-006 | Issue Acceptance Criteria / Testing Expectations | `scripts/agent/lifecycle_router.py` | 5 | AC-5 | `uv run python tools/run_validation_gates.py` | Explicit in issue |
| REQ-003 | Amendment 2026-12-22: patch.object on the removed private name raises AttributeError once the checker calls the public name | tests/agent/test_http_lifecycle_health_check.py | Phase 4 | AC-3 | itself | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-22: start_http_subprocess reads iter_records after REQ-002 and delegates cleanup to the public name; the AsyncMock manager provides neither | tests/agent/test_agent_factory.py | Phase 4 | AC-2 | itself | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-22: start_http_subprocess reads iter_records after REQ-002; the AsyncMock fake manager only carries a _records dict | tests/agent/test_startup_mcp_starter.py | Phase 4 | AC-2 | itself | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-174349 -->
