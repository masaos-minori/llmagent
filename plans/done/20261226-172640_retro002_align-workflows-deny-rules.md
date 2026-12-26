## Goal
- Stop sessions from composing commands that the permission deny rules refuse, and record that runtime logs may be read.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below
- **Out-of-Scope**: permission settings, tools, and every file not listed as a target
- **Dependencies**: N/A: none

## Background
The host denies reads of `.git/**`, `*.lock`, and `*.log` in user settings. The owner decided on 2026-12-26 that runtime logs may be read.

## Problem
About 14 Bash calls were refused in one week, mostly searches that named `.git`.

## Reason for Change
A refused call costs a retry, and retrying in another form works against the deny rules.

## Implementation Intent
State search commands, the log decision, and the refusal behavior once in the shared execution rules. The debug workflow already prescribes `tail` on the agent log, which was permitted on this host on 2026-12-26.

## Requirements
- `REQ-001`: Record that runtime logs under the production log directory may be read.
- `REQ-002`: State that repository search uses `rg` or `git ls-files`.
- `REQ-003`: State that a refused call is reported and not retried another way.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct
**Verification class**: standard

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/ai-execution.md` | Modify the Tool Usage section with search, log, and refusal bullets | No shared rule covers them | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `## Tool Usage` section holds no such bullet (checked in Step 3) | N/A: instruction text | Verified |

### Direct route details
- `rules/ai-execution.md`: location: the "## Tool Usage" section; method: add two bullets; validation: `uv run python tools/run_validation_gates.py`, then the Phase 2 log command of the debug workflow

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/python-debug-root-cause/workflow.md` | Its Phase 2 log command must match the decision | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The `tail` command of the debug workflow runs on this host.
- `AC-2` (`REQ-002`): The search guidance is stated once.
- `AC-3` (`REQ-003`): The refusal behavior is stated once.

## Tests
No test code: the targets are instruction text. The validation gates cover `REQ-001`, `REQ-002`, `REQ-003`.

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
| `rules/ai-execution.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
The debug workflow needs no change because its command matches the decision, and its size ceiling leaves 39 bytes. User settings are not edited.

## Implementation steps
1. **Phase 1: Edit**
   - [ ] Edit `rules/ai-execution.md` as its direct route detail states (REQ-001, REQ-002, REQ-003)
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` (REQ-001, REQ-002, REQ-003)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/ai-execution.md` | Validation gates | `uv run python tools/run_validation_gates.py` | No Fail or Blocked row | Pass on the unchanged tree |

## Risks
- **Risk**: Another host refuses the log read. → **Mitigation**: the refusal bullet makes the session report it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit rules/ai-execution.md | Completed | — | — |  |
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
- **Source issue**: issues/20261226-160513_retro002_align-workflows-deny-rules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-172640
- **Evidence revision**: 2c452914b62a0deb9e1816c7b7eac1d7bdba4f64
- **Related target files**: `rules/ai-execution.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
| REQ-002 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
| REQ-003 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
