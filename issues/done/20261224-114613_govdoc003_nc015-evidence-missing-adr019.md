# Add ADR-019 to the NC-015 dated-records evidence list

## Priority
Low

## Summary
The NC-015 Evidence line lists the ADRs that carry a dated approval record as
"ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018", but ADR-019 (approved
2026-12-20) is missing. NC-015's Last Reviewed (2026-12-09) predates ADR-019's
addition. Update the evidence list.

## Background
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:297-313`
  (NC-015): the Question (:303) asks which original instruction approved
  ADR-001, 002, 004-010, 012-014 (the undated ones); the Evidence (:304) states
  "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record";
  Last Reviewed: 2026-12-09; Status: open; Owner: maintainer
  (`sed -n '297,313p'` on the file).
- ADR-019 (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
  carries "Approval Date: 2026-12-20" and was added in commit `c3ed60da0`
  (2026-12-20 10:55 +0900), after NC-015's Last Reviewed
  (`git log -1 --format=%ci c3ed60da0`).
- Verified dated records for the other listed ADRs: ADR-015 => 2026-09-19,
  ADR-016 => 2026-10-29, ADR-017 => 2026-11-12, ADR-018 => 2026-12-03,
  ADR-019 => 2026-12-20 (`grep -m1 "Approval Date"` over
  `docs/10_adr/adr_02_*_{015..019}_*.md`).

## Problem
NC-015's Evidence sentence is now incomplete: it omits ADR-019 from the set of
ADRs carrying a dated approval record. The NC's actionable scope (the undated
ADRs that need instruction confirmation) is unaffected — ADR-019 is dated and is
correctly excluded from the Question list — but the supporting evidence
misstates which ADRs are dated, which matters for an auditability-focused entry.

## Reason for Change
NC-015 is an open, maintainer-owned auditability entry; its evidence list should
reflect the current ADR inventory. The omission is ordinary drift (a new ADR
landed after the last review) and is cheap to correct now rather than at the next
quarterly review.

## Implementation Intent
Add ADR-019 to the dated-records enumeration in NC-015's Evidence line. Leave the
Question, Impact, Required Action, and status unchanged (ADR-019 is dated, so it
does not join the question list).

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (NC-015, lines 297-313; Evidence at :304)

## Required Changes
- Change "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record"
  to include ADR-019, e.g. "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and
  ADR-019 carry a dated record".
- Do not add ADR-019 to the Question's undated-ADR list.
- Optionally update Last Reviewed to the edit date per the entry's review
  convention.

## Constraints
Do not change NC-015's status, owner, or resolution target. Do not alter other NC
entries. Keep the entry within the NC field structure.

## Acceptance Criteria
- NC-015's Evidence lists ADR-019 among the dated-record ADRs.
- NC-015's Question still lists only undated ADRs (no ADR-019).
- `governance_03` structure checks pass.

## Testing Expectations
`uv run python tools/check_needs_confirmation_inventory.py` and
`uv run python tools/check_workitem_structure.py`; then
`uv run python tools/run_validation_gates.py`. No unit tests.

## Documentation Impact
Yes — documentation fix only. No new Known Issues / NC entry.

## Out of Scope
- Changing NC-015's scope or status.
- ADR-019 or other ADRs.
- Other NC entries.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Make a single minimal edit to the NC-015 Evidence line; do not touch the Question
or other fields; run the NC-inventory and workitem-structure gates afterwards.

## Traceability
- **Workflow phase**: N/A: manually filed (governance-document review per `memo-issue.md`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-114613
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`