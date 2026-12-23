## Goal
- Plan-wide checks of procedure authoring run once per pass, not once per row.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: The speed of the checkers, per-document checks, the `code-implementation` gate runs, which already state their conditions.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194609_wfimp003_one-full-suite-command.md | phase all | both edit `skills/code-implementation/workflow.md`

## Background
Step 3a runs `check_evidence_freshness.py` and the citation drift check on the Plan inside the row loop, and the finish command reruns `finalize_procedures.py`.

## Problem
The same Plan-wide checks repeat for every row.

## Reason for Change
It is mechanical repetition on every Plan.

## Implementation Intent
Run the two checks before the row loop and again only after a Plan correction; leave one full acceptance run to the finish command.

## Requirements
- `REQ-001`: The two Plan-wide checks run once before the loop and again only after a Plan correction.
- `REQ-002`: `finalize_procedures.py` is run by hand only on a mismatch; the finish command covers the pass.
- `REQ-003`: The per-row claim verification and per-document checks stay.
- `REQ-004`: The two `once` sentences of `code-implementation` say once per what.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify Steps 3a and 3c. | The checks sit in the row loop. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `skills/plan-to-implementation-procedure/workflow.md` Steps 3a, 3c, 4 (checked in Step 2) | N/A: documentation | Verified |
| `skills/plan-to-implementation-procedure/quickref.md` | Modify items 3a, 3c, and 4. | Item 3a says `per row`. | REQ-001, REQ-002; AC-1, AC-2 | `skills/plan-to-implementation-procedure/quickref.md` line 10 (checked in Step 2) | N/A: documentation | Verified |
| `skills/code-implementation/workflow.md` | Modify the Step 3e and Step 6 `once` sentences. | `once` does not say per Step or per cycle. | REQ-004; AC-4 | `skills/code-implementation/workflow.md` Steps 3e and 6 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192400_wfimp006_repeated-procedure-checks.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each Plan-wide check appears once in Step 3 with its rerun condition.
- `AC-2` (`REQ-002`): The text does not ask for a hand run of `finalize_procedures.py` when the finish command follows without a mismatch.
- `AC-3` (`REQ-003`): Claim verification remains per row.
- `AC-4` (`REQ-004`): Both sentences name the unit.

## Tests
- `REQ-001` to `REQ-004`: diff review and the reference check.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp003 (`skills/code-implementation/workflow.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp005 (`skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp007 (`skills/plan-to-implementation-procedure/workflow.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | 28 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/quickref.md` | Modify | Low | 5 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Low | 27 | High (99% single author) | not applicable (not rsynced) |

## Design
Move only the two commands to a sentence before the row loop (beside Step 3b); Step 3a keeps verification per row and refers to the recorded result. All three files must not grow.

## Implementation steps
1. **Phase 1: Move the checks out of the loop**
   - [ ] Move the checks out of the loop (REQ-001, REQ-002, REQ-003; `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/quickref.md`)
2. **Phase 2: Qualify the two sentences**
   - [ ] Qualify the two sentences (REQ-004; `skills/code-implementation/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.
- **Risk**: A Plan corrected mid-pass is not rechecked. → **Mitigation**: the rerun condition names Plan correction explicitly.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the checks out of the loop | Completed | — | 20261223-213037 |  |
| 2 | Qualify the two sentences | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213024_01_skills_plan-to-implementation-procedure_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213024_02_skills_plan-to-implementation-procedure_quickref.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213024_03_skills_code-implementation_workflow.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192400_wfimp006_repeated-procedure-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194626
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/quickref.md`, `skills/code-implementation/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3 | text review | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3 | text review | Confirmed by repository evidence |
| REQ-003 | Constraints | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3 | diff review | Explicit in issue |
| REQ-001 | Required Changes | `skills/plan-to-implementation-procedure/quickref.md` | 1 | AC-1, AC-2 | text review | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/plan-to-implementation-procedure/quickref.md` | 1 | AC-1, AC-2 | text review | Confirmed by repository evidence |
| REQ-004 | Required Changes | `skills/code-implementation/workflow.md` | 2 | AC-4 | text review | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213024 -->
