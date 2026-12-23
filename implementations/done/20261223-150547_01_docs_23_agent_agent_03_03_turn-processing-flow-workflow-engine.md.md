## Goal
- Modify the "Resuming Existing Tasks" section to add the missing-entry-point statement and the actual status check.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`.

## Assumptions
- The 2026-10-30 decision stays in force until the owner revokes it; the supersession of its Plan's design does not revoke it.

## Design decisions
- The issue says removal needs the owner to revoke the 2026-10-30 decision. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (when something needs owner confirmation, examine it in detail and proceed with the recommended option). The choice below is adopted under that instruction. It is not an individually given approval.
- Option A (chosen): keep the path until revoked. A general instruction does not revoke a specific earlier decision, and keeping changes no behavior.
- Option B: remove the parameter, branch, tests, and documentation. Rejected: it needs an explicit revocation of the 2026-10-30 decision.
- Option C: wire an operator entry point. Rejected: the issue forbids adding a command without approval.
- Path A: one documentation file.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
### Procedure
- Update the section without renaming its heading (`REQ-001`, `REQ-002`; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).
- Run `uv run python tools/run_validation_gates.py` (`REQ-002`; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`).
### Method
- The section reads as a reachable operator feature.
### Details
- The section reads as a reachable operator feature.
- `REQ-002`: The "Resuming Existing Tasks" section states that no production caller or operator entry point supplies `existing_task_id`, and that only a missing task and a `halted` task are rejected.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-002`): The section says that no production caller or operator command supplies `existing_task_id` and names the two rejected cases; the heading is unchanged.

## Out of Scope
- Any code or test change; a new command or other production caller; the claim contract of the wfrecovery001 Plan; startup recovery of stale attempts.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-152209 | 20261223-152209 | Implemented; validation gates and tests passed |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-152209 | 20261223-152209 | Implemented; validation gates and tests passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003111_wfref004_unused-task-resume-path.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-012754_wfref004_unused-task-resume-path.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-150547
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
