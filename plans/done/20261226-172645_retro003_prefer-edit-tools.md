## Goal
- Make file changes go through the edit tools or `tools/` scripts instead of inline code.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below
- **Out-of-Scope**: permission settings, tools, and every file not listed as a target
- **Dependencies**: N/A: none (a compatible overlap on the execution rules with the Plan retro002; this one runs after it)

## Background
About 630 Bash calls in one week wrote files from inline Python, against 242 `Edit` calls.

## Problem
An inline script hides the diff and skips the exact-match check.

## Reason for Change
A wrong replacement can go unnoticed.

## Implementation Intent
Add one bullet to the shared execution rules and offset its size. File a tool Issue only for the document fill that no tool covers.

## Requirements
- `REQ-001`: State the choice between the edit or write tool and a `tools/` script.
- `REQ-002`: Keep the size of `rules/ai-execution.md` from growing.
- `REQ-003`: Record which document fills still used throwaway scripts after 2026-12-23.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct
**Verification class**: standard

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/ai-execution.md` | Modify the Tool Usage section with an edit bullet and remove the Ordering paragraph of Repository Tool Usage | No rule chooses the edit means; the paragraph only restates list order and offsets the added text | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `## Tool Usage` section and the `**Ordering**` paragraph (checked in Step 3) | N/A: instruction text | Verified |

### Direct route details
- `rules/ai-execution.md`: location: the "## Tool Usage" and "## Repository Tool Usage" sections; method: add one bullet and delete the **Ordering** paragraph; validation: `wc -c rules/ai-execution.md` and `uv run python tools/run_validation_gates.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/TOOL_DESCRIPTIONS.md` | Inventory of the existing fill tools | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The rule is stated once.
- `AC-2` (`REQ-002`): `rules/ai-execution.md` is not larger than before this Plan and the Plan of `retro002` together.
- `AC-3` (`REQ-003`): The result is recorded in the Design section and the uncovered fill has an Issue.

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
Fills after 2026-12-23: Issue specs (covered by `tools/generate_issue_batch.py`), procedure bodies (covered by `tools/generate_procedures_from_spec.py`), Plan traceability cells (covered by `tools/fill_plan_traceability_columns.py`), and Plan bodies (not covered). The uncovered one is filed as the Issue `retro006`. No text pin names the removed paragraph (`rg -n "logically precedes" tests tools skills rules`).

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
- **Risk**: A reader relied on the removed paragraph. → **Mitigation**: the numbered list keeps the order.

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
- **Source issue**: issues/20261226-160514_retro003_prefer-edit-tools.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-172645
- **Evidence revision**: 2c452914b62a0deb9e1816c7b7eac1d7bdba4f64
- **Related target files**: `rules/ai-execution.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
| REQ-002 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
| REQ-003 | Issue Required Changes | `rules/ai-execution.md` | 1 | AC-1, AC-2, AC-3 | Validation gates | Explicit in issue |
