## Goal
- The finished shadow validation tooling is removed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: Apply after the frozen plans that share files: agentboot002 (test_taxonomy_baseline.txt).

## Background
- Only the package docstring, its test, and a taxonomy baseline refer to it; no runbook names it.

## Problem
Finished rollout tooling.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Delete the module and test under the owner's unused-feature instruction.

## Requirements
- `REQ-001`: The module, test, and baseline line are deleted and the package docstring no longer lists it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/security/shadow_validation.py` | Delete: the module. | Nothing runs it. | REQ-001; AC-1 | `rg shadow_validation` (checked in Step 2) | N/A: no test covers it | Verified |
| `tests/shared/test_shadow_validation.py` | Delete: its test. | Tests a removed module. | REQ-001; AC-1 | `from shared.security.shadow_validation import` (checked in Step 2) | `tests/shared/test_shadow_validation.py` | Verified |
| `scripts/shared/security/__init__.py` | Modify: drop `shadow_validation` from the member list. | Docstring would be stale. | REQ-001; AC-1 | package docstring (checked in Step 2) | N/A: no test covers it | Verified |
| `tools/test_taxonomy_baseline.txt` | Modify: delete the `test_shadow_validation.py` line. | The file no longer exists. | REQ-001; AC-1 | baseline entry (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/security/posture_contract.py` | Remaining member | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg 'shadow_validation|compare_shadow' scripts tests tools docs` returns nothing.

## Tests
- Full suite.

## Documentation Impact
N/A: no document mentions shadow validation.

## Assumptions
- No runbook invokes the comparison.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/security/shadow_validation.py` | Delete | Low | N/A | N/A | rsynced |
| `tests/shared/test_shadow_validation.py` | Delete | Low | N/A | N/A | rsynced |
| `scripts/shared/security/__init__.py` | Modify | Low | N/A | N/A | rsynced |
| `tools/test_taxonomy_baseline.txt` | Modify | Low | N/A | N/A | not applicable |

## Design
Pure deletion; `posture_contract` and `result_dto` keep their other users.

## Implementation steps
1. **Phase 1: Code and tests**
   - [ ] Apply the code, test, and baseline changes together (REQ-001; `scripts/shared/security/shadow_validation.py`, `tests/shared/test_shadow_validation.py`, `scripts/shared/security/__init__.py`, `tools/test_taxonomy_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit | uv run pytest  | all pass | Not run at plan time |
| full suite | Unit/Integration | uv run pytest | no new failure | Not run at plan time |
| lint and types | Static | uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports | clean | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A manual rollout step still needs it → **Mitigation**: No runbook or document names it; git history retains it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code and tests | Completed | — | 20261224-024919 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-004539_01_scripts_shared_security_shadow_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004539_02_tests_shared_test_shadow_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004539_03_scripts_shared_security___init__.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-004539_04_tools_test_taxonomy_baseline.txt.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-000306_shared002_delete-shadow-validation-module.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-003139
- **Evidence revision**: bfafc658e7e7233e8830d1926bdd7d4493eabd5a
- **Related target files**: `scripts/shared/security/shadow_validation.py`, `tests/shared/test_shadow_validation.py`, `scripts/shared/security/__init__.py`, `tools/test_taxonomy_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/security/shadow_validation.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/shared/test_shadow_validation.py` | 1 | AC-1 | `tests/shared/test_shadow_validation.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/shared/security/__init__.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/test_taxonomy_baseline.txt` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-004539 -->
