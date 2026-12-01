# docs(adr-006): synchronize retention-registry decisions and clarify Known Deviations

## Priority
High

## Summary
In `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, remove the obsolete statement that the retention-participant registry is unapproved and that purge is blocked until it is, replace the satisfied Review Trigger with a future-change trigger, and make the empty `Known Deviations` section explicit. Documentation only.

## Background
Evidence (Explicit in docs, 2026-12-01):
- Decision Detail 18 (line 90) ends with "The model of that persistent source (a consumer registry) is not yet approved; this is an open owner decision, and no purge may run until it is approved."
- The Current Decision Approval at line 361 (given 2026-11-29) covers the persistent retention-participant registry (Decision Detail 18), the acknowledgement and decommission clause of Decision Detail 19 and INV-19, and the dedicated-task wording of Decision Detail 20 and INV-22: the registry table shape, registration at the first successful ACK, the ADMIN decommission procedure, ownership, and the legal-hold flag. INV-19 (line 215), the Decision Detail 19 text (line 91), and the Verification row (line 278) already rely on the approved registry.
- The Review Trigger at line 334 reads "The retention-participant registry model is approved, or the retention rules or capacity thresholds change"; the approval it waits for has been given.
- `## Known Deviations` (line 320) is empty. Other ADRs write "Not applicable" there (for example ADR-001, ADR-007, ADR-012, ADR-013, ADR-014).

## Problem
The ADR contradicts itself on whether the registry is approved. An empty `Known Deviations` section reads as an omission, and an implementer may put open decisions, verification gaps, or pending approvals into it, although each has its own section.

## Reason for Change
Both defects concern the current status and classification of the same ADR; one pass avoids leaving contradictory status language. The priority is High because the obsolete sentence says purge must not run, which is the opposite of the approved contract.

## Implementation Intent
- Rewrite the end of Decision Detail 18 to state the approved contract: `retention_participants` is the persistent source of truth for retention participants; a consumer is registered on its first successful ACK; decommission is an explicit ADMIN operation; a legal hold blocks purge; authorization generations, connected subscribers, stored offsets, and delivery rows are not substitutes for the registry. Take each statement from the approval at line 361, INV-19, and Decision Detail 19, and add nothing beyond them.
- Remove the statements that the model is unapproved, that ownership is an open owner decision, and that purge is prohibited until approval.
- Replace the Review Trigger at line 334 with a future-change trigger covering changes to the registry shape, registration timing, decommission procedures, legal-hold semantics, or ownership boundaries (keep the "retention rules or capacity thresholds change" part).
- Replace the empty `Known Deviations` with: "Not applicable. Open design decisions, verification gaps, and pending approvals are recorded respectively in the Replay Contract, Verification, and Approval Record sections; none is classified here as a confirmed implementation deviation."
- While editing, fix spelling, punctuation, capitalization, and hyphenation, and use `retention participant` and `retention-participant registry` consistently.

## Target Files or Areas
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

## Required Changes
- Update Decision Detail 18 and the Decision Details that repeat the obsolete status, if a search finds any.
- Update the Review Triggers and the Known Deviations section as above.
- Preserve invariant IDs, test paths, table structure, and approval dates exactly.

## Constraints
- No retention behavior, schema, or eligibility rule is invented or changed; every sentence of the new text is traceable to the approved text.
- Do not list the approved registry as a deviation; do not move an open decision, verification gap, or pending approval into `Known Deviations`; do not remove or mark approved any pending approval entry.
- `tools/check_adr_structure.py` and `tools/check_known_deviation_sync.py` must keep passing; the section keeps its heading and position.
- Preserve Markdown structure, front matter, and generated guard blocks.

## Acceptance Criteria
- ADR-006 no longer says the registry is unapproved or that purge is blocked pending approval.
- The Decision Details, INV-19, the Verification row, and the Approval Record describe the same approved contract.
- The approval-based Review Trigger is replaced by a future-change trigger.
- `Known Deviations` is not empty, and no open decision, gap, or pending approval is classified as a deviation.
- No pending approval entry changed, and no retention behavior was invented.
- The Markdown stays valid and the ADR checks pass.

## Testing Expectations
- Search for `not yet approved`, `open owner decision`, `no purge may run until`, and equivalent wording; none remains.
- Compare the revised Decision Detail 18 with INV-19 and the 2026-11-29 Approval Record, and review the Replay Contract, Verification, Approval Record, and Known Deviations sections together.
- Run `tools/check_adr_structure.py`, `tools/check_known_deviation_sync.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
This issue is the documentation change; `docs/10_adr/adr_01_index.md` is updated by `adrdocs004`, not here.

## Out of Scope
- Modifying the registry schema, retention eligibility, or purge behavior.
- Resolving the replay-start open decision and adding the missing INV-17 test.
- Approving pending amendments; defining EventBus producers or consumers.

## Dependencies
- Blocks: issues/20261201-174058_adrdocs004_adr-index-summary.md, which must be updated from the corrected source ADR.

## Unresolved Questions
- 不明: whether `tools/check_adr_preservation.py` (decision-item gate) accepts a rewritten Decision Detail 18, or requires a recorded approval for a text change; the implementer runs it first and reports. The text change aligns the ADR to an approval already recorded, so no new approval is assumed.
- Assumption: the memo's example wording for `Known Deviations` is used as given.

## AI Implementation Instruction
- Edit only the one ADR; derive every new statement from text already in it.
- Do not touch approval records or invariant text; stop and report if the preservation gate requires an approval.
- Run the checks above and report their results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-174056
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
