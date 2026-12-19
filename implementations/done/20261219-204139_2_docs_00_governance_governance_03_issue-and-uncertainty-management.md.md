## Goal
Keep the ledger entries `AAL-021` to `AAL-023` with a stated blocker, or remove the entry of an item whose approval was recorded in ADR-003, so the ledger agrees with the ADR.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: Active Items `AAL-021`, `AAL-022`, `AAL-023` (lines 538-562 at plan time). Out of scope: every other entry, the Rules text, and `Approver`/`Date` values (they stay `Not recorded` until the maintainer states them).

## Assumptions
- Owner decision (recommended default, resolved here): no owner statement exists in the repository, and an approval, approver, or date is never invented. The procedure puts the three questions to the owner in the final report and takes the blocked path; it takes the approved path only when the task that runs it carries an explicit owner statement for that item.
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on ADR-001 INV-11; the two edit different rows, so the order does not matter.

## Design decisions
- Blocked path: add one `**Blocker:**` bullet to each kept entry stating that the owner decision was requested on 2026-12-19 and is not given; if `tools/check_adr_structure.py` rejects the extra bullet, append the same sentence to the entry's `Scope` bullet instead.
- Approved path: remove exactly the entries whose approval the previous procedure recorded; the ADR and the ledger change in the same commit.

## Alternatives considered
N/A: the Plan fixes the approach (decision write-up first, edits second).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
Read the entries, apply the path chosen in the previous procedure, and run the checker.

### Method
Exact-text replacement per entry; keep the entry format of the other entries.

### Details
Blocker sentence: `The owner decision was requested on 2026-12-19 and is not given; the item stays blocked and is not promoted.` The ledger Rules forbid writing approval text or an entry for a past approval, so no approver or date is written.

## Compatibility considerations
N/A: documentation wording only; no Decision, Invariant, or Approval Record is removed.

## Security considerations
N/A: instruction text only, no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Each of `AAL-021` to `AAL-023` is present with a blocker, or absent exactly when its approval is recorded in ADR-003 (`rg -n "AAL-02[123]" docs`).
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_authority.py` report no ERROR.
- `uv run python tools/run_validation_gates.py` passes for the changed file.

## Completion criteria
- The ledger and ADR-003 agree for each of the three items.
- `Approver` and `Date` still read `Not recorded` for every kept entry.

## Out of Scope
- Any other line of the file.
- Runtime behavior, tests, and `scripts/`.
- The ADR-008 and ADR-012 amendments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the ledger outcome (blocker, or entry removal) per item | Completed | 20261219-211257 | 20261219-211257 | Added a Blocker bullet to AAL-021, AAL-022, AAL-023; Approver and Date stay Not recorded. |
| 2 | Run the ADR structure checker and the validation gates | Completed | 20261219-211257 | 20261219-211257 | check_adr_structure accepts the extra bullet (no ERROR); run_validation_gates.py Pass. |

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
- **Source issue**: issues/done/20261219-092847_adrclean001_adr003-pending-approvals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-203704_adrclean001_adr003-pending-approvals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-204139
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
