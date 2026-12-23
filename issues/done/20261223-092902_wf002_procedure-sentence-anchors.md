# Anchor procedure citations with sentence quotes instead of line numbers

## Priority
Medium

## Summary
Procedure documents cite evidence by line number, which drifts when the same file
is changed by a sibling procedure or a previously landed batch. Make the exact
quoted sentence the primary citation anchor, with the line number as secondary
information, so `tools/detect_stale_references.py` can verify a citation without
human disambiguation.

## Background
Operationally observed on 20261223 during batch `20261222-200149`:
`detect_stale_references.py` flagged
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` because its `:105` citation
no longer matched, while the procedure's target sentence was in a different
section and remained unchanged; the compatible case had to be judged manually.
The detector already resolves `(new)` marks and line citations, including for
companion test files (`skills/code-implementation/workflow.md` Step 3,
`skills/plan-to-implementation-procedure/workflow-edge.md`), so sentence-quote
resolution is the missing capability, not a parallel system.

Verification (2026-12-23, adversarial pass):
- The flag was not raised by `detect_stale_references.py`. Its line check is `line_out_of_bounds`
  only (`_check_line_refs`), and it reads `Line N` text, not `path:N`. The archived procedure
  `implementations/done/20261222-200149_07_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md`
  (line 10) names "the freshness tool" as the source.
- `tools/check_evidence_freshness.py check` reports a cited file as changed when any commit touched
  it since the Plan's `Evidence revision`; it does not look at which lines changed. That is the
  false positive: the change was the `:99` bullet, the citation was `:105`.
- `path:N` drift is already judged by `tools/check_procedure_line_citations.py` (a backticked
  identifier of the citing line must occur inside the cited range; otherwise `drift`).
- A quote-anchor convention would add a third mechanism and would not change the freshness result.

## Problem
Line-number citations in procedure documents are unstable anchors: any earlier
change to the cited file shifts them, producing stale flags that may be false
positives requiring human review, or that can send an implementer to the wrong
sentence.

## Reason for Change
This session paid the manual-judgment cost of one such flag. Procedure documents
are read by an AI implementer at execution time, so an ambiguous anchor affects
execution accuracy, not just understanding.

## Implementation Intent
Decided 2026-12-23 (user): narrow the work to the freshness false positive. For a cited file that
changed since the revision, `check_evidence_freshness.py check` also states whether the diff since
the revision touches any cited line range of that file, so a change outside the cited ranges is
distinguishable from one inside them. No sentence-quote citation form is introduced; the detector
and the citation checker are unchanged.

## Target Files or Areas
- `tools/check_evidence_freshness.py`
- `tests/tools/test_check_evidence_freshness.py`
- `tools/TOOL_DESCRIPTIONS.md` (row of the changed tool)

## Required Changes
- For each reported `changed` file that the document cites with `path:LINE` or `path:LINE-LINE`,
  print whether a hunk of the diff from the evidence revision to the working tree overlaps a cited
  range (`cited-lines-touched`) or not (`cited-lines-untouched`); a file cited without a line stays as
  before.
- The exit code, the `changed`, `uncommitted`, and `unrecorded` categories, and `record` are unchanged.

## Constraints
- The detector stays read-only.
- Existing line-citation behavior for documents without a quote anchor must not
  change.
- No new label system: keep the `skills/DESIGN.md` Evidence labels and the
  detector's existing finding vocabulary.

## Acceptance Criteria
- A cited file changed outside every cited range is reported as changed with `cited-lines-untouched`;
  a change overlapping a cited range is reported with `cited-lines-touched`.
- The `rag_02_02` case of batch `20261222-200149` (`:105` cited, `:99` changed) is `untouched`.
- Unit tests pin: touched, untouched, and a file cited without a line number.

## Testing Expectations
- Unit tests in `tests/tools/test_check_evidence_freshness.py` with a temporary git repository.
- Re-run the check against the archived batch procedures read-only.

## Documentation Impact
Skill-workflow documentation and the procedure template only; no `docs/*.md`
domain doc change is required.

## Out of Scope
- A sentence-quote citation form, changes to `tools/detect_stale_references.py`, and changes to
  `tools/check_procedure_line_citations.py`.
- Rewriting archived documents.
- `plans/20261223-072921_gov003_stale-line-citations.md` and `plans/20261223-072931_gov006_nc-line-number-validation.md`.

## Dependencies
- Complementary to `plans/20261223-072921_gov003_stale-line-citations.md` and
  `plans/20261223-072931_gov006_nc-line-number-validation.md` (governance docs and
  marker validation; this issue covers procedure-document citations). No order
  required.
- No open issue covers this problem; the Phase 4 sibling check found no full
  overlap.

## Unresolved Questions
N/A: scope decided on 2026-12-23 (freshness only); the quote-anchor question is withdrawn.

## AI Implementation Instruction
Keep the tool read-only and extend its existing output vocabulary (add a qualifier to the `changed`
line, no new exit code). Add one test per acceptance case. Do not re-anchor archived documents.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-092902
- **Related target files**: templates/implementation-procedure.md, skills/plan-to-implementation-procedure/workflow.md, skills/plan-to-implementation-procedure/workflow-edge.md, tools/detect_stale_references.py
