## Goal
- The mdq probe result is a named frozen dataclass and both users build the posture through one helper.

## Priority
Low

## Scope
- **In-Scope**: `HealthProbe` as a frozen dataclass, a public `probe_dependencies`, one posture helper, both call sites and the one test that unpacks the tuple.
- **Out-of-Scope**: What the probe checks, the `/health` body and `build_mdq_posture`.
- **Dependencies**: The srvref001 Plan edits the auth statements of `mdq_server.py` and is compatible. The srvref002 Issue is planned after this one.

## Background
`HealthProbe` is a seven-element tuple alias. The import-time posture build and `check_health` call the private `_collect_dependencies`, unpack all seven values and call `build_mdq_posture`.

## Problem
Positional unpacking of same-typed booleans is easy to get wrong when a value is added.

## Reason for Change
The same seven-value list is kept in three places.

## Implementation Intent
Return a dataclass and add one helper that turns it into the posture.

## Requirements
- `REQ-001`: `HealthProbe` is a frozen dataclass with the seven fields `deps`, `details`, `startup`, `db_file_present`, `schema_error`, `schema_checked` and `index_stats`, returned by the public function `probe_dependencies`.
- `REQ-002`: One helper `build_posture_from_probe(probe)` in `health_check.py` calls `build_mdq_posture`, and both `check_health` and `mdq_server` use it.
- `REQ-003`: The `/health` body and the posture fingerprint are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Modify: call `probe_dependencies` and read `deps` from the result. | It imports the private function and unpacks seven values. | REQ-001 / AC-1, AC-3 | `from mcp_servers.mdq.health_check import _collect_dependencies` and the seven-name unpacking in `test_health_reports_no_config_dependency` (checked in Step 2) | itself | Verified |
| `scripts/mcp_servers/mdq/health_check.py` | Modify: replace the tuple alias with the dataclass, rename the probe function and add the posture helper. | The result is positional. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2 | `HealthProbe = tuple[`, `def _collect_dependencies` and the unpacking in `check_health` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify: build the import-time posture from the probe result through the helper and drop the unused `build_mdq_posture` import. | It unpacks seven values. | REQ-002, REQ-003 / AC-1, AC-2 | Seven-name unpacking of `_collect_dependencies(_cfg)` and the `build_mdq_posture(` call; the unpacked names are used nowhere else (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/mdq_security_validation.py` | `build_mdq_posture` signature that the helper feeds. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n '_collect_dependencies' scripts tests` returns nothing, and the result of `probe_dependencies` is read only by field name.
- `AC-2` (REQ-002): `build_mdq_posture` is called in `health_check.py` only once, inside the helper.
- `AC-3` (REQ-003): `uv run pytest tests/mcp_servers tests/shared` passes with no health expectation changed.

## Tests
- `REQ-001`: the retargeted config test.
- `REQ-003`: existing mdq health and posture tests.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- The dataclass keeps the field names of the current unpacking, so reading is by name everywhere.
- `details` stays a mutable dictionary that `check_health` extends, as today; freezing prevents only reassignment.
- Overlap judgment: the srvref001 Plan changes the auth statements of `mdq_server.py`; compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/health_check.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path A: three files, internal to the mdq package; the probe function was private and `HealthProbe` has no importer outside the module (`rg`, checked in Step 3). Size: `health_check.py` 19210 B and `mdq_server.py` 24053 B stay under 32768 B; probe logic does not move.

## Implementation steps
1. **Phase 1: Update the test**
   - [ ] Change `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` (REQ-001).
2. **Phase 2: Introduce the type**
   - [ ] Change `scripts/mcp_servers/mdq/health_check.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Change `scripts/mcp_servers/mdq/mdq_server.py` (REQ-002, REQ-003).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/mcp_servers/mdq/health_check.py` (REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/mcp_servers/mdq/health_check.py` after commit and push; deploying is the user's decision.

### Release units
**Unit**: probe-type | **Phases**: 1, 2 | **Reason**: the test calls the new name

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| mdq probe search | Static | `rg -n '_collect_dependencies' scripts tests` | No match | Matches (definition, server, check_health, one test) |
| MCP and shared tests | Unit | `uv run pytest tests/mcp_servers tests/shared -q -n auto` | Pass | Pass (part of the full run: 20564 passed, 14 skipped) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A field is assigned in the wrong order when building the dataclass. → **Mitigation**: Construct it with keyword arguments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the config test | Completed | — | 20261223-161248 |  |
| 2 | Dataclass, helper and server | Completed | — | 20261223-161248 |  |
| 3 | Run the checks | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-161046_1_tests_mcp_servers_mdq_test_mdq_config_error_degradation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-161046_2_scripts_mcp_servers_mdq_health_check.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261223-161046_3_scripts_mcp_servers_mdq_mdq_server.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004354_srvref009_mdq-health-probe-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-024709
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`, `scripts/mcp_servers/mdq/health_check.py`, `scripts/mcp_servers/mdq/mdq_server.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | 1 | AC-1, AC-3 | `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes | `scripts/mcp_servers/mdq/health_check.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes | `scripts/mcp_servers/mdq/health_check.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/mcp_servers/mdq/health_check.py` | 2, 3 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_health.py`, `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/mcp_servers/mdq/mdq_server.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `scripts/mcp_servers/mdq/mdq_server.py` | 2 | AC-1, AC-2 | `tests/mcp_servers/mdq/test_mdq_health_posture.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-161046 -->
