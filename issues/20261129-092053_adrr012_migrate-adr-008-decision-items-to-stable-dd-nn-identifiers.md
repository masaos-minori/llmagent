# Migrate ADR-008 decision items to stable DD-NN identifiers

## Priority
Low

## Summary
Add `DD-NN` identifiers to the 27 Decision Details of `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` and rewrite its positional citations into attributed identifier form, after the adrr011 Plan has landed the convention and the checker rules.

## Background
Decisions (maintainer, 2026-11-29, recorded from the adrr011 unknowns review):
- Scope: ADR-008 first; the other 13 ADRs with a `### Decision Details` list are out of this Issue.
- A citation-form rewrite inside `## Approval` or `## Known Deviations` is approval-neutral under `docs/00_governance/governance_01_documentation-policy.md:329`.
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` `:76` and `:203` cite "Decision Detail #22" but mean ADR-008 item 22 (the schema-mismatch rule, `adr_02_05_008:138`); ADR-006 has 20 items.
Evidence (`Explicit in code`, 2026-11-29): the ADR-008 ceiling is 54865 B with the file at 54845 B and `adr_01_index.md` is at its 45685 B ceiling, both in `tools/_docs_size_exceptions.py:65,108`; `tools/check_adr_preservation.py` reports a changed `## Approval` or `## Known Deviations` section as ERROR and is a manual gate; `registry/manifests/invariant_coverage.yaml` carries positional citations (for example `:105`). The earlier counts (189 items, 107 and 151 citations) were not reproduced (a simple count gives 179 items for 14 ADRs); re-measure first.

## Problem
Positional "Decision Detail #N" citations drift when a decision list is edited, and the ADR-006 citation is already dangling.

## Reason for Change
The convention and checker rules of the adrr011 Plan are additive; without the migration no ADR uses them.

## Implementation Intent
State the approval-neutral reading in `governance_01` next to `:329`; reconcile `tools/check_adr_preservation.py` with it; add `DD-NN` to ADR-008's list; rewrite ADR-008-related citations (including the ADR-006 attribution, one word per sentence, with the sentence-level mapping the preservation gate requires); regenerate the invariant manifest in the same commit; re-accept the size ceilings.

## Target Files or Areas
- `tools/check_adr_preservation.py`
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `tools/_docs_size_exceptions.py`, `rules/tool-gates.md`, `tools/TOOL_DESCRIPTIONS.md`, `tests/tools/test_check_adr_preservation.py`
Further rows are decided at plan time from a fresh citation count.

## Required Changes
- Re-measure the item and citation counts, then list every positional citation of ADR-008 items.
- Make the preservation gate and `governance_01` agree on the approval-neutral rewrite.
- Migrate ADR-008 and attribute the two ADR-006 citations; regenerate the manifest; re-accept the ceilings.

## Constraints
- Do not change any decision or approval wording beyond the identifier references.
- Preserve approval history (`governance_01:337`).

## Acceptance Criteria
- [ ] Every ADR-008 decision item carries a `DD-NN` that the adrr011 checker rules accept.
- [ ] `tools/check_adr_preservation.py` reports no ERROR for the citation rewrites.
- [ ] ADR-006 `:76,203` name ADR-008.

## Testing Expectations
`tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_docs_structure.py`, and the manifest regeneration check.

## Documentation Impact
Yes. The listed ADR and governance files.

## Out of Scope
- ADRs other than ADR-008 (except the two ADR-006 attributions).

## Dependencies
Depends on the adrr011 Plan (plans/20261128-230626_adrr011_adr-stable-decision-ids.md) being implemented first.

## Unresolved Questions
- Verified 2026-11-29 (issue-to-plan): ADR-008 has 27 items and 47 positional citations on 28 lines (Decision 31, Summary 4, Approval 4, Invariants 3, Known Deviations 2, three other sections 1 each); 19 attributed citations of its items sit in 8 other files and stay valid because an identifier equals the list number.
- Verified: the manifest and `adr_01_index.md` cite no ADR-008 item (`invariant_coverage.yaml:105` is ADR-003), so no regeneration is needed for this scope.
- Verified: `tools/check_adr_preservation.py` reports ERROR (not WARNING) for any change to `## Approval`, `## Known Deviations`, and `INV-NN` lines, so the gate itself must treat citation forms as equivalent; `governance_01` needs no edit here because the adrr011 Plan already states the approval-neutral class.
- Ordering: blocked by the adrr011 Plan (the convention and checker rules), recorded as a `Depends on` and a blocking Unknown in the Plan.

## AI Implementation Instruction
Do not alter decision or approval wording. Report the preservation gate's sentence-level mapping for each edited sentence.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: raised from the adrr011 unknowns review
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-092053
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
