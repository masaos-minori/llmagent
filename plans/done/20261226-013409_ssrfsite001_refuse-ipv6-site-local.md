## Goal
- IPv6 site-local addresses are not public.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Allowlist behavior and DNS pinning.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`fec0::/10` passes `is_public_address()`.

## Reason for Change
See the source Issue.

## Implementation Intent
One condition in the shared rule.

## Requirements
- `REQ-001`: Every `fec0::/10` address is not public and no other address changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/public_address.py` | Modify the file to refuse `is_site_local` IPv6 addresses. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/shared/public_address.py` (checked in Step 2) | `tests/shared/test_public_address.py` | Verified |
| `tests/shared/test_public_address.py` | Create the new file to cover the site-local range. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/shared/` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/test_address_policy.py` | Existing caller coverage. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Every `fec0::/10` address is not public and no other address changes.

## Tests
- `REQ-001`: `uv run pytest tests/shared/test_public_address.py tests/mcp_servers/test_address_policy.py -q`.

## Documentation Impact
N/A: documents already say private addresses are refused.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/public_address.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_public_address.py` | Create | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- No per-caller checks.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/shared/public_address.py` (REQ-001).
2. **Phase 2**
   - [x] Change `tests/shared/test_public_address.py` (REQ-001).
3. **Phase 3**
   - [x] Run the validation plan (`REQ-001`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared/test_public_address.py tests/mcp_servers/test_address_policy.py -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A site that routes site-local space loses access. → **Mitigation**: The range is deprecated and private by definition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed |  |  |  |
| 2 | Phase 2 | Completed |  |  |  |
| 3 | Phase 3 | Completed |  |  |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-010725_ssrfsite001_refuse-ipv6-site-local.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-013409
- **Related target files**: `scripts/shared/public_address.py`, `tests/shared/test_public_address.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/public_address.py` | 1 | AC-1 | `tests/shared/test_public_address.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_public_address.py` | 2 | AC-1 | `tests/shared/test_public_address.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-013416 -->
