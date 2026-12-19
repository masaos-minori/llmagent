## Goal
Correct the same sentence in the Note of the tool-level approval document, then search `docs/` once for remaining hits.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one sentence at line 27 at plan time, and the read-only final search of `docs/`. Out of scope: the rest of the file.

## Assumptions
- Owner decision (recommended default, resolved here): the evidence (emitter, cited test, `docs/41_db/db_10_audit_store.md`) all state the corrected meaning, so the recommendation to the owner is to approve the wording change as written below. No owner statement exists in the repository, and an approval, approver, or date is never invented: the ADR-001 and index rows are edited only when the task that runs this procedure carries an explicit owner statement; otherwise the cycle reports `Blocked` for those two rows with the missing approval named.
- The two `docs/23_agent/` sentences are not Accepted ADR text; they restate behavior that the code and test prove, so they are corrected without the ADR approval.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on the three pending ADR-003 approvals; the two edit different rows.

## Design decisions
- The sentence restates behavior proven by the code and test, so it is corrected without the ADR approval.
- The final search lists each remaining hit as fixed or intentionally kept in the Notes (`UNK-02`).

## Alternatives considered
N/A: the Plan fixes the approach (approval record first, wording second).

## Implementation
### Target file
`docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`

### Procedure
Replace the field-meaning clause, then run the search.

### Method
Exact-text replacement; `rg -n "turn ID.{0,14}task_id|task_id.{0,25}turn ID" docs` once.

### Details
Replace `carries the `workflow_id` and the turn ID in its `task_id` field.` with `carries the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`.` The search must return no hit that is not recorded in the Notes as fixed or intentionally kept (a hit inside `docs/41_db/` that states `task_id` is never a turn identifier is correct and kept).

## Compatibility considerations
N/A: documentation wording only; the audit requirement and persisted fields are unchanged.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- The phrase search of `docs/` returns only listed or correct hits.
- `uv run python tools/check_docs_structure.py` reports no issue.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The sentence states the corrected meaning and the search result is recorded.

## Out of Scope
- Any other line of the file.
- `scripts/agent/tool_audit.py`, audit event DTOs, and stored audit evidence.
- Approval Records, Alternatives Considered, and Known Deviations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Correct the sentence | Completed | 20261219-211257 | 20261219-211257 | Sentence corrected. Final docs search: remaining hits are only ADR-001 lines 70, 175, 191 and the index row 194, all gated by the missing owner approval (listed as unfixed, procedures 204303_1 and _2 Blocked). |
| 2 | Search `docs/` once and record each hit, then run the docs structure checker and the validation gates | Completed | 20261219-211257 | 20261219-211257 | tests/agent/test_tool_audit.py 72 passed; check_docs_structure and run_validation_gates.py Pass. |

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
- **Related target files**: `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`
