## Goal
- `finalize_plan.py` reports the mechanical content findings of Step 8a.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Judging content, the Plan template, revalidating archived Plans.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194658_wfimp011_plan-scaffold-guard-prefill.md | phase all | both edit `skills/issue-to-plan/workflow.md` at its size ceiling

## Background
The tool runs three checks; Step 8a lists further checks done by reading.

## Problem
A missed item reaches the approved Plan.

## Reason for Change
These are deterministic checks on tables and lists.

## Implementation Intent
Implement the mechanical checks as a fourth pre-freeze check; leave judgment checks in the text.

## Requirements
- `REQ-001`: Findings: an empty Requirement Traceability cell; a REQ id absent from Implementation steps, Acceptance Criteria, or both Tests and Validation plan.
- `REQ-002`: Findings: an `Affected areas` file outside the target rows or an empty column; a Risk without a Mitigation; steps that cite target rows out of row order or omit one.
- `REQ-003`: A table or section the check cannot parse is a finding.
- `REQ-004`: Step 8a lists only the judgment checks and the tool call; the inventory is updated.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_plan_content_checks.py` | Create the content checks. | No tool performs them. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `skills/issue-to-plan/workflow.md` Step 8a; `templates/plan.md` sections (checked in Step 2) | `tests/tools/test_finalize_plan.py` | Verified |
| `tools/finalize_plan.py` | Modify the pre-freeze stage to run them. | It runs three checks. | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | `tools/finalize_plan.py` pre-freeze stage (checked in Step 2) | `tests/tools/test_finalize_plan.py` | Verified |
| `tests/tools/test_finalize_plan.py` | Modify by adding a passing and failing case per check. | New checks need tests. | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` (checked in Step 2) | itself | Verified |
| `skills/issue-to-plan/workflow.md` | Modify Step 8a. | It lists the checks by hand. | REQ-004; AC-4 | `skills/issue-to-plan/workflow.md` Step 8a (checked in Step 2) | N/A: documentation | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `finalize_plan.py` row. | Behavior changes. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` row (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192406_wfimp012_finalize-plan-content-checks.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Each traceability violation yields one finding line.
- `AC-2` (`REQ-002`): Each table, risk, and ordering violation yields one finding line.
- `AC-3` (`REQ-003`): A Plan with a broken table exits 1.
- `AC-4` (`REQ-004`): Step 8a is shorter, and `check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001` to `REQ-003`: one passing and one failing Plan fixture per check.
- Run the new checks once over `plans/*.md` to find false positives before enabling.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan proctime001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp005 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp007 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp011 (`skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp013 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_plan_content_checks.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/finalize_plan.py` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_finalize_plan.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Low | 26 | High (99% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 | High (100% single author) | not applicable (not rsynced) |

## Design
Reuse `_workitem_markdown.py` table parsing. Order check: the first citation of each target path in Implementation steps must follow table row order. The preserved-information list, the choice of order, and the Path A collapse condition stay manual, because a Plan does not record its Path. Active Frozen Plans that fail the new checks are reported, not edited.

## Implementation steps
1. **Phase 1: Implement and test the checks**
   - [ ] Implement and test the checks (REQ-001, REQ-002, REQ-003; `tools/_plan_content_checks.py`, `tools/finalize_plan.py`, `tests/tools/test_finalize_plan.py`)
2. **Phase 2: Reduce Step 8a and update the inventory**
   - [ ] Reduce Step 8a and update the inventory (REQ-004; `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/_plan_content_checks.py` | Unit | `uv run pytest tests/tools/test_finalize_plan.py -q` | pass | 12 passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.
- **Risk**: A check is stricter than current Plan practice and blocks valid Plans. → **Mitigation**: run over active Plans first and narrow the rule where a finding is not a real defect.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement and test the checks | Completed | — | 20261223-213837 |  |
| 2 | Reduce Step 8a and update the inventory | Completed | — | 20261223-213837 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213638_01_tools__plan_content_checks.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213638_02_tools_finalize_plan.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213638_03_tests_tools_test_finalize_plan.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213638_04_skills_issue-to-plan_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-213638_05_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192406_wfimp012_finalize-plan-content-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194704
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `tools/_plan_content_checks.py`, `tools/finalize_plan.py`, `tests/tools/test_finalize_plan.py`, `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/_plan_content_checks.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/_plan_content_checks.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/_plan_content_checks.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Explicit in issue |
| REQ-001 | Required Changes | `tools/finalize_plan.py` | 1 | AC-1, AC-2 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tools/finalize_plan.py` | 1 | AC-1, AC-2 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/finalize_plan.py` | 1 | AC-1, AC-2 | `tests/tools/test_finalize_plan.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_finalize_plan.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/tools/test_finalize_plan.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Confirmed by repository evidence |
| REQ-003 | Constraints | `tests/tools/test_finalize_plan.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_finalize_plan.py` | Explicit in issue |
| REQ-004 | Acceptance Criteria | `skills/issue-to-plan/workflow.md` | 2 | AC-4 | text review | Explicit in issue |
| REQ-004 | Acceptance Criteria | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | text review | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213638 -->
