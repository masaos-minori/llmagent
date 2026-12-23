## Goal
- The `/mcp status` probe returns a named result and interprets each health body once, with identical output.

## Priority
Low

## Scope
- **In-Scope**: A private dataclass for the HTTP probe result, `McpProbeResult.interpretation`, the formatter using it, and removal of the unused reason value and the local import.
- **Out-of-Scope**: Probe concurrency and timeouts; the values of existing `McpProbeResult` fields; `interpret_health_body()`.
- **Dependencies**: The mcpcallref004 Plan also edits `cmd_mcp.py` and comes first.
  - **Depends on**: plans/20261223-020736_mcpcallref004_serialization-stats-single-source.md | phase all | both edit cmd_mcp.py and test_cmd_mcp.py

## Background
`McpProbeResult` carries `self_reported_status`, `dependency_summary` and `details_summary`, which are read outside the formatter.

## Problem
`_get_http_status_with_interpretation()` returns a ten-element tuple from three return statements, the fifth element is never read, `cmd_mcp._format_health_interpretation()` interprets the same body again, and `McpHealthProbeResult` is imported twice.

## Reason for Change
Large positional returns are fragile and two interpretations can diverge.

## Implementation Intent
Return `_HttpHealthStatus`; carry `HealthInterpretation | None` on `McpProbeResult` (default None) and call `interpret_health_body()` in the formatter only when it is None.

