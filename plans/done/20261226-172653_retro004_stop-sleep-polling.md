## Goal
- State how to wait for a background command.

## Priority
Low

## Scope
- **In-Scope**: the requirements below
- **Out-of-Scope**: permission settings, tools, and every file not listed as a target
- **Dependencies**: N/A: none

## Background
The rules say when to start a long run in the background, not how to wait for it.

## Problem
Sessions poll with `sleep` and `cat`.

## Reason for Change
Each poll spends another call with the full context.

## Implementation Intent
Extend the existing background sentence. `rules/ai-execution.md` Progress Reporting already forbids polling messages, so only the waiting means is added.

## Requirements
- `REQ-001`: State how to wait for a background run.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct
**Verification class**: standard

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify the background run sentence of section 6 | It does not say how to wait | REQ-001 / AC-1 | The sentence on a run that can exceed the foreground timeout (checked in Step 3) | N/A: instruction text | Verified |

### Direct route details
- `rules/toolchain.md`: location: section "### 6. Tests (pytest)", the background sentence; method: append one sentence; validation: `uv run python tools/run_validation_gates.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/ai-execution.md` | Its Progress Reporting section owns the reporting around a wait | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The guidance is stated once and the existing sentence keeps its meaning.

## Tests
No test code: the targets are instruction text. The validation gates cover `REQ-001`.

## Documentation Impact
N/A: no `docs/` change; the changed rule text is the documentation.

## Assumptions
- The owner decisions of 2026-12-26 given in the conversation apply to this repository workflow.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
A client without a completion notification uses a condition-based wait.

## Implementation steps
1. **Phase 1: Edit**
   - [ ] Edit `rules/toolchain.md` as its direct route detail states (REQ-001)
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` (REQ-001)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/toolchain.md` | Validation gates | `uv run python tools/run_validation_gates.py` | No Fail or Blocked row | Pass on the unchanged tree |

## Risks
- **Risk**: A client offers neither mechanism. → **Mitigation**: the sentence names the condition-based wait as the fallback.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit rules/toolchain.md | Completed | — | — |  |
| 2 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-160515_retro004_stop-sleep-polling.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-172653
- **Evidence revision**: 2c452914b62a0deb9e1816c7b7eac1d7bdba4f64
- **Related target files**: `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `rules/toolchain.md` | 1 | AC-1 | Validation gates | Explicit in issue |
