## Goal
- Reject a `/health` security block whose values have the wrong JSON type instead of coercing them.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Reason-code vocabulary and posture validation rules.
- **Dependencies**: N/A: none

## Background
`agent.services.posture_validator` rebuilds the posture from the `/health` `security` block; the sibling `parse_health_body` refuses wrong types.

## Problem
- `SecurityPosture.from_dict` uses `bool(data["validated"])`, `bool(data["ready"])` and `str(...)` for text fields; `SecurityCheckResult.from_dict` also uses `str(...)`.

## Reason for Change
A gate input should not accept a malformed payload as a pass.

## Implementation Intent
Require `bool` and `str` and raise `ValueError` naming the key, which the validator already turns into a rejection.

## Requirements
- `REQ-001`: `SecurityCheckResult.from_dict` requires `str` for `id`, `status`, `reason_code`, and `message`, raising `ValueError` that names the key.
- `REQ-002`: `SecurityPosture.from_dict` requires `bool` for `validated`/`ready` and `str` for the text fields, raising `ValueError` that names the key.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/security/result_dto.py` | Modify `SecurityCheckResult.from_dict` with a `require_str` helper. | `str()` accepts any type. | REQ-001 / AC-1 | `scripts/shared/security/result_dto.py` `from_dict`, `str(data["id"])` (checked in Step 2) | `tests/shared/test_security_result_dto.py` | Verified |
| `scripts/shared/security/posture_contract.py` | Modify `SecurityPosture.from_dict` to check types. | `bool("false")` is True. | REQ-002 / AC-2 | `scripts/shared/security/posture_contract.py` `from_dict`, `bool(data["validated"])` (checked in Step 2) | `tests/shared/test_security_posture_contract.py` | Verified |
| `tests/shared/test_security_result_dto.py` | Modify: add wrong-type cases. | Covers REQ-001. | REQ-001 / AC-1 | existing module (checked in Step 3) | itself | Verified |
| `tests/shared/test_security_posture_contract.py` | Modify: add wrong-type cases. | Covers REQ-002. | REQ-002 / AC-2 | existing module (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/posture_validator.py` | Only caller; catches `TypeError, ValueError` and rejects. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A non-string check field raises `ValueError`.
- `AC-2` (`REQ-002`): A string or integer `validated`/`ready`, or a non-string text field, raises `ValueError`; `to_dict()` output round-trips.

## Tests
- `REQ-001`: A non-string check field raises `ValueError`.
- `REQ-002`: A string or integer `validated`/`ready`, or a non-string text field, raises `ValueError`; `to_dict()` output round-trips.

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
| `scripts/shared/security/result_dto.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/shared/security/posture_contract.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_security_result_dto.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/shared/test_security_posture_contract.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: B (4 files).
- Type checks before construction. Messages name the key and never echo the value.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/security/result_dto.py`, `tests/shared/test_security_result_dto.py` (REQ-001).
2. **Phase 2**
   - [ ] Change `scripts/shared/security/posture_contract.py`, `tests/shared/test_security_posture_contract.py` (REQ-002).
3. **Phase 3**
   - [ ] Run the validation plan; hand off deployment to `skills/deploy/SKILL.md` after push (owner decides) (all requirements).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared/test_security_result_dto.py tests/shared/test_security_posture_contract.py tests/agent -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A publisher emits a non-JSON-native type. → **Mitigation**: `to_dict()` emits only `str`/`bool`; `StrEnum` values are `str`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 2026-12-25 | 2026-12-25 | |
| 2 | Phase 2 | Completed | 2026-12-25 | 2026-12-25 | |
| 3 | Phase 3 | Completed | 2026-12-25 | 2026-12-25 | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-214427_01_scripts_shared_security_result_dto.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-214427_02_scripts_shared_security_posture_contract.py.md | 2 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211413_posturetype001_strict-posture-payload-types.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-214406
- **Evidence revision**: bed3a95fba2fe5954f5e28cc999f0ea42459b7f8
- **Related target files**: `scripts/shared/security/result_dto.py`, `scripts/shared/security/posture_contract.py`, `tests/shared/test_security_result_dto.py`, `tests/shared/test_security_posture_contract.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/security/result_dto.py` | 1 | AC-1 | `tests/shared/test_security_result_dto.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/security/posture_contract.py` | 2 | AC-2 | `tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_security_result_dto.py` | 1 | AC-1 | `tests/shared/test_security_result_dto.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/shared/test_security_posture_contract.py` | 2 | AC-2 | `tests/shared/test_security_posture_contract.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-214427 -->