## Requirements
- `REQ-001`: The HTTP probe method returns a named dataclass without the unused reason value, and the local import is removed.
- `REQ-002`: The service fills `McpProbeResult.interpretation` for every probe result, including an empty body, and leaves it None only when interpretation raised; the formatter interprets only when it is None.
- `REQ-003`: `/mcp status` output, including redaction, is unchanged, and the existing fields keep today's values.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Add an optional `interpretation` field of type `HealthInterpretation`, default None, to `McpProbeResult` with its docstring line. | Carries the interpretation to the formatter. | REQ-002 / AC-2 | `class McpProbeResult` (frozen dataclass, fields to `parse_failure_reason`) (checked in Step 3) | `tests/agent/services/test_agent_mcp_status.py` | Verified |
| `scripts/agent/services/mcp_status.py` | Modify: add `_HttpHealthStatus`, return it from the three paths, interpret every body, pass the result into `McpProbeResult` and remove the local import and reason value. | It returns the tuple. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2 | Ten-element return type, `_body_reason`, `from agent.shared.health_models import McpHealthProbeResult` inside the method (checked in Step 2) | `tests/agent/services/test_agent_mcp_status.py` | Verified |
| `scripts/agent/commands/cmd_mcp.py` | Modify `_format_health_interpretation()` to use `result.interpretation` first. | It interprets a second time. | REQ-002, REQ-003 / AC-2, AC-3 | `interp = interpret_health_body(result.body)` (checked in Step 2) | `tests/agent/commands/test_cmd_mcp.py` | Verified |
| `tests/agent/services/test_agent_mcp_status.py` | Modify the two tuple unpackings to attributes and add the interpretation cases. | They unpack the tuple. | REQ-001, REQ-002 / AC-1, AC-2 | Unpackings at lines 122 and 160 (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_cmd_mcp.py` | Add the single-call and identical-output cases. | Nothing pins them. | REQ-002, REQ-003 / AC-2, AC-3 | `McpProbeResult(` built without the new field at lines 1082 to 1142 (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/shared/health_models.py` | `interpret_health_body()` and `HealthInterpretation`. | REQ-002 |
| `tests/mcp_servers/shell/test_readiness_agreement.py` | Asserts `self_reported_status`; must pass unchanged. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): No tuple return above three elements remains in `mcp_status.py`.
- `AC-2` (REQ-002): `interpret_health_body()` runs once per server per status call when it succeeds.
- `AC-3` (REQ-003): Output is identical for an OK body, a contract-violating body, an empty body and an unreachable server, and the error line still appears when interpretation raises.

## Tests
- `REQ-002`: patch `interpret_health_body` in both modules and count calls; raise from it and check `interpretation is None` and the error line.
- `REQ-003`: capture formatter output for the four bodies from a row with and without `interpretation` and compare.

## Documentation Impact
N/A: output unchanged and no new public symbol.

## Assumptions
- An empty body yields `HealthInterpretation` with status `unknown`, the same object the formatter computes today, while `self_reported_status` on the row stays empty.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/models.py` | Modify | Low | 13 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_status.py` | Modify | Low | 9 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_mcp.py` | Modify | Low | 7 | High (98% single author) | not applicable (rsynced) |
| `tests/agent/services/test_agent_mcp_status.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_mcp.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- `_HttpHealthStatus` (frozen dataclass, private): `availability`, `sandbox`, `restart_recommended`, `operator_action_required`, `parse_failure_reason`, `interpretation`, `probe_result`.
- The row's `self_reported_status`, `dependency_summary` and `details_summary` are copied from the interpretation only when the body is a non-empty dict, which keeps today's values.
- The formatter keeps the call inside its `try`: `interp = result.interpretation or interpret_health_body(result.body)`.
- `McpProbeResult.parse_failure_reason` (probe parse error) and `interpretation.parse_failure_reason` (contract violation) both stay.
- Consumer scan: rows built directly by tests rely on the default; no other caller of the private method outside the service test.
- Layering: `agent.services.models` imports `agent.shared.health_models`, which imports no service module.

## Implementation steps
1. **Phase 1: Core Logic Implementation**
   - [ ] Add the field (REQ-002; `scripts/agent/services/models.py`)
   - [ ] Replace the tuple and fill the field (REQ-001 to REQ-003; `scripts/agent/services/mcp_status.py`)
   - [ ] Use the field in the formatter (REQ-002, REQ-003; `scripts/agent/commands/cmd_mcp.py`)
2. **Phase 2: Tests**
   - [ ] Update the service tests (REQ-001, REQ-002; `tests/agent/services/test_agent_mcp_status.py`)
   - [ ] Add the command cases (REQ-002, REQ-003; `tests/agent/commands/test_cmd_mcp.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-003)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
**Unit**: named result | **Phases**: 1, 2 | **Reason**: phase 1 breaks the tuple unpackings in the service test until phase 2.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Three test modules | Unit | `uv run pytest tests/agent/services/test_agent_mcp_status.py tests/agent/commands/test_cmd_mcp.py tests/mcp_servers/shell/test_readiness_agreement.py` | All pass | 112 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A row field changes value for an empty body → **Mitigation**: copy the fields only for a non-empty dict and assert it
- **Risk**: An import cycle through `models` → **Mitigation**: `lint-imports` and the test run

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Named result and carried interpretation | Completed | — | 20261223-201713 |  |
| 2 | Update and add cases | Completed | — | 20261223-201713 |  |
| 3 | Verify and hand off deployment | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-095034_01_scripts_agent_services_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-095034_02_scripts_agent_services_mcp_status.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-095034_03_scripts_agent_commands_cmd_mcp.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-095034_04_tests_agent_services_test_agent_mcp_status.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003818_mcpcallref010_mcp-status-result-tuple.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020814
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/services/models.py`, `scripts/agent/services/mcp_status.py`, `scripts/agent/commands/cmd_mcp.py`, `tests/agent/services/test_agent_mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes: carry the interpretation | `scripts/agent/services/models.py` | 1 | AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: named type | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |
| REQ-002 | Required Changes: carry the interpretation | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: output unchanged | `scripts/agent/services/mcp_status.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |
| REQ-002 | Required Changes: carry the interpretation | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: output unchanged | `scripts/agent/commands/cmd_mcp.py` | 1 | AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Explicit in issue |
| REQ-001 | Required Changes: named type | `tests/agent/services/test_agent_mcp_status.py` | 2 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Explicit in issue |
| REQ-002 | Required Changes: carry the interpretation | `tests/agent/services/test_agent_mcp_status.py` | 2 | AC-1, AC-2 | `tests/agent/services/test_agent_mcp_status.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: carry the interpretation | `tests/agent/commands/test_cmd_mcp.py` | 2 | AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Confirmed by repository evidence |
| REQ-003 | Constraints: output unchanged | `tests/agent/commands/test_cmd_mcp.py` | 2 | AC-2, AC-3 | `tests/agent/commands/test_cmd_mcp.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-095034 -->
