## Goal
- One definition decides which MCP servers are HTTP subprocess servers, used by startup and lifecycle routing.

## Priority
Low

## Scope
- **In-Scope**: Make the router predicate public, use it at every site including `restart`, delete the starter copy, and regenerate the references.
- **Out-of-Scope**: Startup modes, transports, and `shared/mcp_config.py`.
- **Dependencies**: The outcome fix (startref003) and the unused-surface cleanup (startref005) edit other statements of the router.

## Background
An archived Plan (startuprev003) introduced the starter copy.

## Problem
`_is_subprocess_http` in the starter and `_is_http_subprocess_server` in the router test the same conditions; `restart()` tests only `startup_mode`.

## Reason for Change
Startup spawn selection and lifecycle routing must agree on which servers they own.

## Implementation Intent
Keep the function in the router module, which the starter already imports from, and name it publicly.

## Requirements
- `REQ-001`: `lifecycle_router.py` defines one public `is_http_subprocess_server()` and uses it in `ensure_ready`, `restart`, and `get_subprocess_server_configs`.
- `REQ-002`: The starter imports and uses it and defines no predicate of its own.
- `REQ-003`: Behavior is unchanged, including the `restart` warning for a server that is not a subprocess server.
- `REQ-004`: The generated API manifest and page list the new public function.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify the module: rename the predicate to a public name and use it in `restart`. | One shared definition is needed. | `REQ-001`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/lifecycle_router.py` `def _is_http_subprocess_server(`, `cfg.startup_mode != StartupMode.SUBPROCESS` in `restart` (checked in Step 2) | `tests/agent/test_lifecycle.py` | Verified |
| `scripts/agent/startup_mcp_starter.py` | Modify the starter to import the router predicate and delete its copy and unused imports. | It duplicates the rule. | `REQ-002`, `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/startup_mcp_starter.py` `def _is_subprocess_http(`; already imports `StartSuppressedError` from the router (checked in Step 2) | `tests/agent/test_startup_mcp_starter.py` | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate the manifest with the new function entry. | It mirrors public symbols. | `REQ-004` / `AC-3` | `registry/manifests/agent_api.yaml` lists public `scripts/agent` functions (checked in Step 3) | `N/A: drift-checked by the generator` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate the generated block with the new row. | It is rendered from the manifest. | `REQ-004` / `AC-3` | `docs/23_agent/agent_13_reference-api-generated.md` generated table (checked in Step 3) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_config.py` | `TransportType` has the single member `HTTP`. | `REQ-003` |
| `tools/generate_reference_table.py` | Regenerates the manifest and page. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): Exactly one definition of the predicate exists, and `rg` finds no `_is_subprocess_http`.
- `AC-2` (`REQ-003`): Starter and router tests pass unchanged.
- `AC-3` (`REQ-004`): `generate_reference_table.py --check --type agent` exits 0.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: Existing starter, lifecycle, and factory tests.
- `REQ-004`: Generator drift check.

## Documentation Impact
Only the generated API page changes (`REQ-004`).

## Assumptions
- Using the predicate in `restart` cannot change behavior for a real config, because `TransportType` has one member.
- The overlaps with the other lifecycle-router Plan (startref003) are compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/lifecycle_router.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_mcp_starter.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: adds a public function.
- Option chosen: public function in the router. A property on `McpServerConfig` would touch the shared config model for two agent callers; importing a private name across modules is avoided.
- Consumer scan (`rg`): no test or document references either helper.
- Import direction: the starter already depends on the router, so no new layer edge.

## Implementation steps
1. **Phase 1: Router**
   - [ ] Rename it and use it in `restart` (`REQ-001`, `REQ-003`; `scripts/agent/lifecycle_router.py`).
2. **Phase 2: Starter**
   - [ ] Replace the copy (`REQ-002`, `REQ-003`; `scripts/agent/startup_mcp_starter.py`).
3. **Phase 3: Generated references**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and keep only this symbol's hunks (`REQ-004`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-003`; `scripts/agent/lifecycle_router.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/startup_mcp_starter.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Router and starter | Unit | `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py` | All pass | Pass (within 519 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: Regeneration pulls in drift from parallel work. → **Mitigation**: Keep only this symbol's hunks and report other drift.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Publish the predicate | Completed | — | 20261223-131329 |  |
| 2 | Use the shared predicate | Completed | — | 20261223-131329 |  |
| 3 | Regenerate | Completed | — | 20261223-131329 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131329 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-124329_01_scripts_agent_lifecycle_router.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261223-124329_02_scripts_agent_startup_mcp_starter.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-124329_03_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-124329_04_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002428_startref008_subprocess-predicate-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013754
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/lifecycle_router.py`, `scripts/agent/startup_mcp_starter.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/lifecycle_router.py` | 1, 4 | AC-1, AC-2 | `tests/agent/test_lifecycle.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/startup_mcp_starter.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_startup_mcp_starter.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/agent/startup_mcp_starter.py` | 2, 4 | AC-1, AC-2 | `tests/agent/test_startup_mcp_starter.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `registry/manifests/agent_api.yaml` | 3 | AC-3 | Drift check | Derived from confirmed evidence |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-3 | Drift check | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-124329 -->
