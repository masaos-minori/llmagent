## Goal
- An issue claim about completeness, a count, or a line reference states the command that supports it.

## Priority
Low

## Scope
- **In-Scope**: One rule of one or two sentences in the issue template and the issue creator workflow.
- **Out-of-Scope**: A checker that enforces the rule; requiring a command for a plain requirement or a user request.
- **Dependencies**: N/A: none

## Background
A 2026-12-22 review found a wrong line reference, a search that missed a third copy, and missed places that the plan stage had to find again.

## Problem
Batch mode records commands as session notes that are never written to a file; outside batch mode nothing asks for the command.

## Reason for Change
The information is available at issue creation and is discarded.

## Implementation Intent
State the rule where the Background is written and where evidence is verified.

## Requirements
- `REQ-001`: A claim of completeness, a count, or a line reference in an issue cites the command that supports it; a plain requirement or user request needs none.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `templates/issue.md` | Modify the Field notes | The canonical issue shape does not ask for the command | `REQ-001` | `## Field notes` in `templates/issue.md`; 4607 B of 20480 B (checked in Step 3) | N/A: template | Verified |
| `skills/issue-creator/workflow.md` | Modify Step 9a by replacing text, adding no bytes | Evidence is verified there | `REQ-001` | `### Step 9a: Evidence and assumptions`; size 22831 B equals its ceiling (checked in Step 3) | N/A: instruction text | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/DESIGN.md` | Holds the Evidence labels the rule uses. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The workflow and the template state the rule.

## Tests
- `REQ-001`: `run_validation_gates.py` passes.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- The command goes next to the claim in the issue, not in a new section.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `templates/issue.md` | Modify | Low | 1 | High | not applicable |
| `skills/issue-creator/workflow.md` | Modify | Low | 4 | High | not applicable |

## Design
- Do not add a `##` heading to the issue template: existing issues stay valid.
- Keep the leftover rule of `templates/issue.md` intact: add text outside the fenced skeleton.

## Implementation steps
1. **Phase 1: Rule**
   - [ ] Add the rule to the Field notes of `templates/issue.md` (REQ-001).
   - [ ] Replace text in Step 9a of `skills/issue-creator/workflow.md` with the rule, adding no bytes (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: The net-zero rewrite drops an existing rule → **Mitigation**: Compare the Step 9a diff sentence by sentence before commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rule | Completed | — | 20261223-092801 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-092616_1_templates_issue.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-092616_2_skills_issue-creator_workflow.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225616_wfflow006_record-issue-evidence-commands.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231232
- **Evidence revision**: f922e82e17321cb018b1a0f921ed91b116344c16
- **Related target files**: `templates/issue.md`, `skills/issue-creator/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Constraints | `templates/issue.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |
| REQ-001 | Required Changes and Constraints | `skills/issue-creator/workflow.md` | 1 | AC-1 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-092616 -->
