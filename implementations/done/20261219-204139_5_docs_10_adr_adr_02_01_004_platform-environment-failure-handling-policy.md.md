## Goal
Mark the item that defers the permitted static-registry use to ADR-003 Decision Detail 15 as pending approval while `AAL-021` is open.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the one sentence at line 117 at plan time (Group 2 item 23). Out of scope: ADR-004's own decisions, including the posture `FAILED` abort rows.

## Assumptions
- Owner decision (recommended default, resolved here): no owner statement exists in the repository, and an approval, approver, or date is never invented. The procedure puts the three questions to the owner in the final report and takes the blocked path; it takes the approved path only when the task that runs it carries an explicit owner statement for that item.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on ADR-001 INV-11; the two edit different rows, so the order does not matter.

## Design decisions
- The sentence cites `ADR-003 Decision Detail #15` as the definition, so it gets the parenthetical `(approval pending, AAL-021)` after the citation while the item is open; kept unchanged when item 15 was approved.
- ADR-004's own safety/integrity decisions are not touched: ADR-004 owns the abort consequence.

## Alternatives considered
N/A: the Plan fixes the approach (decision write-up first, edits second).

## Implementation
### Target file
`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`

### Procedure
Edit the single sentence, or record it as kept when item 15 was approved.

### Method
Exact-text replacement of `defined by ADR-003 Decision Detail #15.`; run `tools/check_adr_preservation.py`.

### Details
Replace `is defined by ADR-003 Decision Detail #15.` with `is defined by ADR-003 Decision Detail #15 (approval pending, AAL-021).`

## Compatibility considerations
N/A: documentation wording only; no Decision, Invariant, or Approval Record is removed.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n "approval pending, AAL-021" docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` shows one line (blocked path).
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_authority.py` report no ERROR.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The sentence does not present a pending decision as approved; no ADR-004 decision changed.

## Out of Scope
- Any other line of the file.
- Runtime behavior, tests, and `scripts/`.
- The ADR-008 and ADR-012 amendments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the sentence (or record it as kept) | Completed | 20261219-211257 | 20261219-211257 | Added `(approval pending, AAL-021)` to item 23. check_adr_preservation reports one WARNING (Decision section text changed) for this annotation only; sentence mapping: item 23, citation of Decision Detail #15 gained the pending marker, no decision wording changed. |
| 2 | Run the ADR checkers and the validation gates | Completed | 20261219-211257 | 20261219-211257 | check_adr_structure no ERROR; run_validation_gates.py Pass. |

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
- **Related target files**: `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
