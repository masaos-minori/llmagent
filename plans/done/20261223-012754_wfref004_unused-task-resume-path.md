## Goal
- The workflow page states that the `existing_task_id` resume path is kept and has no operator entry point.

## Priority
Low

## Scope
- **In-Scope**: Record the decision to keep the resume path; correct the "Resuming Existing Tasks" section.
- **Out-of-Scope**: Any code or test change; a new command or other production caller; the claim contract of the wfrecovery001 Plan; startup recovery of stale attempts.
- **Dependencies**: The replay scope of issue wfref003 is decided (session scope), so replay does not need this path. Issue wfref002 edits the same function and keeps the resume branch.

## Background
The wfrecovery001 Plan records an owner decision of 2026-10-30 (UNK-01): keep a resume contract (`pending` and `failed` claimable; `running`, `completed`, `halted` rejected) and keep the documents describing resume, although no caller passes `existing_task_id`. That Plan's design was superseded by lease-based recovery, and its claim contract was not implemented.

## Problem
`Orchestrator` calls `execute_turn()` without `existing_task_id`, so the resume branch of `_init_workflow_task()` runs only from tests. The page describes resumption without saying that no caller exists.

## Reason for Change
The unused branch reads as an operator feature.

## Implementation Intent
Keep the code as it is and make the page state the actual behavior.

## Requirements
- `REQ-001`: The decision to keep the resume path is recorded with its options and authority.
- `REQ-002`: The "Resuming Existing Tasks" section states that no production caller or operator entry point supplies `existing_task_id`, and that only a missing task and a `halted` task are rejected.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify the "Resuming Existing Tasks" section to add the missing-entry-point statement and the actual status check. | The section reads as a reachable operator feature. | `REQ-002` / `AC-1` | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` heading "Resuming Existing Tasks"; `scripts/agent/orchestrator.py` `execute_turn(` call with three positional arguments and `boundary` (checked in Step 2) | `N/A: documentation` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow_engine_adapter.py` | `_init_workflow_task()` rejects only a missing or `halted` task. | `REQ-002` |
| `scripts/agent/orchestrator.py` | The only production caller of `execute_turn()`. | `REQ-002` |
| `docs/23_agent/agent_06_04_tool-execution-and-approval-canonical.md` | States that incomplete outcomes are not resumed automatically; consistent with keeping the path. | `REQ-002` |
| `docs/23_agent/agent_03_02_turn-processing-flow-llm-tool-loop.md` | Links to the section anchor, which must not change. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`): The section says that no production caller or operator command supplies `existing_task_id` and names the two rejected cases; the heading is unchanged.

The source issue's criterion "either a production caller exists or no resume parameter and documentation remain" does not apply under the keep decision. The issue's own Implementation Intent defines the keep outcome as recording that no operator entry point exists.

## Tests
- `REQ-002`: Documentation checkers. The existing adapter resume tests stay unchanged.

## Documentation Impact
Update `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` (`REQ-002`), in English.

## Assumptions
- The 2026-10-30 decision stays in force until the owner revokes it; the supersession of its Plan's design does not revoke it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The 2026-10-30 contract also rejects `running` and `completed`; the current guard does not. No production path reaches the guard. | No decision to implement or drop that part | Settle it when a caller is wired, or when the owner revokes the contract | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
### Owner decision
- The issue says removal needs the owner to revoke the 2026-10-30 decision. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (when something needs owner confirmation, examine it in detail and proceed with the recommended option). The choice below is adopted under that instruction. It is not an individually given approval.
- Option A (chosen): keep the path until revoked. A general instruction does not revoke a specific earlier decision, and keeping changes no behavior.
- Option B: remove the parameter, branch, tests, and documentation. Rejected: it needs an explicit revocation of the 2026-10-30 decision.
- Option C: wire an operator entry point. Rejected: the issue forbids adding a command without approval.
- Path A: one documentation file.

## Implementation steps
1. **Phase 1: Document the kept path**
   - [ ] Update the section without renaming its heading (`REQ-001`, `REQ-002`; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` (`REQ-002`; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Checkers | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

`diff-cover`: N/A: no scripts/ Python target.

## Risks
- **Risk**: The kept branch is mistaken for a usable feature. → **Mitigation**: The section states that no entry point exists.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Document the kept path | Completed | — | 20261223-152209 |  |
| 2 | Verification | Completed | — | 20261223-152209 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-150547_01_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003111_wfref004_unused-task-resume-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-012754
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Implementation Intent (record that no operator entry point exists) | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 1, 2 | AC-1 | Documentation checkers | Confirmed by repository evidence |
| REQ-001 | Required Changes (record the decision) | N/A: verification only, no file row | 1 | AC-1 | Plan Design section | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-150547 -->
