## Goal
- The two document-producing pipeline skills read only the sections of `rules/toolchain.md` they use.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Restructuring `rules/toolchain.md`, `code-implementation`, `issue-creator` (already loads by section).
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194615_wfimp004_trim-always-loaded-rules.md | phase all | the section set of `rules/toolchain.md` changes there

## Background
`issue-to-plan` loads the file at Step 5 only for the `diff-cover` baseline; `plan-to-implementation-procedure` loads it at Step 3c for concrete commands.

## Problem
Whole-file loads pay for unused sections.

## Reason for Change
Batch runs repeat the load for every Plan.

## Implementation Intent
Name the needed section in the load instruction. Keep `rules/workflow-lifecycle.md` whole: both skills cite all but about 0.7 KB of it.

## Requirements
- `REQ-001`: `issue-to-plan` reads section 7 only for the baseline.
- `REQ-002`: `plan-to-implementation-procedure` reads the `Standard validation sequence` section only.
- `REQ-003`: Every rule a Step cites is still loaded before it, and headings are exact.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify the Step 0 sentence on `rules/toolchain.md`. | It loads the whole file for one section. | REQ-001, REQ-003; AC-1, AC-3 | `skills/issue-to-plan/workflow.md` Step 0 and Step 5 baseline (checked in Step 2) | N/A: documentation | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify the Step 3c load bullet. | It loads the whole file for the command list. | REQ-002, REQ-003; AC-2, AC-3 | `skills/plan-to-implementation-procedure/workflow.md` Step 0 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192359_wfimp005_narrow-step0-loads.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The Step 0 text names section 7 with `view_md_sections.py`, and that command exits 0.
- `AC-2` (`REQ-002`): The bullet names `## Standard validation sequence`, and the command exits 0 and prints sections 1-9.
- `AC-3` (`REQ-003`): `uv run python tools/check_skills_references.py` reports no finding.

## Tests
- `REQ-001`, `REQ-002`: run both section commands and record the bytes before and after.
- `REQ-003`: the reference check.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp006 (`skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp007 (`skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp012 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify | Low | 26 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | 28 | High (99% single author) | not applicable (not rsynced) |

## Design
If `view_md_sections.py` does not include subsections of a `##` heading, name the subsections instead. Lifecycle sections total 10.7 KB and the unused ones about 0.7 KB, so that load stays whole, as the Issue's constraint allows. `code-implementation` uses most of the file after wfimp004 and is left alone.

## Implementation steps
1. **Phase 1: Narrow the `issue-to-plan` load**
   - [ ] Narrow the `issue-to-plan` load (REQ-001, REQ-003; `skills/issue-to-plan/workflow.md`)
2. **Phase 2: Narrow the procedure-skill load**
   - [ ] Narrow the procedure-skill load (REQ-002, REQ-003; `skills/plan-to-implementation-procedure/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow the `issue-to-plan` load | Completed | — | 20261223-212934 |  |
| 2 | Narrow the procedure-skill load | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212921_01_skills_issue-to-plan_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-212921_02_skills_plan-to-implementation-procedure_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192359_wfimp005_narrow-step0-loads.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194619
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `skills/issue-to-plan/workflow.md` | 1 | AC-1, AC-3 | section read | Confirmed by repository evidence |
| REQ-003 | Constraints | `skills/issue-to-plan/workflow.md` | 1 | AC-1, AC-3 | reference check | Explicit in issue |
| REQ-002 | Implementation Intent | `skills/plan-to-implementation-procedure/workflow.md` | 2 | AC-2, AC-3 | section read | Confirmed by repository evidence |
| REQ-003 | Constraints | `skills/plan-to-implementation-procedure/workflow.md` | 2 | AC-2, AC-3 | reference check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212921 -->
