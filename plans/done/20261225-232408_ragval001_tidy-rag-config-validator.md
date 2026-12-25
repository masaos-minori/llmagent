## Goal
- Tidy the removed-key and template checks of RagConfigValidator.

## Priority
Low

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Numeric ranges and capacity checks.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
A no-op method, two copies of the removed-key check, and a template check that stops at the first bad value.

## Reason for Change
See the source Issue.

## Implementation Intent
One table of removed key sets with hints, one loop, one error per bad template.

## Requirements
- `REQ-001`: `_extract_rag_section` is gone and one table drives the removed-key check with unchanged messages and order.
- `REQ-002`: Each non-string prompt template produces its own error.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/config_validator.py` | Merge the checks and report every bad template. | REQ-001, REQ-002 requires it. | REQ-001, REQ-002 / AC-1, AC-2 | `scripts/shared/config_validator.py` `validate` (checked in Step 2) | `tests/shared/test_config_validator.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Coding conventions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `_extract_rag_section` is gone and one table drives the removed-key check with unchanged messages and order. `uv run pytest tests/shared tests/rag -q` passes.
- `AC-2` (`REQ-002`): Each non-string prompt template produces its own error. `uv run pytest tests/shared tests/rag -q` passes.

## Tests
- `REQ-001`: `uv run pytest tests/shared tests/rag -q`.
- `REQ-002`: `uv run pytest tests/shared tests/rag -q`.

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
| `scripts/shared/config_validator.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Task path: A.
- The table is a module constant next to the other key tables.

## Implementation steps
1. **Phase 1**
   - [ ] Change `scripts/shared/config_validator.py` (REQ-001, REQ-002).
2. **Phase 2**
   - [ ] Run the validation plan (REQ-001, REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/shared tests/rag -q` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: A rejected key or message changes. → **Mitigation**: Tests assert the exact messages.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1 | Completed | 20261225-232524 | 20261225-232524 |  |
| 2 | Phase 2 | Completed | 20261225-232524 | 20261225-232524 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-232415_01_scripts_shared_config_validator.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-211414_ragval001_tidy-rag-config-validator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-232408
- **Evidence revision**: 6f0f58a2bdeb36663ffb359777b9ebb65dca7911
- **Related target files**: `scripts/shared/config_validator.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/shared/config_validator.py` | 1 | AC-1 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/shared/config_validator.py` | 1 | AC-2 | `tests/shared/test_config_validator.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-232415 -->
