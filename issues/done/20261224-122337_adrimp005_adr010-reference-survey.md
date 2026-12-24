# Survey the references to withdrawn ADR-010 before condensing it

## Priority
Low

## Summary
ADR-010 is Withdrawn and owns no authority, but its 333-line body is kept. Survey who depends on that body and decide whether to condense it to a short tombstone.

## Background
- `docs/10_adr/adr_02_06_010_rag-fallback.md` has Status `Withdrawn`, with a withdrawal record; its text is kept as a historical record (Explicit in code of the document).
- References outside the ADR directory: `docs/21_rag/rag_05_01-configuration-reference.md` and `rag_00_document-guide.md` (front matter lists), `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (front matter list), `tests/test_run_cited_adr_tests.py` (a comment on the cited-test count), `tests/tools/test_adr_authority.py` (a comment that a Withdrawn ADR is not model-referenced), and archived baseline files (`rg -n "ADR-010|adr_02_06_010" docs tests tools config`).
- Whether any test or checker depends on the body (invariant rows, verification rows) is Needs confirmation; the visible hits are comments, front matter, and baselines.
- Adversarial verification (2026-12-24, issue-to-plan): the ADR-010 body cites no test path (`grep -c "tests/"` reports 0), so the cited-test runner does not depend on its body; the remaining constraints are `tools/check_adr_structure.py` (required sections) and `tools/check_adr_preservation.py` (always errors on a title, Approval, or INV change, not a gate). The investigation therefore reduces to running those two checkers against a trial tombstone.
- Resolution (2026-12-24, issue-to-plan Step 2): no Plan is created. The survey the issue asks for is complete: the body is read by no test or checker that cites it; the structure checker (`tools/check_adr_structure.py` required headings) and the preservation checker constrain any condensation, and a condensed text would still need the owner's approval of a change to a withdrawn decision record. Recommendation: keep ADR-010 as is. The withdrawal banner, the withdrawal approval record, and the past-tense marking of the corpus-identity passages already prevent reading it as current; condensing adds approval and checker overhead for little gain. Reopen only if the owner wants the file shortened.

## Problem
A withdrawn decision keeps full decision, invariant, and verification text that readers can mistake for current rules.

## Reason for Change
Readability and drift risk only; the status banner already says it is withdrawn. No urgency.

## Implementation Intent
First complete the survey and record which references need the body. Then, if none does, replace the body with a short record: withdrawal reason, the replacing statement (ADR-004 Decision Group 10), and links; keep front matter, status, and the withdrawal approval record. Condensing a Withdrawn ADR's text needs the owner's approval, so propose it rather than apply it in this issue.

## Target Files or Areas
- `docs/10_adr/adr_02_06_010_rag-fallback.md`
- References listed in Background

## Required Changes
- Produce the survey as a comment in the follow-up decision, not as a repository file.
- Run `uv run python tools/check_adr_authority.py` and the cited-test runner tests to confirm the body is not read by tooling (Needs confirmation).

## Constraints
- Do not edit ADR-010 in this issue.

## Acceptance Criteria
- The survey lists every reference and states, per reference, whether it needs the body.
- A recommendation (condense or keep) is recorded for the owner.

## Testing Expectations
`uv run pytest tests/test_run_cited_adr_tests.py tests/tools/test_adr_authority.py -q`.

## Documentation Impact
None in this issue.

## Out of Scope
- Editing ADR-010 or the withdrawal record.

## Dependencies
- N/A: none (sibling check found no open item).

## Unresolved Questions
- Whether any checker reads ADR-010's invariant or verification rows is Needs confirmation.
- The owner's preference to keep the full historical text is 不明.

## AI Implementation Instruction
Read-only investigation; report findings in the final answer and stop.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-122337
- **Related target files**: `docs/10_adr/adr_02_06_010_rag-fallback.md`
