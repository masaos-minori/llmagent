# Make the AAL-044 ledger Decision text self-contained (remove the dangling "this plan" reference)

## Priority
Low

## Summary
The AAL-044 Decision field in `governance_03` Part 5 reads "The four
`audit.sqlite` cells of the Recovery Policy Matrix that this plan makes true:
...", but "this plan" has no antecedent inside the ledger entry or anywhere in
`governance_03`. Restate it self-contained, mirroring the ADR-008 pending-approval
bullet wording.

## Background
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:440-447`
  (AAL-044): ADR: ADR-008; Decision: "The four `audit.sqlite` cells of the
  Recovery Policy Matrix that this plan makes true: recovery source, manual
  restore, backup method, and physical integrity verification."; Approver/Date:
  Not recorded; Scope: `audit.sqlite` column of the Recovery Policy Matrix
  (`sed -n '440,448p'` on the file).
- The mirrored authoritative text is ADR-008
  (`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md:414`), whose
  "Current Decision Approval (pending)" bullet is self-contained: "The four
  amended `audit.sqlite` cells of the Recovery Policy Matrix, listed above
  (recovery source, manual restore, backup method, and physical integrity
  verification, ...) ... and it is tracked by AAL-044."
- `governance_01:333-337` requires pending decision text to appear as an ADR
  Approval Record bullet citing its ledger entry (`AAL-NNN`); the ledger entry is
  the `governance_03` mirror and should resolve on its own.
- The plan the entry originally referred to is the auditops003 backup/restore
  work (commit `e31ce577a` "feat(auditops003): add audit store query, export,
  backup, and restore surface"); "this plan" is a relative reference that was
  only meaningful in that plan's authoring context (`git log -S "this plan makes true"`).

## Problem
A reader of the ledger (or the `issue-to-plan` workflow that consumes it) cannot
resolve "this plan": `governance_03` contains no plan reference, and the entry
names no plan file. The ambiguity weakens the ledger's approval-tracking purpose
— an approver reading AAL-044 cannot tell which decision artifact is being
approved without cross-referencing ADR-008.

## Reason for Change
Ledger entries are the audit record for pending ADR decision approvals. A
dangling relative reference inside an audit record is a defect that the
quarterly ledger review should not have to catch; fixing it is a one-line,
behavior-free wording change.

## Implementation Intent
Rewrite the AAL-044 Decision field to state the four cells directly, without a
relative "this plan" reference, matching the ADR-008:414 bullet wording. No
semantic change to what is being approved.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (AAL-044, lines 440-447)

## Required Changes
- Replace "that this plan makes true" with a self-contained phrasing, e.g.
  "The four amended `audit.sqlite` cells of the Recovery Policy Matrix
  (recovery source, manual restore, backup method, and physical integrity
  verification), pending the approval recorded in ADR-008's Approval Record."
- Keep the AAL-044 ID, ADR, Approver, Date, and Scope fields unchanged.

## Constraints
Do not alter AAL-021/022/023 or any other ledger entry. Do not change ADR-008
(its bullet is already self-contained). Keep the entry within the AAL-NNN ledger
format.

## Acceptance Criteria
- The AAL-044 Decision field contains no relative reference ("this plan" /
  "the plan") and names the four cells explicitly.
- The rewritten text stays consistent with the ADR-008:414 pending-approval bullet.
- `governance_03` structure checks pass.

## Testing Expectations
`uv run python tools/check_workitem_structure.py` and
`uv run python tools/run_validation_gates.py`. No unit tests.

## Documentation Impact
Yes — this is a documentation fix. No new Known Issues / NC entry is needed
because the defect is removed, not deferred.

## Out of Scope
- Changing AAL-044's status, approver, or scope.
- Other AAL entries.
- ADR-008.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Make a single minimal wording edit to the AAL-044 Decision field; do not touch
adjacent entries; run the workitem-structure gate afterwards.

## Traceability
- **Workflow phase**: N/A: manually filed (governance-document review per `memo-issue.md`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-114612
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`