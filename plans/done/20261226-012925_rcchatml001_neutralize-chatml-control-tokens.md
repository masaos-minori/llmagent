## Goal
- No `<|...|>` control token survives in a Repository Context block.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below.
- **Out-of-Scope**: Non `<|...|>` token families, zero-width look-alikes, tool results.
- **Dependencies**: N/A: none

## Background
See the source Issue.

## Problem
Only role names are neutralized, so ChatML tokens pass through.

## Reason for Change
See the source Issue.

## Implementation Intent
Bracket every `<|name|>` token in the framing module.

## Requirements
- `REQ-001`: No `<|...|>` token survives in a framed block and other text is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/repository_context/framing.py` | Modify the file to neutralize any `<|name|>` token, including nested ones. | REQ-001 requires it. | REQ-001 / AC-1 | `scripts/agent/repository_context/framing.py` (checked in Step 2) | `tests/agent/repository_context/test_framing.py` | Verified |
| `tests/agent/repository_context/test_framing.py` | Modify the file to cover control tokens, nesting, and unchanged text. | REQ-001 requires it. | REQ-001 / AC-1 | `tests/agent/repository_context/test_framing.py` (checked in Step 2) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_context/models.py` | Section fields that are framed. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): No `<|...|>` token survives in a framed block and other text is unchanged.

## Tests
- `REQ-001`: `uv run pytest tests/agent/repository_context -q -n logical`.

## Documentation Impact
N/A: the module comment already states the guarantee.

## Assumptions
- The batch owner instruction applies: an open question takes the recommended option.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/repository_context/framing.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/agent/repository_context/test_framing.py` | Modify | Low | N/A | N/A | not applicable |

## Design
- Task path: B.
- Owner decision (recommended option): cover the `<|...|>` family only; other families stay `Needs confirmation`.
- A token left over after one pass (nesting) has every delimiter bracketed, which stays linear.

## Implementation steps
1. **Phase 1**
   - [x] Change `scripts/agent/repository_context/framing.py` (REQ-001).
2. **Phase 2**
   - [x] Change `tests/agent/repository_context/test_framing.py` (REQ-001).
3. **Phase 3**
   - [x] Run the validation plan (`REQ-001`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest tests/agent/repository_context -q -n logical` | pass | Not measured at plan time; the batch runs the full suite once |

## Risks
- **Risk**: Legitimate text such as a quoted token is altered in the reference block. → **Mitigation**: Only complete `<|...|>` tokens change.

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
- **Source issue**: issues/20261226-010724_rcchatml001_neutralize-chatml-control-tokens.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-012925
- **Related target files**: `scripts/agent/repository_context/framing.py`, `tests/agent/repository_context/test_framing.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tests/agent/repository_context/test_framing.py` | 2 | AC-1 | `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-012930 -->
