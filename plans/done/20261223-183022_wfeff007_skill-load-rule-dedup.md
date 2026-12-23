## Goal
- The pipeline skills state their loading rule in one place.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: File headers that describe their own file, `prompts/`, other duplicate groups, the loading order itself.
- **Dependencies**: the wfeff005 procedure-bookkeeping Plan comes first.
  - **Depends on**: plans/20261223-183002_wfeff005_procedure-bookkeeping-auto.md | phase all | it edits `skills/plan-to-implementation-procedure/workflow.md` before this Plan tightens the size ceiling

## Background
A scan found 7 exact and 21 near-duplicate groups; only the loading-rule groups are in scope.

## Problem
The loading sentences are copied in `SKILL.md`, `quickref.md`, and `workflow.md` of three skills.

## Reason for Change
Copies can drift into two different instructions.

## Implementation Intent
State the rule once in `rules/skill-runtime.md` and leave a short read-first reference in each file.

## Requirements
- `REQ-001`: `rules/skill-runtime.md` states every loading instruction with unchanged MUST strength.
- `REQ-002`: Each copy becomes a reference shorter than 90 characters that tells the reader to read that section first.
- `REQ-003`: Gates pass and size ceilings are tightened.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/skill-runtime.md` | Modify "Pipeline skill loading order" to hold every loading sentence. | It states only part of them. | REQ-001; AC-1, AC-3 | `rules/skill-runtime.md` "Pipeline skill loading order" (checked in Step 3) | N/A: instruction file | Verified |
| `skills/issue-to-plan/SKILL.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/issue-to-plan/SKILL.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/plan-to-implementation-procedure/SKILL.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/code-implementation/SKILL.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/code-implementation/SKILL.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/issue-to-plan/quickref.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/issue-to-plan/quickref.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/plan-to-implementation-procedure/quickref.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/plan-to-implementation-procedure/quickref.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/code-implementation/quickref.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/code-implementation/quickref.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/issue-to-plan/workflow.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/issue-to-plan/workflow.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/plan-to-implementation-procedure/workflow.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `skills/code-implementation/workflow.md` | Replace the loading-rule copy with a reference. | The sentence is repeated in three files. | REQ-002; AC-1, AC-2 | `skills/code-implementation/workflow.md` loading-order sentence, found by the duplicate scan (checked in Step 2) | N/A: instruction file | Verified |
| `tools/check_skill_size_baseline.txt` | Modify the ceilings of the files that shrink. | A shrink must tighten its row. | REQ-003; AC-3 | `tools/check_skill_size_baseline.txt` `workflow.md` rows (checked in Step 3) | N/A: baseline | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174406_wfeff007_skill-load-rule-dedup.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The duplicate scan reports no loading-rule sentence in 3 or more files; its result before and after is recorded.
- `AC-2` (`REQ-002`): Following `SKILL.md` of each pipeline skill from the start reaches Step 0 without a missing command.
- `AC-3` (`REQ-003`): `uv run python tools/run_validation_gates.py` passes, including `check_skills_references` and `check_skill_size`.

## Tests
- `REQ-002`: the duplicate scan and a read-through of one start-up path.
- `REQ-003`: the gates.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.
- Overlap judged a sequencing dependency on the wfeff005 Plan: both edit `skills/plan-to-implementation-procedure/workflow.md`, and this Plan tightens its size ceiling.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/skill-runtime.md` | Modify | Medium | 5 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/SKILL.md` | Modify | Medium | 11 | High (97% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Medium | 8 | High (96% single author) | not applicable (not rsynced) |
| `skills/code-implementation/SKILL.md` | Modify | Medium | 9 | High (96% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/quickref.md` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/quickref.md` | Modify | Medium | 4 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/quickref.md` | Modify | Medium | 3 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium | 25 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium | 26 | High (98% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium | 26 | High (99% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low | 26 | High (100% single author) | not applicable (not rsynced) |

## Design
A reader needs the section-read command before reading any Step, so each reference names `rules/skill-runtime.md` and the section, and says to read it first; the file is read with an ordinary read tool. Exact-duplicate scan (run from the repository root):

```bash
cat skills/{issue-to-plan,plan-to-implementation-procedure,code-implementation}/{SKILL,quickref,workflow}.md \
  | sed -E 's/^[[:space:]]*([-*]|[0-9]+\.) //; s/([.;]) /\1\n/g' | awk 'length >= 90' | sort | uniq -c | awk '$1 >= 3'
```

## Implementation steps
1. **Phase 1: Complete the central section**
   - [ ] Complete the central section (REQ-001; `rules/skill-runtime.md`)
2. **Phase 2: Replace the copies**
   - [ ] Replace the copies (REQ-002; `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `skills/issue-to-plan/quickref.md`, `skills/plan-to-implementation-procedure/quickref.md`, `skills/code-implementation/quickref.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`)
3. **Phase 3: Tighten the ceilings and run the scan and gates**
   - [ ] Tighten the ceilings and run the scan and gates (REQ-003; `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/skill-runtime.md` | Unit | `uv run python tools/run_validation_gates.py` | pass | 7 exact groups in 3 or more files (near-duplicate scan of all instruction files) |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: An agent skips the referenced section and loads a whole workflow file. → **Mitigation**: the reference is imperative and placed at the old position; likelihood medium.
- **Risk**: `check_skills_references` requires text in a card. → **Mitigation**: run it after each skill.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Complete the central section | Completed | — | 20261223-191901 |  |
| 2 | Replace the copies | Completed | — | 20261223-191901 |  |
| 3 | Tighten the ceilings and run the scan and gates | Completed | — | 20261223-191901 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-191703_01_rules_skill-runtime.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-191703_02_skills_issue-to-plan_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_03_skills_plan-to-implementation-procedure_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_04_skills_code-implementation_SKILL.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_05_skills_issue-to-plan_quickref.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_06_skills_plan-to-implementation-procedure_quickref.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_07_skills_code-implementation_quickref.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_08_skills_issue-to-plan_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_09_skills_plan-to-implementation-procedure_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_10_skills_code-implementation_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-191703_11_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174406_wfeff007_skill-load-rule-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-183022
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `rules/skill-runtime.md`, `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `skills/issue-to-plan/quickref.md`, `skills/plan-to-implementation-procedure/quickref.md`, `skills/code-implementation/quickref.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent | `rules/skill-runtime.md` | 1 | AC-1, AC-3 | read-through | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/issue-to-plan/SKILL.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/plan-to-implementation-procedure/SKILL.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/code-implementation/SKILL.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/issue-to-plan/quickref.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/plan-to-implementation-procedure/quickref.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/code-implementation/quickref.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/issue-to-plan/workflow.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/plan-to-implementation-procedure/workflow.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-002 | Required Changes | `skills/code-implementation/workflow.md` | 2 | AC-1, AC-2 | duplicate scan | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria | `tools/check_skill_size_baseline.txt` | 3 | AC-3 | validation gates | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-191703 -->
