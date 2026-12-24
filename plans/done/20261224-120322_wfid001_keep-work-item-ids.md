## Goal
- The pipeline rules state that a work-item ID does not identify a work item.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- Counting repeated `_<id>_` parts gives more than 100 repeated IDs in each of `issues/done` and `plans/done`.
- On 2026-12-24 a procedure run for `audit001` and `policy001` first resolved older Issues with the same ID.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Refuted the premise that uniqueness is expected: `skills/issue-creator/SKILL.md` says numbers restart with each batch and `{id}` never identifies an issue by itself.
- The 2026-12-24 wrong resolution came from a session-local script that globbed by ID, not from a repository tool.

## Problem
A lookup by ID can silently pick another work item.

## Reason for Change
Traceability by ID is not reliable.

## Implementation Intent
Record the existing numbering convention in the canonical pipeline rule.

## Requirements
- `REQ-001`: `rules/pipeline.md` states that the path, not the ID, identifies a work item.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/pipeline.md` | Modify: add the identification rule. | Only the issue-creator skill states it. | REQ-001; AC-1 | `Numbering` in `skills/issue-creator/SKILL.md` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The rule is present and the document checks pass.

## Tests
- Document checks.

## Documentation Impact
rules/pipeline.md.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/pipeline.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`rules/pipeline.md` gains a short rule: IDs restart with each batch, so a reference uses the repository-relative path, and a lookup by ID that matches several files must stop. `skills/issue-creator/SKILL.md` already says this for issues. No tool changes: no repository tool was found that resolves a work item by ID alone.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001; `rules/pipeline.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An agent still globs by ID → **Mitigation**: The rule is in the file every pipeline task loads.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130424 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121729_01_rules_pipeline.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115035_wfid001_keep-work-item-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120322
- **Evidence revision**: {sha} — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `rules/pipeline.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/pipeline.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121729 -->
