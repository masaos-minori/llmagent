## Goal
- Make the HttpTransport error helper build, log and return, so call chains the cause.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: The stage value on retry exhaustion.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
`_transport_error` raises or returns depending on `break_flag`, so the `from e` in `call` never runs.

## Reason for Change
See the source Issue.

## Implementation Intent
Remove the flag; callers raise with `from`.

## Requirements
- `REQ-001`: `break_flag` is gone and a failed call's `TransportError.__cause__` is the httpx or ValueError exception; message text and stage values are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/http_transport.py` | Remove break_flag from the helper. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/shared/http_transport.py` `_failure_error` (checked in Step 2) | `tests/shared/test_http_transport.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `break_flag` is gone and a failed call's `TransportError.__cause__` is the httpx or ValueError exception; message text and stage values are unchanged. `uv run pytest tests/shared -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/shared -q`.

## Documentation Impact
N/A: no documented behaviour changes.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/http_transport.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- Exhaustion keeps stage "" (issue recommendation: changing it alters intent-state handling in the agent, so it is excluded).

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/http_transport.py` (REQ-001).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: The stage or message changes. → **Mitigation**: A test asserts message and stage next to the cause.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-231208 | 20261225-231208 |  |
| 2 | Phase 2 | Completed | 20261225-231208 | 20261225-231208 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-231119_01_scripts_shared_http_transport.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_httperr001_simplify-transport-error-raising.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-231112
- **Evidence revision**: 25327a27af4173f64d99bbbac96bdab9acce8153
- **Related target files**: `scripts/shared/http_transport.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/http_transport.py` | 1 | AC-1 | `tests/shared/test_http_transport.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-231119 -->
