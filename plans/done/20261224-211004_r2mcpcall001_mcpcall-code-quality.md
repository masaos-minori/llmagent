## Goal
- MCP call preparation, approval, and status code is split into smaller functions with explicit errors.

## Priority
Medium

## Scope
- **In-Scope**: the rows of `Implementation Target Files`.
- **Out-of-Scope**: `TRY003`, `TRY004`, `PLR0913`; sites kept unchanged: `os.path.basename`/`dirname` in `tool_policy.py` (`Path.name` drops a trailing slash, which would widen auto-approval); `"""...""".split()` flag lists in `tool_policy.py` (a literal list would be much longer and harder to review); `_coerce_path_value(val: Any)` (arbitrary JSON value).
- **Dependencies**: N/A: none

## Background
Sites were measured with ruff and an AST line count; see the source Issue.

## Problem
Long functions, idiom gaps, and dropped exception causes listed in the source Issue.

## Reason for Change
The owner asked to split long functions, apply Python idiom and type hints, make error handling explicit, and merge small files.

## Implementation Intent
Extract private helpers, chain causes, apply idiom, name constants; keep behavior.

## Requirements
- `REQ-001`: Each listed site is resolved or recorded as intentionally unchanged, with no behavior change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/mcp_health.py` | Refactor mcp_health.py | Split `check_service_health` into endpoint and posture checks. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/mcp_status.py` | Refactor mcp_status.py | Replace the silent `pass` with `contextlib.suppress`. Chain the unknown-tier cause. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/tool_approval.py` | Refactor tool_approval.py | Extract the preview step from `_decide_approval`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/tool_loop_guard.py` | Refactor tool_loop_guard.py | Use `contextlib.suppress` for the logging failure; return the comparison; name the minimum tool count. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/tool_preparation.py` | Refactor tool_preparation.py | Extract raw-call parsing from `_prepare_one`; name the control-character bounds. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/tool_policy.py` | Refactor tool_policy.py | Extract the `shell_run` branch from `_special_case_risk`. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/tool_runner.py` | Refactor tool_runner.py | Merge the nested condition. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/agent/services/mcp_tool_discovery.py` | Refactor mcp_tool_discovery.py | Absorb `shared/tool_routing_validation.py`, its only importer. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |
| `scripts/shared/tool_routing_validation.py` | Refactor tool_routing_validation.py | Delete after the merge. | REQ-001 | the sites listed in the source Issue (checked in Step 3) | `tests/agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_health.py` | Current behavior | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests under `tests/agent` pass and the static gates are clean.

## Tests
- `REQ-001`: Existing tests: `tests/agent`.

## Documentation Impact
N/A: no documented name moves.

## Assumptions
- Implementation result: tool_routing_validation.py was not merged (ADR-003 names it; ADR-019 covers agent/ and mcp_servers/ only).
- Existing tests pin the behavior of the refactored code.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/mcp_health.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/mcp_status.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/tool_approval.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/tool_loop_guard.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/tool_preparation.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/tool_policy.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/tool_runner.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/agent/services/mcp_tool_discovery.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |
| `scripts/shared/tool_routing_validation.py` | Modify | Low | N/A | N/A | Redeploy of `scripts/` required |

## Design
Sites read at HEAD. Kept unchanged: `os.path.basename`/`dirname` in `tool_policy.py` (`Path.name` drops a trailing slash, which would widen auto-approval); `"""...""".split()` flag lists in `tool_policy.py` (a literal list would be much longer and harder to review); `_coerce_path_value(val: Any)` (arbitrary JSON value).

## Implementation steps
1. **Phase 1: Refactor**
   - [x] Refactor mcp_health.py (`scripts/agent/services/mcp_health.py`; REQ-001)
   - [x] Refactor mcp_status.py (`scripts/agent/services/mcp_status.py`; REQ-001)
   - [x] Refactor tool_approval.py (`scripts/agent/tool_approval.py`; REQ-001)
   - [x] Refactor tool_loop_guard.py (`scripts/agent/tool_loop_guard.py`; REQ-001)
   - [x] Refactor tool_preparation.py (`scripts/agent/tool_preparation.py`; REQ-001)
   - [x] Refactor tool_policy.py (`scripts/agent/tool_policy.py`; REQ-001)
   - [x] Refactor tool_runner.py (`scripts/agent/tool_runner.py`; REQ-001)
   - [x] Refactor mcp_tool_discovery.py (`scripts/agent/services/mcp_tool_discovery.py`; REQ-001)
   - [x] Refactor tool_routing_validation.py (`scripts/shared/tool_routing_validation.py`; REQ-001)
2. **Phase 2: Deployment and verification**
   - [x] Run the static gates and the test suites; record that deployment through `skills/deploy/SKILL.md` needs the change committed, pushed, and approved by the user.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Targeted tests | Unit | `uv run pytest tests/agent -q` | No new failure | Passing at HEAD before the change |
| Static gates | Static | `uv run ruff check scripts/ tests/`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports` | No finding | Clean at HEAD fb87250b3 |
| Coverage of changed lines | Unit | `rules/toolchain.md` section 7 (`diff-cover`) | Meets that section's threshold | Recorded at the full-suite run |

## Risks
- **Risk**: A refactor changes behavior → **Mitigation**: keep messages, exception types, and ordering; run the existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Refactor | Completed | 2026-12-24 | 2026-12-24 | |
| 2 | Deployment and verification | Completed | 2026-12-24 | 2026-12-24 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| 20261224-211006_01_scripts_agent_services_mcp_health.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_02_scripts_agent_services_mcp_status.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_03_scripts_agent_tool_approval.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_04_scripts_agent_tool_loop_guard.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_05_scripts_agent_tool_preparation.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_06_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_07_scripts_agent_tool_runner.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_08_scripts_agent_services_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| 20261224-211006_09_scripts_shared_tool_routing_validation.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-205521_r2mcpcall001_mcpcall-code-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-211004
- **Evidence revision**: fb87250b3e514dd4ab7751a9de2abe7707bad9a9
- **Related target files**: `scripts/agent/services/mcp_health.py`, `scripts/agent/services/mcp_status.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_loop_guard.py`, `scripts/agent/tool_preparation.py`, `scripts/agent/tool_policy.py`, `scripts/agent/tool_runner.py`, `scripts/agent/services/mcp_tool_discovery.py`, `scripts/shared/tool_routing_validation.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/services/mcp_health.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/mcp_status.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_approval.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_loop_guard.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_preparation.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_runner.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/services/mcp_tool_discovery.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/tool_routing_validation.py` | 1 | AC-1 | `tests/agent` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-211006 -->
