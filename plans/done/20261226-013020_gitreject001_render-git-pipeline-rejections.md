## Goal
- A git guard rejection is answered and audited as `<code>: <detail>`.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Which operations are protected; the Stage 5b string rejection.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
The rejection object is raised inside ValueError and audited with an empty code.

## Reason for Change
See the source Issue.

## Implementation Intent
Raise GitPolicyError and copy its code into the audit record.

## Requirements
- `REQ-001`: The response of a guard rejection is `<code>: <detail>` with is_error true.
- `REQ-002`: The audit record carries the same code and the dedup row is finalized.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Modify the file to raise `GitPolicyError` for a `Rejection`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/git/git_service.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Verified |
| `scripts/mcp_servers/git/git_server.py` | Modify the file to record the policy rejection's code. | REQ-002 requires it. | REQ-002 / AC-2 | `scripts/mcp_servers/git/git_server.py` (checked in Step 2) | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Verified |
| `tests/mcp_servers/git/test_git_rejection_rendering.py` | Create the new file to assert exact response text, audit code, and ledger state. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `tests/mcp_servers/git/` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/dispatch.py` | Handler exceptions finalize the dedup row as failed. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The response of a guard rejection is `<code>: <detail>` with is_error true.
- `AC-2` (`REQ-002`): The audit record carries the same code and the dedup row is finalized.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/git -q -n logical`.
- `REQ-002`: `uv run pytest tests/mcp_servers/git -q -n logical`.

## Documentation Impact
N/A: the documentation already states this form.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_server.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/git/test_git_rejection_rendering.py` | Create | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- Owner decision (recommended option): the `_validate_repo` rejection carries the same `Rejection` object, so it is fixed the same way.
- The Stage 5b plain string stays as it is, as the Issue's Required Changes state.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/mcp_servers/git/git_service.py` (REQ-001).
2. **Phase 2**
   - [x] Change `scripts/mcp_servers/git/git_server.py` (REQ-002).
3. **Phase 3**
   - [x] Change `tests/mcp_servers/git/test_git_rejection_rendering.py` (REQ-001, REQ-002).
4. **Phase 4**
   - [x] Run the validation plan (`REQ-001`, `REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/git -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Existing tests expect ValueError from the service. → **Mitigation**: They are updated to the typed error and keep asserting the refusal and its code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010724_gitreject001_render-git-pipeline-rejections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-013020
- **Related target files**: `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/git_server.py`, `tests/mcp_servers/git/test_git_rejection_rendering.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_service.py` | 1 | AC-1 | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/mcp_servers/git/git_server.py` | 2 | AC-2 | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/git/test_git_rejection_rendering.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/git/test_git_rejection_rendering.py` | 3 | AC-1, AC-2 | `tests/mcp_servers/git/test_git_rejection_rendering.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-013027 -->
