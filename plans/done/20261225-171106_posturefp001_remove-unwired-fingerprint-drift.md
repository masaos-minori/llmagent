## Goal
- Remove the never-called posture fingerprint drift comparison and its process-global state without changing posture parsing or validation.

## Priority
Medium

## Scope
- **In-Scope**: `compare_fingerprint`, `reset_fingerprint_state`, their state and tests, both module docstrings.
- **Out-of-Scope**: Wiring drift detection (new behavior); `SecurityPosture.fingerprint`, its shape check, `REASON_FINGERPRINT_MISMATCH` and its classification in `mcp_health`.
- **Dependencies**: N/A: none

## Background
`implementations/done/20261016-073146_18_scripts_agent_services_mcp_health.py.md` records that the drift comparison is not consumed by the health path and is meant for shadow rows. No consumer was added.

## Problem
`Explicit in code`: `rg -n 'compare_fingerprint|reset_fingerprint_state' scripts` matches only `agent/services/posture_validator.py`; the other callers are in `tests/agent/services/test_posture_validator.py`. `agent/services/mcp_health.py` imports only the parsing side. The module docstring still says the function reports drift between probes.

## Reason for Change
The code reads as an active security check although nothing runs it. It also keeps unused process-global state and a lock.

## Implementation Intent
Delete only the comparison and its state.

## Requirements
- `REQ-001`: Remove the drift comparison, its state, and its tests.
- `REQ-002`: `parse_posture` and `validate_posture`, including the fingerprint shape rejection, stay unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/posture_validator.py` | Delete the two functions, their state, the `threading` and `REASON_FINGERPRINT_MISMATCH` imports, and correct the module docstring. | No production caller exists. | `REQ-001`, `REQ-002`; AC-1, AC-2 | `scripts/agent/services/posture_validator.py` `compare_fingerprint`; `scripts/agent/services/mcp_health.py` imports `parse_posture` only (checked in Step 3) | `tests/agent/services/test_posture_validator.py` | Verified |
| `tests/agent/services/test_posture_validator.py` | Delete `TestCompareFingerprint`, its imports, and correct the docstring. | It tests removed functions. | `REQ-001`; AC-1 | `tests/agent/services/test_posture_validator.py` `TestCompareFingerprint` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_health.py` | Keeps `REASON_FINGERPRINT_MISMATCH` in its integrity set. | `REQ-002` |
| `scripts/shared/security/result_dto.py` | Keeps the reason code constant. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): no `compare_fingerprint` or `_last_fingerprints` match in `scripts` and `tests`.
- `AC-2` (`REQ-002`): the remaining posture tests pass unchanged.

## Tests
- (`REQ-002`) The existing parse and validate tests; no new branch is added.

## Documentation Impact
Regenerate the generated reference tables and manifest with `tools/generate_reference_table.py`; no authored document mentions the functions.

## Assumptions
- Owner decision (take the recommended option): delete, rather than file a wiring issue. No ADR, design document, or authored docs page describes drift detection as an active control; the only description of intent is an archived procedure calling it a shadow-comparison signal, and the shadow harness no longer exists. Drift detection is therefore not enforced anywhere, before or after this change.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/posture_validator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/services/test_posture_validator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
No security control is removed: the function had no production caller, so no verdict ever depended on it. Fingerprint presence and shape validation remain in `validate_posture`.

## Implementation steps
1. **Phase 1: Delete the drift code**
   - [ ] Delete the functions and state and correct the docstring (`REQ-001`, `REQ-002`; `scripts/agent/services/posture_validator.py`)
2. **Phase 2: Delete its tests**
   - [ ] Delete `TestCompareFingerprint` and imports (`REQ-001`; `tests/agent/services/test_posture_validator.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/services/posture_validator.py` | Unit | `uv run pytest tests/agent/services/test_posture_validator.py -q` | Pass | `tests/agent` 5922 passed |

## Risks
- **Risk**: A reader assumes drift is still detected. → **Mitigation**: The docstring no longer claims it; the gap is reported to the owner.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the drift code | Completed | — | 20261225-171148 |  |
| 2 | Delete its tests | Completed | — | 20261225-171148 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-171113_01_scripts_agent_services_posture_validator.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164421_posturefp001_remove-unwired-fingerprint-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-171106
- **Evidence revision**: 2699500fd13debd86c2594886100f7a4c4d96133
- **Related target files**: `scripts/agent/services/posture_validator.py`, `tests/agent/services/test_posture_validator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Step 3 | `scripts/agent/services/posture_validator.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_posture_validator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 3 | `scripts/agent/services/posture_validator.py` | 1 | AC-1, AC-2 | `tests/agent/services/test_posture_validator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; Step 3 | `tests/agent/services/test_posture_validator.py` | 2 | AC-1 | `tests/agent/services/test_posture_validator.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-171113 -->
