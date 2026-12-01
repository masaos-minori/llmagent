# docs(rag-adrs): align enforcement and verification wording in ADR-005 and ADR-009

## Priority
Medium

## Summary
Replace the claim in ADR-005 that the canonical/derived boundary "physically prevents" reverse updates with evidence-proportionate wording, and make ADR-009's Manual Review text say that INV-05, INV-06, INV-08, and INV-11 have only partial automated coverage. Documentation only.

## Background
Evidence (Explicit in docs, 2026-12-01):
- `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` line 103: "A clear separation between canonical and derived data ensures data consistency. It physically prevents the mistake of updating canonical data from a derived index." The documented controls are supported write paths, directional triggers, static checks, and consistency checks, which do not establish database-level physical impossibility.
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` lines 254-257 (Manual Review) say INV-05, INV-06, INV-08, and INV-11 "are covered by the automated rows above for the ingestion, rebuild, and storage paths", then list remaining manual scope (a real Sudachi dictionary failure, a SplitMode or dictionary change, and the `scripts/db/store_impl.py` insert path that no production call site reaches). The ADR Index rows for ADR-009 INV-05, INV-06, and INV-08 (lines 227-229) are `Partial`, and the summary (line 258) lists ADR-009 INV-05, INV-06, INV-08 and INV-11 under `CI (pull request), Partial`.

## Problem
ADR-005 states a stronger guarantee than its evidence supports; ADR-009's wording can be read as full coverage although the index records Partial.

## Reason for Change
Both are narrow wording fixes at the same RAG data-integrity boundary, and one review can check that the text separates the normative requirement, the enforcement mechanism, the evidence coverage, and the residual gap. The priority is Medium: no gate or status is wrong, only the prose.

## Implementation Intent
- ADR-005, Primary Reason for Adoption: "A clear canonical/derived boundary prevents reverse updates through the supported write paths and makes violations detectable through static and consistency checks." Keep INV-01 and the one-directional canonical-to-derived rule.
- ADR-009, Manual Review: state that INV-05, INV-06, INV-08, and INV-11 have partial automated coverage; that automated tests cover only the scenarios identified in the Automated Tests table; and that a real Sudachi dictionary failure, SplitMode or dictionary changes, and the currently unreachable `scripts/db/store_impl.py` insert path remain Non-Blocking manual-review scope.
- Use `canonical`, `derived`, `write path`, `Non-Blocking`, `SplitMode`, and `Sudachi` consistently; fix spelling, punctuation, articles, and hyphenation; preserve test paths, code identifiers, invariant IDs, and table structures.

## Target Files or Areas
- `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`
- `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

## Required Changes
- Edit the ADR-005 sentence and the ADR-009 Manual Review bullets as above; review every other use of `physical` in ADR-005 for the same overstatement.

## Constraints
- No gate, invariant, test reference, or implementation behavior changes; the Automated Tests table keeps its original `Blocking` values.
- Preserve the normative derived-to-canonical write prohibition.
- Preserve front matter, generated guard blocks, and Markdown structure.

## Acceptance Criteria
- ADR-005 no longer claims physical impossibility, still prohibits derived-to-canonical writes, and names supported write paths and static and consistency checks as the controls.
- ADR-009 says the four invariants have partial automated coverage, cannot be read as fully Confirmed, and keeps the documented remaining manual-review scope.
- No gate, invariant, test reference, or behavior changed, and both files stay valid.

## Testing Expectations
- Search ADR-005 for `physically prevents` and review all remaining uses of `physical`; compare its wording with its direct-write and consistency-check Verification rows.
- Compare ADR-009's wording with the ADR Index rows for INV-05, INV-06, INV-08, and INV-11, and confirm the Automated Tests table is unchanged.
- Run `tools/check_adr_structure.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- SQLite authorizer controls, repository permissions or triggers, and real-dictionary drill tests.
- Removing or formalizing `scripts/db/store_impl.py`.
- Changing any RAG invariant to Blocking or Confirmed.

## Dependencies
- None. Schedule after the High-priority issues `adrdocs001` to `adrdocs004`.

## Unresolved Questions
- 不明: whether `tools/check_adr_preservation.py` treats the ADR-005 sentence (a Decision rationale) as a decision-item change; the implementer runs it and reports.
- Assumption: the index rows named above are current at implementation time; the implementer re-reads them.

## AI Implementation Instruction
- Edit only the listed sentences and the editorial defects of those sections.
- Do not change the Automated Tests table or any evidence; stop and report if the wording needs a status change.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-174100
- **Related target files**: `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
