## Goal
Correct the sentence on the `tool_approval` event fields to the corrected field meaning.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one sentence at line 50 at plan time. Out of scope: the rest of the file.

## Assumptions
- Owner decision (recommended default, resolved here): the evidence (emitter, cited test, `docs/41_db/db_10_audit_store.md`) all state the corrected meaning, so the recommendation to the owner is to approve the wording change as written below. No owner statement exists in the repository, and an approval, approver, or date is never invented: the ADR-001 and index rows are edited only when the task that runs this procedure carries an explicit owner statement; otherwise the cycle reports `Blocked` for those two rows with the missing approval named.
- The two `docs/23_agent/` sentences are not Accepted ADR text; they restate behavior that the code and test prove, so they are corrected without the ADR approval.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on the three pending ADR-003 approvals; the two edit different rows.

## Design decisions
- The sentence restates behavior proven by the code and test, so it is corrected without the ADR approval.

## Alternatives considered
N/A: the Plan fixes the approach (approval record first, wording second).

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`

### Procedure
Replace the field-meaning clause of the sentence.

### Method
Exact-text replacement; run the docs structure checker.

### Details
Replace `carries the `workflow_id` and the turn ID in its `task_id` field.` with `carries the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`.`

## Compatibility considerations
N/A: documentation wording only; the audit requirement and persisted fields are unchanged.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "turn ID in its" docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` returns no line.
- `uv run python tools/check_docs_structure.py` reports no issue.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The sentence states `turn_id` as the turn and `task_id` as the workflow task.

## Out of Scope
- Any other line of the file.
- `scripts/agent/tool_audit.py`, audit event DTOs, and stored audit evidence.
- Approval Records, Alternatives Considered, and Known Deviations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the sentence | Completed | 20261219-211257 | 20261219-211257 | Sentence corrected to the turn in `turn_id` and the workflow task in `task_id`. |
| 2 | Run the docs structure checker and the validation gates | Completed | 20261219-211257 | 20261219-211257 | check_docs_structure and run_validation_gates.py Pass. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/done/20261219-092848_adrclean002_inv11-task-turn-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203819_adrclean002_inv11-task-turn-id.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204303
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
