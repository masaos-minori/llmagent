## Goal
- Remove the `ServiceWarning.url` field that production code writes and never reads.

## Priority
Low

## Scope
- **In-Scope**: The field, the `url` parameters and arguments that only fill it, and their tests.
- **Out-of-Scope**: Readiness classification, message strings, `McpHealthProbeResult`.
- **Dependencies**: N/A: none

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/agent/shared/`.

## Problem
`scripts/agent/shared/health_models.py` `ServiceWarning` has a `url` field. `scripts/agent/services/mcp_health.py` fills it at every construction site, and `_capability_warning` and `_posture_warning` take a `url` parameter only for that. Readers use `label` and `message` (`check_service_health`, `remediation_for`, `HealthCheckResult.warning_messages`, `scripts/agent/startup_validation.py`). The only read of `.url` on a warning is `test_warning_carries_the_configured_url` in `tests/agent/test_mcp_health_posture.py` (`rg -n 'warnings\[0\]\.url|errors\[0\]\.url' scripts tests`).

## Reason for Change
The field suggests the URL reaches the operator through it; it reaches the operator only inside `message` where that is intended.

## Implementation Intent
Delete the field, then the construction arguments and the server URL lookup.

## Requirements
- `REQ-001`: `ServiceWarning` has only `label` and `message`, and no code passes a URL to it.
- `REQ-002`: Every message string, label, and error/warning ordering is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify `ServiceWarning`: remove `url`. | Unread field. | `REQ-001` | `ServiceWarning.url`; readers use `label` and `message` in `scripts/agent/startup_validation.py` (checked in Step 2) | `tests/agent/test_mcp_health_posture.py` | Verified |
| `scripts/agent/services/mcp_health.py` | Modify the construction sites, `_capability_warning`, `_posture_warning`, and `_check_postures`. | They pass `url` only to fill the field. | `REQ-001`, `REQ-002` | `ServiceWarning(label=..., url=...)` sites (checked in Step 2) | `tests/agent/test_mcp_health_posture.py` | Verified |
| `tests/agent/test_mcp_health_posture.py` | Remove `test_warning_carries_the_configured_url`. | It only asserts the removed field. | `REQ-001` | `result.warnings[0].url` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_memory_failures.py` | Remove the `url` argument of the `ServiceWarning` fixture. | Constructor signature changes. | `REQ-001` | `ServiceWarning(` with `url=` (checked in Step 2) | itself | Verified |
| `tests/agent/test_startup_severity_classification.py` | Remove the `url` argument of the `ServiceWarning` fixtures. | Constructor signature changes. | `REQ-001` | two `ServiceWarning(` with `url=` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_validation.py` | Only production reader | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `ServiceWarning` has two fields and mypy passes.
- `AC-2` (`REQ-002`): No message or label assertion changes and `tests/agent` passes.

## Tests
Existing posture and startup tests cover messages and ordering (`REQ-002`); delete the URL-only test (`REQ-001`).

## Documentation Impact
N/A: no `docs/*.md` describes the field; regenerate reference tables only on reported drift.

## Assumptions
- `ServiceWarning` is not serialized; no `asdict` or repr consumer exists for it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/shared/health_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/services/mcp_health.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_mcp_health_posture.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_startup_memory_failures.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_startup_severity_classification.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: more than 3 files. Delete the field, then the construction arguments and the server URL lookup. No module boundary, schema, or configuration changes.

## Implementation steps
1. **Phase 1: Remove ServiceWarning.url and its writers**
   - [ ] Remove the field and every argument, parameter, and lookup that fills it (`REQ-001`, `REQ-002`; `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_health.py`)
   - [ ] Update the three test files (`REQ-001`; `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/test_startup_severity_classification.py`)
   - [ ] Run `uv run pytest tests/agent` (`REQ-002`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/services/mcp_health.py` | Unit | `uv run pytest tests/agent` | All pass | Pass; `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: Removing the lookup in `_check_postures` changes a failure mode. → **Mitigation**: `gates` is built from the same `mcp_servers` mapping, so the lookup cannot raise today.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove ServiceWarning.url and its writers | Completed | — | 20261225-180635 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-175921_01_scripts_agent_shared_health_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175921_02_scripts_agent_services_mcp_health.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175921_03_tests_agent_test_mcp_health_posture.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175921_04_tests_agent_test_startup_memory_failures.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-175921_05_tests_agent_test_startup_severity_classification.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164715_svcwarnurl001_remove-the-unread-servicewarning.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-175718
- **Evidence revision**: aba1018d777e735984d4246f5cefd4701e4001a9
- **Related target files**: `scripts/agent/shared/health_models.py`, `scripts/agent/services/mcp_health.py`, `tests/agent/test_mcp_health_posture.py`, `tests/agent/test_startup_memory_failures.py`, `tests/agent/test_startup_severity_classification.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1-3 | `scripts/agent/shared/health_models.py` | 1 | AC-1 | `tests/agent/test_mcp_health_posture.py` | Explicit in issue |
| REQ-001 | Required Changes 1-3 | `scripts/agent/services/mcp_health.py` | 1 | AC-1 | `tests/agent/test_mcp_health_posture.py` | Explicit in issue |
| REQ-002 | Constraints | `scripts/agent/services/mcp_health.py` | 1 | AC-2 | `tests/agent/test_mcp_health_posture.py` | Explicit in issue |
| REQ-001 | Required Changes 1-3 | `tests/agent/test_mcp_health_posture.py` | 1 | AC-1 | `tests/agent/test_mcp_health_posture.py` | Explicit in issue |
| REQ-001 | Required Changes 1-3 | `tests/agent/test_startup_memory_failures.py` | 1 | AC-1 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-001 | Required Changes 1-3 | `tests/agent/test_startup_severity_classification.py` | 1 | AC-1 | `tests/agent/test_startup_severity_classification.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-175921 -->
