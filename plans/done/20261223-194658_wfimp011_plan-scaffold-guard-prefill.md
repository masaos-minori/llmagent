## Goal
- The Plan scaffold refuses a second Plan for one Issue and prefills four Issue fields.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Judgment fields including Goal, the Plan template, filename collision rules.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194544_proctime001_procedure-timestamp-collision.md | phase all | both change `tools/generate_workitem.py`, which is near its size limit
- **Depends on**: plans/20261223-194632_wfimp007_pipeline-doc-contradictions.md | phase all | both edit the Step 5 text

## Background
`render_plan` checks only that the Issue exists; `view_workitem.py list --source-issue` already finds Plans by Issue.

## Problem
The duplicate check depends on the AI, and fields are retyped by hand.

## Reason for Change
A deterministic step is a source of operation errors and tokens.

## Implementation Intent
Guard in the scaffold, reuse the existing lookup, and prefill only fields copied verbatim.

## Requirements
- `REQ-001`: Scaffolding fails without writing when a Plan in `plans/` or `plans/done/` has the same `Source issue`, and names it.
- `REQ-002`: The `Source issue` path (without it the guard cannot see an unfilled scaffold), `Priority`, `Background`, `Problem`, and `Reason for Change` are copied from the Issue; a missing section leaves the placeholder.
- `REQ-003`: The workflow relies on the guard, keeps the manual search as fallback, and says prefilled text is revised after verification.
- `REQ-004`: The tool inventory states both behaviors.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_plan_scaffold.py` | Create the guard and prefill functions. | `tools/generate_workitem.py` is 31767 B of 32768 B. | REQ-001, REQ-002; AC-1, AC-2 | `tools/view_workitem.py` `collect`; `tools/_workitem_markdown.py` (checked in Step 2) | `tests/tools/test_generate_workitem.py` | Verified |
| `tools/generate_workitem.py` | Modify `render_plan` to call them. | It checks only Issue existence. | REQ-001, REQ-002; AC-1, AC-2 | `tools/generate_workitem.py` `render_plan` (checked in Step 2) | `tests/tools/test_generate_workitem.py` | Verified |
| `tests/tools/test_generate_workitem.py` | Modify by adding guard and prefill tests. | New behavior needs tests. | REQ-001, REQ-002; AC-1, AC-2 | `tests/tools/test_generate_workitem.py` plan cases (checked in Step 2) | itself | Verified |
| `skills/issue-to-plan/workflow.md` | Modify the Step 5 generation bullets. | They ask for a manual repeat search. | REQ-003; AC-3 | `skills/issue-to-plan/workflow.md` Step 5 (checked in Step 2) | N/A: documentation | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `generate_workitem.py` row. | Behavior changes. | REQ-004; AC-4 | `tools/TOOL_DESCRIPTIONS.md` row (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192405_wfimp011_plan-scaffold-guard-prefill.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A second scaffold for one Issue exits non-zero, writes nothing, and names the existing Plan, also for a Plan under `done/`.
- `AC-2` (`REQ-002`): The four prefilled sections equal the Issue's text.
- `AC-3` (`REQ-003`): Step 5 states the fallback and the revision duty.
- `AC-4` (`REQ-004`): `uv run python tools/check_tool_descriptions_sync.py` passes.

## Tests
- `REQ-001`: Plan in `plans/`, Plan in `plans/done/`, no Plan.
- `REQ-002`: Issue with all sections and with one missing.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan proctime001 (`tests/tools/test_generate_workitem.py`, `tools/TOOL_DESCRIPTIONS.md`, `tools/generate_workitem.py`): sequencing: this Plan comes after it.
- Shared with Plan wfimp001 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp005 (`skills/issue-to-plan/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp007 (`skills/issue-to-plan/workflow.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp012 (`skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`): sequencing: it comes after this Plan.
- Shared with Plan wfimp013 (`tools/TOOL_DESCRIPTIONS.md`): compatible: the two edit different rows, sections, or sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_plan_scaffold.py` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `tools/generate_workitem.py` | Modify | Low | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_generate_workitem.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Low | 26 | High (99% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 145 | High (100% single author) | not applicable (not rsynced) |

## Design
Match the exact `- **Source issue**: {path}` line under `## Traceability`, as Step 1b does, treating `issues/` and `issues/done/` of one file name as the same Issue. The guard also applies to `--dry-run`. Prefill replaces only the template placeholder of a section. `Goal` must be one verifiable sentence, so it stays for the AI.

## Implementation steps
1. **Phase 1: Add the helper, call it, and test it**
   - [ ] Add the helper, call it, and test it (REQ-001, REQ-002; `tools/_workitem_plan_scaffold.py`, `tools/generate_workitem.py`, `tests/tools/test_generate_workitem.py`)
2. **Phase 2: Update the workflow and the inventory**
   - [ ] Update the workflow and the inventory (REQ-003, REQ-004; `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/_workitem_plan_scaffold.py` | Unit | `uv run pytest tests/tools/test_generate_workitem.py -q` | pass | 58 passed |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The edited pipeline `workflow.md` is exactly at its recorded size ceiling, so any growth fails `check_skill_size.py`. → **Mitigation**: replace text instead of adding it, shorten within the same section, and never raise the baseline.
- **Risk**: Prefilled claims that verification refutes stay in the Plan. → **Mitigation**: Step 5 requires revising them from the Step 2 findings.
- **Risk**: An intentional re-plan of one Issue is blocked. → **Mitigation**: the message names the Plan; the user removes or renames it deliberately.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper, call it, and test it | Completed | — | 20261223-213601 |  |
| 2 | Update the workflow and the inventory | Completed | — | 20261223-213601 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-213538_01_tools__workitem_plan_scaffold.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213538_02_tools_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213538_03_tests_tools_test_generate_workitem.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-213538_04_skills_issue-to-plan_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-213538_05_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192405_wfimp011_plan-scaffold-guard-prefill.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194658
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `tools/_workitem_plan_scaffold.py`, `tools/generate_workitem.py`, `tests/tools/test_generate_workitem.py`, `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/_workitem_plan_scaffold.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-002 | Required Changes | `tools/_workitem_plan_scaffold.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tools/generate_workitem.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-002 | Required Changes | `tools/generate_workitem.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/tools/test_generate_workitem.py` | 1 | AC-1, AC-2 | `tests/tools/test_generate_workitem.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes | `skills/issue-to-plan/workflow.md` | 2 | AC-3 | text review | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | tool description sync check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-213538 -->
