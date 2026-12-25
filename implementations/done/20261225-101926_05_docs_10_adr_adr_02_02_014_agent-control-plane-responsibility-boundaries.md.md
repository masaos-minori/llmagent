## Goal
Place `WorkflowEngineAdapter` relative to the Workflow Engine in ADR-014 Decision Detail 1, as a pending amendment (`REQ-004`: adapter position).

## Scope
**Release unit**: pending-amendment ledger
Phase 3 of the Plan; changes decision text, so it is written in the pending form and tracked by AAL-055.

## Assumptions
- `## Status` stays `Accepted`; the implementer writes no approval text, approver, or date, and the pending bullet is the only Approval Record edit (governance_01 "ADR Pending Amendment Form").
- The ledger entry (document 01 of this Plan, Phase 1) exists before this document is applied; they are committed together (release unit).
- The adapter behavior stated below is what the code does: `scripts/agent/workflow_engine_adapter.py:381` `store.create_task`, `:285` `update_task_status(..., "halted")` on a turn-entry failure, and `_status_for_exit` (`:67`) returns `halted` only for a cancellation (checked in Step 3).

## Design decisions
- Describe the adapter as Engine-side wiring that writes a status only for an exit the Engine did not record; do not widen the adapter's authority and do not move code.
- Keep ADR-001's mandatoriness and uniqueness sentence untouched.

## Alternatives considered
Rejected: leave the behavior undocumented (a later reviewer reports a false violation), or change the code to match the ADR (see the Plan's Design "Rejected" list).

## Implementation
### Target file
`docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`

### Procedure
1. Re-read Decision Detail 1, the Workflow Engine bullet (line 59), and the Approval Record (line 192 to 201).
2. Insert the adapter sentence in the bullet; add the pending bullet.

### Method
Exact-string insertion; the pending bullet follows the form of the existing `Current Decision Approval (pending)` bullet of ADR-009.

### Details
- In the Workflow Engine bullet of Decision Detail 1, insert before `Another retry concept (`ToolLoopGuard.check_retry()``: ``WorkflowEngineAdapter` (`scripts/agent/workflow_engine_adapter.py`) is the Engine-side wiring of a turn: it creates the Task through `StateStore` and writes a task status only for an exit the Workflow Engine did not record (a turn-entry failure before the Engine runs, or a cancellation); it never decides stage transitions or retries and never overwrites a status the Engine wrote.`
- Under `### Approval Record`, after the last `Current Decision Approval` bullet and before the line starting `This ADR's `Accepted` status`, add: `- **Current Decision Approval (pending)**: ADR-014 Decision Detail 1 states that `WorkflowEngineAdapter` is the Engine-side wiring of a turn that creates the Task and writes a task status only for an exit the Workflow Engine did not record, as the adapter already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-055.`

## Compatibility considerations
N/A: documentation only; no ADR-001 text changes

## Security considerations
N/A: documentation only; the pending text describes existing behavior and changes no control

## Rollback considerations
N/A: revert the commit; withdrawal of pending text follows governance_01 "Reading an Accepted ADR with Pending Amendments"

## Validation plan
- `uv run python tools/check_adr_structure.py` (the pending bullet resolves its ledger entry), `tools/check_adr_reference.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_authority.py`, `tools/check_known_deviation_sync.py`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The Workflow Engine bullet carries the adapter sentence; one pending bullet cites `AAL-055`; `## Status` is `Accepted`; the checkers pass.

## Out of Scope
- Moving Task creation or status writes into the Engine; ADR-001 text; approving the bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the adapter sentence and the pending bullet | Completed | 20261225-103612 | 20261225-103612 | Files: docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md. |
| 2 | Run the ADR checkers and the documentation gates | Completed | 20261225-103612 | 20261225-103612 | documentation-only: ADR checkers, run_validation_gates and 353 cited tests passed |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261225-101332_adramd001_reconcile-adr-wording-with.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-101436_adramd001_reconcile-adr-wording-with.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-101926
- **Related target files**: `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`
