## Goal
Implement `REQ-005`: the doc states one outcome per cancellation window and matches the preparation-failure guard.

## Scope
**Release unit**: N/A: not part of a release unit

- One table row and one note bullet under Task Status Transitions.

## Assumptions
- The adapter change of this Plan is implemented first.

## Design decisions
- Record the outcome and its boundary only, with no call sites.

## Alternatives considered
N/A: wording change.

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Procedure
1. Replace the row that starts `The turn is cancelled while a stage is running`.
2. Correct the `Status write failure` bullet.

### Method
- Row exit text: the turn is cancelled at any point after the task row is created, including during turn entry. Status `halted`, writer turn adapter. Reason: keep the current reason, and state that the adapter waits for a creation already in progress.
- Bullet: only a write by the workflow engine is unguarded. Both adapter writes, for cancellation and for preparation failure, are best-effort: a failure is logged at error level with the task id, and the cancellation or the routed halt still propagates.

### Details
- Keep the creation-failure row (`pending`) unchanged.
- Before editing the bullet, confirm the guard in `_run_turn_entry` of the adapter.

## Compatibility considerations
N/A: documentation.

## Security considerations
N/A: documentation.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`
- `uv run python tools/check_adr_invariant_matrix.py`

## Completion criteria
- Each cancellation window has exactly one outcome, and the bullet matches the code.

## Out of Scope
- Other sections of the document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change in Implementation > Procedure | Completed | 2026-12-22 | 2026-12-22 | Files: docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-22 | 2026-12-22 | Validation gates and ADR invariant matrix passed |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261222-152915_cancelrev001_cancellation-window-pending-task.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-214628_cancelrev001_cancellation-window-pending-task.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-220515
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
