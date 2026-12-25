## Goal
- Restore config type checking in the GitHub service classes and hoist repeated local imports.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Error mapping and search scoping.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The file, issues, pull request, repository and business classes override `__init__` with only `super().__init__(gh, cfg)` and type `cfg` as `Any`. `github_service_security.py` repeats function-local imports from `github_models_config` although it already imports `GitHubConfig` from that module at the top.

## Reason for Change
See the source Issue.

## Implementation Intent
Delete the five passthrough `__init__` methods; type the base `gh: Github`; import the `github_models_config` names once at the top.

## Requirements
- `REQ-001`: No runtime change; no subclass defines a passthrough `__init__`; the security module has one `github_models_config` import statement.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_service_security.py` | Type `gh`; hoist the imports. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_security.py` `_assert_allowed_repo` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_file.py` | Delete the passthrough `__init__`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_file.py` `__init__` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_issues.py` | Delete the passthrough `__init__`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_issues.py` `__init__` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_pull_requests.py` | Delete the passthrough `__init__`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_pull_requests.py` `__init__` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_repository.py` | Delete the passthrough `__init__`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_repository.py` `__init__` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |
| `scripts/mcp_servers/github/github_service_business.py` | Delete the passthrough `__init__`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/github/github_service_business.py` `__init__` (checked in Step 2) | `tests/mcp_servers/github/test_service_security.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): No runtime change; no subclass defines a passthrough `__init__`; the security module has one `github_models_config` import statement. `uv run pytest tests/mcp_servers/github -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/github -q`.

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
| `scripts/mcp_servers/github/github_service_security.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_file.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_issues.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_pull_requests.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_repository.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_business.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- `self._gh` stays `Any`, so no call site is retyped.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/github/github_service_file.py`, `scripts/mcp_servers/github/github_service_issues.py`, `scripts/mcp_servers/github/github_service_pull_requests.py`, `scripts/mcp_servers/github/github_service_repository.py`, `scripts/mcp_servers/github/github_service_business.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/github -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Stricter types raise mypy errors. → **Mitigation**: Run mypy on the package.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-225439 | 20261225-225439 |  |
| 2 | Phase 2 | Completed | 20261225-225439 | 20261225-225439 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-225336_01_scripts_mcp_servers_github_github_service_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225336_02_scripts_mcp_servers_github_github_service_file.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225336_03_scripts_mcp_servers_github_github_service_issues.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225336_04_scripts_mcp_servers_github_github_service_pull_requests.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225336_05_scripts_mcp_servers_github_github_service_repository.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-225336_06_scripts_mcp_servers_github_github_service_business.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210917_ghtype001_remove-passthrough-constructors-and.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223858
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/github/github_service_file.py`, `scripts/mcp_servers/github/github_service_issues.py`, `scripts/mcp_servers/github/github_service_pull_requests.py`, `scripts/mcp_servers/github/github_service_repository.py`, `scripts/mcp_servers/github/github_service_business.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_file.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_issues.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_pull_requests.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_repository.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_business.py` | 1 | AC-1 | `tests/mcp_servers/github/test_service_security.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-225336 -->
