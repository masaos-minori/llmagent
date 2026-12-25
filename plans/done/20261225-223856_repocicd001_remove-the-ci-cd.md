## Goal
- Remove the CI/CD service's dependency on a concrete backend for slug splitting.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Other backend delegation.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_parse_repo` imports `GitHubActionsCompositeBackend` inside the function and calls its `_split_repo`, which imports `GitHubActionsBackend` inside the function and calls its `_split_repo`. No production backend code calls either `_split_repo`.

## Reason for Change
See the source Issue.

## Implementation Intent
One `split_repo_slug` function in `cicd_models.py`, used by `_parse_repo` and `canonical_repo_key`; delete both `_split_repo` methods.

## Requirements
- `REQ-001`: The `CicdValidationError` message and the allowlist-before-split order are unchanged; the service imports no concrete backend.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/cicd/cicd_models.py` | Add `split_repo_slug`; use it in `canonical_repo_key`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/cicd/cicd_models.py` `canonical_repo_key` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_business.py` | Call `split_repo_slug`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/cicd/cicd_service_business.py` `_parse_repo` (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | Delete `_split_repo`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/cicd/cicd_service_github_actions.py` `_split_repo` (checked in Step 2) | `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py` | Delete `_split_repo`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py` `_split_repo` (checked in Step 2) | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_defs.py` | Delete the unused part-count constant. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/cicd/cicd_service_defs.py` `_GITHUB_API_BASE` section (checked in Step 2) | `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | Verified |
| `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` (checked in Step 2) | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The `CicdValidationError` message and the allowlist-before-split order are unchanged; the service imports no concrete backend. `uv run pytest tests/mcp_servers/cicd -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/cicd -q`.

## Documentation Impact
N/A: internal cleanup.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/cicd/cicd_models.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_service_business.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `_parse_repo` stays as the service entry point so its tests are unchanged.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`, `scripts/mcp_servers/cicd/cicd_service_defs.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan and update `tests/mcp_servers/cicd/test_service_github_actions_composite.py` (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/cicd -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Message drift. → **Mitigation**: Reuse the identical f-string.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-225054 | 20261225-225054 |  |
| 2 | Phase 2 | Completed | 20261225-225054 | 20261225-225054 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-224929_01_scripts_mcp_servers_cicd_cicd_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224929_02_scripts_mcp_servers_cicd_cicd_service_business.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224929_03_scripts_mcp_servers_cicd_cicd_service_github_actions.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224929_04_scripts_mcp_servers_cicd_cicd_service_github_actions_composite.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-224929_05_scripts_mcp_servers_cicd_cicd_service_defs.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210916_repocicd001_remove-the-ci-cd.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223856
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/mcp_servers/cicd/cicd_service_defs.py`, `scripts/mcp_servers/cicd/cicd_models.py`, `scripts/mcp_servers/cicd/cicd_service_business.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions.py`, `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py`, `tests/mcp_servers/cicd/test_service_github_actions_composite.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_models.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_business.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_cicd_mcp_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_github_actions.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_github_actions_composite.py` | 1 | AC-1 | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | 2 | AC-1 | `tests/mcp_servers/cicd/test_service_github_actions_composite.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_defs.py` | 1 | AC-1 | `tests/mcp_servers/cicd` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-224929 -->
