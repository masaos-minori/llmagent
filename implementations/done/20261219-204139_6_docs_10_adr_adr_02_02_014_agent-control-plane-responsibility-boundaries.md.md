## Goal
Mark the posture row that cites ADR-003 Decision Detail 16 as pending approval while `AAL-022` is open.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one table row at line 141 at plan time. Out of scope: every other row, and the approval entry of ADR-014 itself.

## Assumptions
- Owner decision (recommended default, resolved here): no owner statement exists in the repository, and an approval, approver, or date is never invented. The procedure puts the three questions to the owner in the final report and takes the blocked path; it takes the approved path only when the task that runs it carries an explicit owner statement for that item.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on ADR-001 INV-11; the two edit different rows, so the order does not matter.

## Design decisions
- The row cites `ADR-003 Decision Detail #16` for the exclusion of an unaccepted posture, so it gets the parenthetical `(approval pending, AAL-022)` after the citation while the item is open; kept unchanged when item 16 was approved.

## Alternatives considered
N/A: the Plan fixes the approach (decision write-up first, edits second).

## Implementation
### Target file
`docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`

### Procedure
Edit the single row, or record it as kept when item 16 was approved.

### Method
Exact-text replacement of `(ADR-003 Decision Detail #16)`; run `tools/check_adr_preservation.py`.

### Details
Replace `(ADR-003 Decision Detail #16)` with `(ADR-003 Decision Detail #16, approval pending, AAL-022)` in that row only.

## Compatibility considerations
N/A: documentation wording only; no Decision, Invariant, or Approval Record is removed.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "approval pending, AAL-022" docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` shows one line (blocked path).
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_authority.py` report no ERROR.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The row does not present a pending decision as approved.

## Out of Scope
- Any other line of the file.
- Runtime behavior, tests, and `scripts/`.
- The ADR-008 and ADR-012 amendments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the row (or record it as kept) | Completed | 20261219-211257 | 20261219-211257 | Added `, approval pending, AAL-022` to the posture row citation of Decision Detail #16. |
| 2 | Run the ADR checkers and the validation gates | Completed | 20261219-211257 | 20261219-211257 | check_adr_structure and check_adr_preservation: no ERROR; run_validation_gates.py Pass. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261219-092847_adrclean001_adr003-pending-approvals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203704_adrclean001_adr003-pending-approvals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204139
- **Related target files**: `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`
