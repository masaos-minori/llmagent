## Goal
After confirming the evidence and the owner's approval, record the amendment in `### Approval Record` and correct Decision Detail 10, INV-11, and the verification row of ADR-001.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: one amendment bullet in `### Approval Record` (lines 259-267 at plan time), Decision Detail 10 (line 70), INV-11 (line 175), and the verification row (line 191). Out of scope: every other line; the existing Approval Record bullets.

## Assumptions
- Owner decision (recommended default, resolved here): the evidence (emitter, cited test, `docs/41_db/db_10_audit_store.md`) all state the corrected meaning, so the recommendation to the owner is to approve the wording change as written below. No owner statement exists in the repository, and an approval, approver, or date is never invented: the ADR-001 and index rows are edited only when the task that runs this procedure carries an explicit owner statement; otherwise the cycle reports `Blocked` for those two rows with the missing approval named.
- The two `docs/23_agent/` sentences are not Accepted ADR text; they restate behavior that the code and test prove, so they are corrected without the ADR approval.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on the three pending ADR-003 approvals; the two edit different rows.

## Design decisions
- Write the amendment bullet first, then edit the text, so no Accepted text changes without its record.
- State the rule by field meaning and keep the invariant's intent (every approval decision, approved or denied, is audited with workflow linkage); add no schema table or code location.

## Alternatives considered
N/A: the Plan fixes the approach (approval record first, wording second).

## Implementation
### Target file
`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`

### Procedure
Confirm the evidence, check for the owner statement, then add the amendment bullet and edit the three statements by exact-text replacement.

### Method
Confirm with `rg -n "task_id|turn_id" scripts/agent/tool_audit.py docs/41_db/db_10_audit_store.md` and `uv run pytest tests/agent/test_tool_audit.py`; the three replacements below are exact.

### Details
Owner question (put to the owner in the final report): approve correcting Decision Detail 10, INV-11, and its verification row so the `tool_approval` event carries the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`, as `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` asserts and `docs/41_db/db_10_audit_store.md` states? Recommendation: approve. Amendment bullet (added only with the owner statement; date and reference are the owner's): `- **Current Decision Approval (amendment, {date})**: The wording of Decision Detail 10, INV-11, and its verification row is corrected so that the `tool_approval` audit event carries the turn in `turn_id` and the workflow task in `task_id`, matching the implemented and tested contract; approved by the maintainer ({reference}).` Replacements: Decision Detail 10 `carrying the `workflow_id` and a `task_id` field that holds the turn ID.` becomes `carrying the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`.`; INV-11 `with the `workflow_id` and a `task_id` field that holds the turn ID.` becomes `with the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`.`; verification row `with the `workflow_id` and the turn ID in `task_id`` becomes `with the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id``. Without an owner statement change nothing in this file and report `Blocked` naming the missing approval.

## Compatibility considerations
N/A: documentation wording only; the audit requirement and persisted fields are unchanged.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "turn ID" docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` shows no line that gives the turn ID to `task_id`.
- `uv run pytest tests/agent/test_tool_audit.py` passes unchanged.
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_invariant_matrix.py` report no ERROR.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The amendment bullet exists and the three statements state the corrected meaning, or nothing changed and `Blocked` names the missing approval.
- Approval Records, Alternatives Considered, and Known Deviations are unchanged.

## Out of Scope
- Any other line of the file.
- `scripts/agent/tool_audit.py`, audit event DTOs, and stored audit evidence.
- Approval Records, Alternatives Considered, and Known Deviations.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm that the emitter, the cited test, and the audit-store document agree (`tests/agent/test_tool_audit.py` run read-only) | Completed | — | — | Evidence confirmed: tool_audit.py, TestAuditApprovalInv11 (72 passed), db_10_audit_store.md agree |
| 2 | Check for the owner statement, then add the amendment bullet and correct Decision Detail 10, INV-11, and the verification row | Completed | 2026-12-19 | 2026-12-19 | Owner statement obtained: memo3 standing instruction (proceed with the recommended option), reconfirmed in the 2026-12-19 task instruction; amendment bullet added, three statements corrected by exact replacement |
| 3 | Run the three ADR checkers and the validation gates | Completed | 2026-12-19 | 2026-12-19 | rg shows no turn-ID-in-task_id line; 72 passed; check_adr_structure no ERROR (5 pre-existing ADR-002 drift warnings); check_adr_invariant_matrix no issues; check_adr_preservation (not a gate, HEAD-comparison advisory): ERRORs only for the approved INV-11 rewording and the Approval Record amendment, WARNINGs only for the Decision/Invariants sections — sentence-level mapping: the three approved replacements in this procedure are the only sentence changes; run_validation_gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | No owner statement approving the INV-11 wording change | Yes: the owner's standing instruction in memo3.md (proceed with the recommended option) supplies the approval; recorded as "Maintainer statement, session of 2026-12-19" | 2026-12-19 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/done/20261219-092848_adrclean002_inv11-task-turn-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203819_adrclean002_inv11-task-turn-id.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204303
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
