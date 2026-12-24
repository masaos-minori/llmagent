# State in the ADR guide how Invariants relate to Decision Details

## Priority
Low

## Summary
Many ADRs restate Decision Details word for word as Invariants. Record in the ADR document guide whether that is intended, so editors know that both must change together.

## Background
- A comparison of the Decision Details list with the Invariants list of each ADR (ad hoc script run in this review, Derived; reproduce by diffing the two lists) found near-duplicate pairs: ADR-007 8 of 12, ADR-009 8 of 12, ADR-008 7 of 28, ADR-006 6 of 20, ADR-010 4 of 14; most other ADRs 0 to 2.
- The recent edits show the cost: the ADR-008 store-count removal had to edit Decision Details 25 and 26 and INV-19 together, and the ADR-009 cleanup keeps Decision Detail numbers stable because the invariants cite the same rules.
- `docs/10_adr/adr_00_document-guide.md` does not say how the two lists relate (Needs confirmation: read the guide and `docs/00_governance/governance_01_documentation-policy.md` ADR template section).
- Adversarial verification (2026-12-24, issue-to-plan): the premise that the restatement is unplanned is wrong. `docs/00_governance/governance_01_documentation-policy.md` (ADR Responsibilities and Historical Content) already states that every current-contract section of an ADR (Decision, Invariants, Failure Policy, Verification) must be complete on its own, and that content moves out of an ADR only when a maintenance benefit is demonstrated and the destination has exactly one authoritative owner. `templates/adr.md` (Invariants) states what an Invariant is: a condition that must be kept through internal changes and can be judged and, where possible, tested. The relationship the issue wanted to add is therefore stated by the governance document and the template, and the duplicates are by design.
- Resolution (2026-12-24, issue-to-plan Step 2): no Plan is created. A guide bullet would restate governance text and add a third place to maintain, against the single-owner rule. Reducing a specific duplicate is tracked per ADR (the ADR-007 case is issue adrnxt001).

## Problem
Without a stated relationship, editors cannot tell whether a Decision Detail and its Invariant are one rule or two, and may update only one.

## Reason for Change
Low: no defect today; a single guide sentence prevents drift.

## Implementation Intent
Recommended wording: an Invariant is a testable statement derived from a Decision Detail; when both state the same rule they must change together, and the Invariant ID is the stable reference for verification. Do not remove existing duplicates in this issue.

## Target Files or Areas
- `docs/10_adr/adr_00_document-guide.md`

## Required Changes
- Check the governance template text first; if it already states the relationship, link to it instead of adding a sentence.
- Add one bullet to the guide.

## Constraints
- Documentation only; the guide is not an Approval Record.

## Acceptance Criteria
- The guide states the relationship in one bullet that does not contradict `governance_01`; `uv run python tools/check_adr_reference.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Not required: documentation only.

## Documentation Impact
One bullet in the guide.

## Out of Scope
- Removing duplicates (see the ADR-007 issue), and changing the ADR template.

## Dependencies
- N/A: none

## Unresolved Questions
- N/A: resolved above (the governance template already states the relationship).

## AI Implementation Instruction
One bullet only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-130740
- **Related target files**: `docs/10_adr/adr_00_document-guide.md`
