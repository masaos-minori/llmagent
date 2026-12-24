## Goal
- The status of `requires/` is written down.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issue wfid001 is implemented first (same file).

## Background
- `git ls-files requires` counts 967.
- `rules/pipeline.md` does not define the layer; `tools/check_workitem_traceability.py` still handles `requires/`.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed 967 tracked files.
- New: 27 work items name a `requires/` path as their source requirement, so deletion would break those references.
- `skills/issue-to-plan/workflow.md` only says that no requirement document is produced; it does not need a change.

## Problem
A retired layer stays in the tree and in tool code.

## Reason for Change
It adds files and a code path nobody maintains.

## Implementation Intent
Keep the directory as a retired historical layer and state that in the pipeline rule.

## Requirements
- `REQ-001`: `rules/pipeline.md` states that `requires/` is retired, read-only, and why it stays.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/pipeline.md` | Modify: add the retired-layer statement. | No rule defines the directory. | REQ-001; AC-1 | `_WORKITEM_TOP_DIRS` in `tools/check_workitem_traceability.py` (checked in Step 2) | N/A: no test covers it | Verified |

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
`rules/pipeline.md` states that `requires/` is retired, read-only, and kept because archived work items cite it. No file is deleted and the traceability checker keeps resolving those paths.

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
- **Risk**: New files appear under it → **Mitigation**: The rule says read-only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130437 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121804_01_rules_pipeline.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115038_requiresdir001_retire-legacy-requires-directory.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120335
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `rules/pipeline.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/pipeline.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121804 -->
