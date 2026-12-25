## Goal
- mdq answers a path outside allowed_dirs identically whether or not it exists.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: `allowed_dirs` semantics.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Existence is tested before authorization in outline, index_paths, and refresh_index.

## Reason for Change
See the source Issue.

## Implementation Intent
Authorize first, then test existence.

## Requirements
- `REQ-001`: A path outside allowed_dirs raises the authorization error whether or not it exists.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_decision.py` | Modify the file to authorize before the existence test in `_validated_indexable_path()`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/index_decision.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Verified |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify the file to authorize before the existence test in `outline` and `_validate_paths()`. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/mcp_servers/mdq/mdq_service.py` (checked in Step 2) | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Verified |
| `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Modify the file to cover the absent outside path for each tool. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/mcp_servers/mdq/test_mdq_path_jail.py` (checked in Step 2) | itself | Verified |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify the file to state the order of the checks under Path Control. | REQ-001 requires it. | REQ-001 / AC-1 | `docs/22_mcp/mcp_04_04_mdq.md` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/mdq/auth.py` | `authorize_path()` judges a missing path. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A path outside allowed_dirs raises the authorization error whether or not it exists.

## Tests
- `REQ-001`: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Documentation Impact
Path Control states the check order.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/index_decision.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/mcp_servers/mdq/mdq_service.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Modify | Low | N/A | N/A | not applicable |
| `docs/22_mcp/mcp_04_04_mdq.md` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- A missing path inside the roots keeps its current answer.
- A call naming an absent path outside the roots is now refused instead of partially succeeding; this is the fix.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/mcp_servers/mdq/index_decision.py` (REQ-001).
2. **Phase 2**
   - [x] Change `scripts/mcp_servers/mdq/mdq_service.py` (REQ-001).
3. **Phase 3**
   - [x] Change `tests/mcp_servers/mdq/test_mdq_path_jail.py` (REQ-001).
4. **Phase 4**
   - [x] Change `docs/22_mcp/mcp_04_04_mdq.md` (REQ-001).
5. **Phase 5**
   - [x] Run the validation plan (`REQ-001`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A caller that relied on an absent outside path being skipped is now refused. → **Mitigation**: It is the same answer an existing outside path already gets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |
| 4 | Phase 4 | Completed |  |  |  |
| 5 | Phase 5 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-011101_mdqexist001_authorize-before-existence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-011220
- **Related target files**: `scripts/mcp_servers/mdq/index_decision.py`, `scripts/mcp_servers/mdq/mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_path_jail.py`, `docs/22_mcp/mcp_04_04_mdq.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/index_decision.py` | 1 | AC-1 | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/mcp_servers/mdq/mdq_service.py` | 2 | AC-1 | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | 3 | AC-1 | `tests/mcp_servers/mdq/test_mdq_path_jail.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_04_mdq.md` | 4 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-011230 -->
