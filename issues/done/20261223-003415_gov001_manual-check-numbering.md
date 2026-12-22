# governance_04 Manual Checks numbering contradicts item 23 and two cross-document section references are stale

## Priority
Medium

## Summary
Align the Manual Checks numbering statement in `docs/00_governance/governance_04_documentation-checks.md` with its actual sections, then fix the two cross-document section-number references in governance_01 and governance_05 that resolve to the wrong headings.

## Background
governance_04 states at its top that it defines "automated and manual checks" (L22) and that Automated Checks are items 1-16. The Manual Checks section (L283) contains items 17-22, and L285 states "the manual checks are items 17-22". Item 23, "Test Taxonomy Check (`check_test_taxonomy.py`)" (L353), sits inside the Manual Checks section and names a checker script, contradicting both the item range at L285 and the automated/manual split at L22. Two downstream documents cite section numbers that no longer match: `docs/00_governance/governance_01_documentation-policy.md` L405 cites 'governance_04 §18 "ADR Section Header Compliance"' while §18 is "Evidence Label Validation" and ADR Section Header Compliance is §19; `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md` L115 cites '"19. Area Dependency Graph Validation"' while that check is §20.

## Problem
A reader following governance_04's numbering gets the wrong section for two normative references, and the Manual Checks section contains an automated checker under a heading that says manual, so the item range at L285 is false as written.

## Reason for Change
Governance documents are contract documents; stale internal numbering silently misdirects agents that resolve citations mechanically. The section-number citations in governance_01 and governance_05 currently point at different headings than the titles they quote.

## Implementation Intent
Decide the correct classification of item 23. If `check_test_taxonomy.py` is run automatically in the standard validation sequence (`rules/toolchain.md` / `rules/tool-gates.md`), move it under Automated Checks and renumber; if its Manual placement is intentional (informational, non-gating execution), amend L285 and the section framing instead. Then update the quoted section numbers in governance_01 L405 and governance_05 L115 to the post-fix numbering.

## Target Files or Areas
- `docs/00_governance/governance_04_documentation-checks.md`
- `docs/00_governance/governance_01_documentation-policy.md`
- `docs/00_governance/governance_05_change-impact-and-dependency-graphs.md`
- `tools/check_adr_structure.py` (comment at L167 only)

## Required Changes
- Resolve the item 23 classification contradiction (move + renumber, or amend the scope statement at L285).
- Update governance_01 L405 to cite the current section number for "ADR Section Header Compliance".
- Update governance_05 L115 to cite the current section number for "Area Dependency Graph Validation".
- Update the `§18` citation in the `tools/check_adr_structure.py` comment.

## Constraints
- Per `skills/DESIGN.md` "Avoid implementation-reference duplication", fix the numbers only; do not restate the check descriptions in the citing documents.
- governance-class document changes require RACI approval per governance_05's own approval table.

## Acceptance Criteria
- L285 (or its replacement) is consistent with the actual items under Manual Checks after the fix.
- Item 23's placement matches the documented automated/manual split.
- The two cross-document citations resolve to the headings whose titles they quote.
- `uv run python tools/check_docs_consistency.py --domain governance` passes.

## Testing Expectations
Documentation-only change: run the governance docs consistency check and manually verify each cited section number resolves to the quoted heading. No code behavior changes.

## Documentation Impact
The three governance documents themselves are the documentation being corrected. The source comment at `tools/check_adr_structure.py` L167 also cites the stale section number and is corrected with them.

## Out of Scope
- Renaming any check section titles.
- Changing any checker behavior.
- Reordering the Automated Checks items.

## Dependencies
- N/A: none

## Unresolved Questions
- Whether `check_test_taxonomy.py` is intended to be an automated item or an intentional informational (non-gating) entry under Manual Checks. Confirmed as a contradiction of the stated range only; the intended classification needs the maintainer's decision.

## AI Implementation Instruction
Do not guess the classification. Check `rules/toolchain.md` and `rules/tool-gates.md` for how `check_test_taxonomy.py` is executed; choose renumber-or-move only if it runs automatically, otherwise amend the wording. Keep every change to numbering and citations; make no content edits beyond the three cited lines and the item 23 placement decision.

## Verification Results (2026-12-23, HEAD 8259fc6f7)
- Confirmed: L285 states items 17-22; item 23 is at L353 under Manual Checks; governance_01 L405 cites `§18` (actual 19); governance_05 L115 cites `19.` (actual 20).
- Confirmed: `check_test_taxonomy.py` runs automatically (`.github/workflows/ci.yml` L56-L57, `rules/tool-gates.md` L69, `rules/toolchain.md` L125). It is not a pre-commit hook.
- Refuted: "no other documents reference these section numbers". `tools/check_adr_structure.py` L167 cites `§18`. `tools/check_adr_reference.py` L13 (`§12`) and governance_01 L398 (`§10`) are correct.
- Decision (recommended, adopted per the owner instruction to proceed with recommendations): move item 23 to the end of Automated Checks as item 17 and renumber Manual Checks to 18-23. Resulting citations: ADR Section Header Compliance = 20, Area Dependency Graph Validation = 21.
- Refuted: the acceptance command `check_docs_consistency.py --domain governance` cannot run; `governance` is not a `--domain` choice. Use `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `uv run python tools/run_validation_gates.py` instead.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003415
- **Related target files**: docs/00_governance/governance_04_documentation-checks.md, docs/00_governance/governance_01_documentation-policy.md, docs/00_governance/governance_05_change-impact-and-dependency-graphs.md
