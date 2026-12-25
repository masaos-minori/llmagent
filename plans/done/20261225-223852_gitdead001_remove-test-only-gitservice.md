## Goal
- Delete git server members no production code reads and the test mocks of a never-called method.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: What the pipeline records or checks.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`rg _open_repo scripts` finds only its definition in `git_service.py`; `test_git_security_compliance.py` assigns or patches `svc._open_repo` in several tests, which therefore mock nothing. In `write_protection_pipeline.py`, `rg` over `scripts tests tools` finds no caller of `all_stages_succeeded` or `last_failed_stage`; failed stages are never recorded, so they can only return True and None.

## Reason for Change
See the source Issue.

## Implementation Intent
Delete `_open_repo`, the two properties and `PipelineStage.failed`; drop the inert mocks and keep every other assertion.

## Requirements
- `REQ-001`: `_open_repo`, `all_stages_succeeded`, `last_failed_stage` and `PipelineStage.failed` are gone; stage order, `stages`, `record_stage` and `INV-09` are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Delete `_open_repo`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/git_service.py` `_open_repo` (checked in Step 2) | `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Delete `all_stages_succeeded`, `last_failed_stage`, `PipelineStage.failed`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/write_protection_pipeline.py` `last_failed_stage` (checked in Step 2) | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_service_dispatch.py` | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Follow the change; keep every assertion. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/git/test_git_security_compliance.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `_open_repo`, `all_stages_succeeded`, `last_failed_stage` and `PipelineStage.failed` are gone; stage order, `stages`, `record_stage` and `INV-09` are unchanged. `uv run pytest tests/mcp_servers/git -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/git -q`.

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
| `scripts/mcp_servers/git/git_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- Pure deletion.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/write_protection_pipeline.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan and update `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py` (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/git -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A test relied on a mock. → **Mitigation**: Run the git tests; do not weaken one.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | — | — |  |
| 2 | Phase 2 | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-223957_01_scripts_mcp_servers_git_git_service.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-223957_02_scripts_mcp_servers_git_write_protection_pipeline.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210915_gitdead001_remove-test-only-gitservice.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-223852
- **Evidence revision**: 0000000000000000000000000000000000000000
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_service.py` | 1 | AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/write_protection_pipeline.py` | 1 | AC-1 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-223957 -->
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_service_dispatch.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_service_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_security_compliance.py` | 2 | AC-1 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
