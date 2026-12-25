## Goal
- Delete the five pass-through `_check()` helpers and construct `SecurityCheckResult` directly.

## Priority
Low

## Scope
- **In-Scope**: The five helpers and their call sites.
- **Out-of-Scope**: `SecurityCheckResult`, the posture contract, and check logic.
- **Dependencies**: Follows the `gitguard001` change to `git_security.py`.

## Background
Found by the `memo-issue.md` refactoring review pass over `scripts/mcp_servers/`.

## Problem
Five identical `_check()` functions only forward four arguments to the constructor.

## Reason for Change
Duplicate code and needless indirection.

## Implementation Intent
Mechanical replacement; the dataclass field order matches the positional arguments.

## Requirements
- `REQ-001`: No `_check()` helper remains under `scripts/mcp_servers`.
- `REQ-002`: Every check id, status, reason code, message, and order is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/common.py` | Modify: replace `_check(` with `SecurityCheckResult(` and delete the helper. | Pass-through wrapper. | `REQ-001` | AC-1 (checked in Step 2) | `def _check` forwarding to `SecurityCheckResult` | Verified |
| `scripts/mcp_servers/git/git_security.py` | Modify: replace `_check(` with `SecurityCheckResult(` and delete the helper. | Pass-through wrapper. | `REQ-001` | AC-1 (checked in Step 2) | `def _check` forwarding to `SecurityCheckResult` | Verified |
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | Modify: replace `_check(` with `SecurityCheckResult(` and delete the helper. | Pass-through wrapper. | `REQ-001` | AC-1 (checked in Step 2) | `def _check` forwarding to `SecurityCheckResult` | Verified |
| `scripts/mcp_servers/github/github_service_security.py` | Modify: replace `_check(` with `SecurityCheckResult(` and delete the helper. | Pass-through wrapper. | `REQ-001` | AC-1 (checked in Step 2) | `def _check` forwarding to `SecurityCheckResult` | Verified |
| `scripts/mcp_servers/shell/shell_security_checks.py` | Modify: replace `_check(` with `SecurityCheckResult(` and delete the helper. | Pass-through wrapper. | `REQ-001` | AC-1 (checked in Step 2) | `def _check` forwarding to `SecurityCheckResult` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/security/result_dto.py` | Field order | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "def _check\(" scripts/mcp_servers` finds nothing.
- `AC-2` (`REQ-002`): The posture and security-validation tests pass without edits.

## Tests
Existing posture and security-validation tests, unchanged. (`REQ-001`, `REQ-002`)

## Documentation Impact
N/A: no document names the helper.

## Assumptions
- None.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/common.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/git/git_security.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/cicd/cicd_service_guards.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/github/github_service_security.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/shell/shell_security_checks.py` | Modify: | Low | N/A | N/A | not applicable (rsynced) |

## Design
Path B: more than 3 files. No behavior change.

## Implementation steps
1. **Phase 1: Remove the pass-through helpers**
   - [ ] Implement the changes of the target rows (`REQ-001`, `REQ-002`; `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/cicd/cicd_service_guards.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/shell/shell_security_checks.py`)
   - [ ] Run `uv run pytest tests/mcp_servers` (`REQ-001`, `REQ-002`)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`; the user decides after commit and push (`REQ-001`, `REQ-002`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/file/common.py` | Unit | `uv run pytest tests/mcp_servers` | All pass | Pass (`tests/mcp_servers`); `diff-cover` baseline: vacuous (branch is `master`, no diff at plan time) |

## Risks
- **Risk**: A positional argument lands in the wrong field. → **Mitigation**: `SecurityCheckResult` fields are `check_id, status, reason_code, message` in that order and `__post_init__` rejects unknown reason codes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the pass-through helpers | Completed | — | 20261225-182721 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-182701_01_scripts_mcp_servers_file_common.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-182701_02_scripts_mcp_servers_git_git_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-182701_03_scripts_mcp_servers_cicd_cicd_service_guards.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-182701_04_scripts_mcp_servers_github_github_service_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261225-182701_05_scripts_mcp_servers_shell_shell_security_checks.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-165153_seccheck001_remove-check-wrapper-copies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-182654
- **Evidence revision**: e846faea79a02ec1f1db773ff448fe2119a5b7ce
- **Related target files**: `scripts/mcp_servers/file/common.py`, `scripts/mcp_servers/git/git_security.py`, `scripts/mcp_servers/cicd/cicd_service_guards.py`, `scripts/mcp_servers/github/github_service_security.py`, `scripts/mcp_servers/shell/shell_security_checks.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/file/common.py` | 1 | AC-1 | `def _check` forwarding to `SecurityCheckResult` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/git/git_security.py` | 1 | AC-1 | `def _check` forwarding to `SecurityCheckResult` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/cicd/cicd_service_guards.py` | 1 | AC-1 | `def _check` forwarding to `SecurityCheckResult` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/github/github_service_security.py` | 1 | AC-1 | `def _check` forwarding to `SecurityCheckResult` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/mcp_servers/shell/shell_security_checks.py` | 1 | AC-1 | `def _check` forwarding to `SecurityCheckResult` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-182701 -->
