## Goal
- A procedure with an unfinished step cannot be archived without a recorded reason.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `_get_workitem_files` in `tools/manage_workitem_stage.py` globs only the open directory.
- A scan of the execution tables found about 670 files in `plans/done` and 630 in `implementations/done` with Pending, In Progress, or Blocked rows. The scan is approximate and must be repeated with the tool's own parser.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Measured with the tool's parser: 666 of 3910 plans and 580 of 15301 procedures in `done/` have open rows.
- Refuted: `detect-unexecuted-archive` does read `implementations/done` (recent window).
- Mostly by design for plans: `finish_plan_procedures.py` archives a Plan before implementation, so `Pending` rows are expected there.
- Confirmed hole: `pending_rows` matches only `Pending`.

## Problem
The archive cannot be trusted as a record of what was done.

## Reason for Change
`detect-stale` reads only open items, and `detect-unexecuted-archive` reads only recent procedure archives.

## Implementation Intent
Close the remaining hole in the implementation close gate and leave existing archives as they are.

## Requirements
- `REQ-001`: `close-implementation` refuses a `Pending`, `In Progress`, or `Blocked` row unless forced with a reason.
- `REQ-002`: The workflow skill states the rule and that archived plans carry `Pending` rows by design.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_status_table.py` | Modify: add a helper for unfinished rows. | Only `Pending` rows are selected. | REQ-001; AC-1 | `pending_rows` (checked in Step 2) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tools/manage_workitem_stage.py` | Modify: gate on the new helper. | `In Progress` and `Blocked` pass. | REQ-001; AC-1 | `cmd_close_implementation` (checked in Step 2) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tests/tools/test_manage_workitem_stage.py` | Modify: add the status cases. | New behavior. | REQ-001; AC-1 | close tests (checked in Step 2) | N/A: no test covers it | Verified |
| `skills/code-implementation/workflow.md` | Modify: state the close rule and the plan-row convention. | It owns step status. | REQ-002; AC-2 | Plan Execution Status update (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests cover each status and the forced path.
- `AC-2` (`REQ-002`): The skill text matches.

## Tests
- Close-gate cases.

## Documentation Impact
skills/code-implementation/workflow.md.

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
| `tools/_workitem_status_table.py` | Modify | Low | N/A | N/A | not applicable |
| `tools/manage_workitem_stage.py` | Modify | Low | N/A | N/A | not applicable |
| `tests/tools/test_manage_workitem_stage.py` | Modify | Low | N/A | N/A | rsynced |
| `skills/code-implementation/workflow.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`close-implementation` refuses `In Progress` and `Blocked` rows as well as `Pending`, with the existing `--force --reason` override. Plan archives are not gated: a procedure-route Plan is archived when its procedures are created, and its rows are completed later. Existing archived rows are historical and are not rewritten; `detect-unexecuted-archive --days N` already reads `implementations/done`.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `tools/_workitem_status_table.py`, `tools/manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage.py`, `skills/code-implementation/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/tools/test_manage_workitem_stage.py tests/tools/test_manage_workitem_stage_new.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A flow archives with a blocked row on purpose → **Mitigation**: `--force --reason` records it.
- **Risk**: The skill exceeds its size limit → **Mitigation**: Run `tools/check_skill_size.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130402 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121713_01_tools__workitem_status_table.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121713_02_tools_manage_workitem_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121713_03_tests_tools_test_manage_workitem_stage.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121713_04_skills_code-implementation_workflow.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115034_archsteps001_reconcile-archived-open-steps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120316
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `tools/_workitem_status_table.py`, `tools/manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage.py`, `skills/code-implementation/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/_workitem_status_table.py` | 1 | AC-1 | `tests/tools/test_manage_workitem_stage.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tools/manage_workitem_stage.py` | 1 | AC-1 | `tests/tools/test_manage_workitem_stage.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/tools/test_manage_workitem_stage.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/code-implementation/workflow.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121713 -->
