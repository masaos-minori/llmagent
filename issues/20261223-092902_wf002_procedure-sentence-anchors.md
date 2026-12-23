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
Extend the citation rule in the procedure template and the generator workflow: a
citation of a document sentence quotes the sentence verbatim as the anchor and
keeps the line number only as an aid. `detect_stale_references.py` verifies the
quote against the current file first; the line number is checked only when no
quote anchor exists. Existing line-citation checks and the companion resolution
rule stay as they are.

## Target Files or Areas
- `templates/implementation-procedure.md` (citation form)
- `skills/plan-to-implementation-procedure/workflow.md` and `workflow-edge.md`
  (generator citation rule)
- `tools/detect_stale_references.py` (quote-anchor resolution)

## Required Changes
- One citation form: verbatim sentence quote as primary anchor, line number as
  secondary.
- The detector resolves quote anchors against the current file before any line
  number, including for companion files.
- A stale flag distinguishes "quote anchor not found" from "line number drifted
  but quote found".

## Constraints
- The detector stays read-only.
- Existing line-citation behavior for documents without a quote anchor must not
  change.
- No new label system: keep the `skills/DESIGN.md` Evidence labels and the
  detector's existing finding vocabulary.

## Acceptance Criteria
- A procedure citing a quoted sentence passes the detector when the line number
  has drifted but the quoted sentence is present.
- The 20261223 false-positive case (quote present, line drifted, different
  section) is reported as compatible by the tool, not by human judgment.
- A unit test pins both cases.

## Testing Expectations
- Unit tests in the existing `tests/tools/` set for `detect_stale_references.py`:
  quote-present-with-drifted-line (Pass), quote-missing (finding), line-only
  citation (unchanged behavior).
- Re-run the detector over the archived batch `20261222-200149` procedures; no
  finding for the docs citation above.

## Documentation Impact
Skill-workflow documentation and the procedure template only; no `docs/*.md`
domain doc change is required.

## Out of Scope
- Re-anchoring governance-document line citations
  (`plans/20261223-072921_gov003_stale-line-citations.md`).
- Line-number validation policy for Needs-Confirmation markers
  (`plans/20261223-072931_gov006_nc-line-number-validation.md`).
- Rewriting existing archived procedure documents.

## Dependencies
- Complementary to `plans/20261223-072921_gov003_stale-line-citations.md` and
  `plans/20261223-072931_gov006_nc-line-number-validation.md` (governance docs and
  marker validation; this issue covers procedure-document citations). No order
  required.
- No open issue covers this problem; the Phase 4 sibling check found no full
  overlap.

## Unresolved Questions
- Whether the generator should require quote anchors for all document citations
  or only for citations inside multi-sentence sections — an assumption left for
  planning.

## AI Implementation Instruction
Extend the existing detector finding vocabulary; do not create a second checker or
a new finding type outside it. Keep the tool read-only. Add one test per
acceptance case. Do not re-anchor archived documents by hand.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-092902
- **Related target files**: templates/implementation-procedure.md, skills/plan-to-implementation-procedure/workflow.md, skills/plan-to-implementation-procedure/workflow-edge.md, tools/detect_stale_references.py
