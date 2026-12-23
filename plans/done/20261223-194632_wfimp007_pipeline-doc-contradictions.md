## Goal
- Three wrong or dangling instructions of the pipeline documents say one correct thing.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Tool behavior, archived Plans.
- **Dependencies**: N/A: none.

## Background
The lifecycle rule names the wrong column for a new file; Step 5 asks for a `date` call the scaffold ignores; a reference names a heading that does not exist.

## Problem
Each one misleads on the main path of the workflow.

## Reason for Change
They are likely operation errors found by reading.

## Implementation Intent
Change the text, not the tools.

## Requirements
- `REQ-001`: The lifecycle rule and `templates/plan.md` name `Change Responsibility` as the column that marks a new file.
- `REQ-002`: The Plan timestamp has one source: the scaffold's filename, which `Generated at` repeats.
- `REQ-003`: The `Procedure-Specific Guidance` reference is removed or re-pointed.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify the Exists criterion. | It names `Reason for Modification`. | REQ-001; AC-1 | `tools/audit_plan_target_paths.py` `_is_create`, `ROW_RE` (checked in Step 2) | N/A: documentation | Verified |
| `skills/issue-to-plan/workflow.md` | Modify the Step 5 and Step 7 timestamp text. | The scaffold takes its own clock value. | REQ-002; AC-2 | `tools/generate_workitem.py` `main` timestamp (checked in Step 2) | N/A: documentation | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify the Step 4 sentence that cites the missing heading. | No such heading exists. | REQ-003; AC-3 | `skills/plan-to-implementation-procedure/workflow.md` lines 382-383 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192401_wfimp007_pipeline-doc-contradictions.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The rule states that `Change Responsibility` leads with create or names a new file, matching the template.
- `AC-2` (`REQ-002`): `rg -n 'date \+%Y' skills/issue-to-plan/workflow.md` returns nothing for the Plan step, and the manual fallback, if kept, says it applies only when the scaffold is unavailable.
- `AC-3` (`REQ-003`): `rg -nU 'Procedure-Specific\s+Guidance' skills rules templates` returns nothing.

## Tests
- `REQ-001`: the audit on a temporary Plan with the marker in each column (verified: only `Change Responsibility` passes).
- `REQ-002`, `REQ-003`: the `rg` commands above.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp005 (`skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp006 (`skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp008 (`rules/workflow-lifecycle.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`skills/issue-to-plan/workflow.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp012 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify | Low | 3 | High (96% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Low | 26 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | 28 | High (99% single author) | not applicable (not rsynced) |

## Design
`templates/plan.md` already names the right column and needs no edit. Step 7's `the Step 5 timestamp` becomes `the timestamp of the Plan filename`. The dangling clause becomes `the outcomes recorded in Step 3c/3d`.

## Implementation steps
1. **Phase 1: Fix the lifecycle criterion**
   - [ ] Fix the lifecycle criterion (REQ-001; `rules/workflow-lifecycle.md`)
2. **Phase 2: Fix the timestamp text**
   - [ ] Fix the timestamp text (REQ-002; `skills/issue-to-plan/workflow.md`)
3. **Phase 3: Remove the dangling reference**
   - [ ] Remove the dangling reference (REQ-003; `skills/plan-to-implementation-procedure/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Fix the lifecycle criterion | Completed | — | 20261223-213129 |  |
| 2 | Fix the timestamp text | Pending | — | — | |
| 3 | Remove the dangling reference | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213116_01_rules_workflow-lifecycle.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213116_02_skills_issue-to-plan_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-213116_03_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192401_wfimp007_pipeline-doc-contradictions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194632
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `rules/workflow-lifecycle.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `rules/workflow-lifecycle.md` | 1 | AC-1 | audit run | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/issue-to-plan/workflow.md` | 2 | AC-2 | text review | Confirmed by repository evidence |
| REQ-003 | Required Changes | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-3 | multi-line rg | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213116 -->
