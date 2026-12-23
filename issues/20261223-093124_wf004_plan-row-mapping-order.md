# Report plan-row-to-document mapping and execution order for a batch

## Priority
Medium

## Summary
Add a read-only report that maps every row of a Plan's target table to the
procedure document covering it — companion rows point to their parent document —
and verifies a work list's order against the Plan's seq, so batch completeness and
work order are tool-checkable instead of manually cross-checked.

## Background
Operationally observed on 20261223 during batch `20261222-200149`: the work list
named procedure files only, and row 06 (`tests/rag/test_rag_utils.py`) has no
standalone procedure document because it is a companion of procedure 01 under the
companion rule (`skills/plan-to-implementation-procedure/SKILL.md` Core rules);
confirming "no missing work" required a manual cross-check against the Plan table.
Existing tools understand the relationship but do not print the mapping:
`tools/check_plan_target_rows.py` reports companion eligibility and duplicate rows,
and `tools/check_workitem_traceability.py --plan-coverage` reports findings
(row-uncovered, path-covered-twice, companion-multi-row, companion-not-eligible).
Sibling order resolution exists in `tools/detect_stale_references.py` (`(new)`
names resolved from earlier-`seq` siblings; `--sibling-order any` accepts any
order), but no tool checks that an execution work list follows the Plan's order;
in this batch the work order matched the Plan seq only by convention.

## Problem
From a filename-only work list, a companion-covered row looks like missing work.
Execution order is a convention: a wrong order surfaces late as a
sibling-resolution failure rather than as a flagged wrong order.

## Reason for Change
The manual cross-check was actually paid in this batch. Without a mapping report,
every multi-procedure batch re-pays it, and order correctness stays unverifiable.

## Implementation Intent
Extend one existing tool — `--plan-coverage` in
`tools/check_workitem_traceability.py` or the `view_workitem.py` report, decided
at planning — to print, per Plan row: seq, file path, covering document, or
`companion of row N` for companion rows. The order part takes the work list as an
argument (or reports the canonical Plan order) and flags a deviation from seq.
Report-only: findings use the existing vocabulary, the tools stay read-only, and no
execution behavior changes.

## Target Files or Areas
- `tools/check_workitem_traceability.py` (`--plan-coverage` mode)
- `tools/check_plan_target_rows.py`
- `tools/view_workitem.py`
- `tools/TOOL_DESCRIPTIONS.md` (row update for the chosen tool)

## Required Changes
- Row-to-document mapping output, including companion rows pointing to the parent
  document.
- Work-list order verification against Plan seq, reported as a finding.
- `TOOL_DESCRIPTIONS.md` updated for the changed tool row.

## Constraints
- Both tools stay read-only.
- No new finding categories outside the existing vocabulary of the chosen tool.
- Output stays parseable (the chosen tool's existing `--format json/csv` behavior).

## Acceptance Criteria
- Running the report on `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
  shows row 06 as companion of the `scripts/rag/utils.py` document, and every other
  row mapped to its procedure document.
- A work list in non-seq order produces an order finding; a seq-order list produces none.
- Unit tests pin both behaviors in the existing `tests/tools/` set.

## Testing Expectations
- Unit tests in `tests/tools/` for the mapping output and the order finding.
- Re-run the report over the archived batch; result matches the manual
  cross-check performed on 20261223.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` row update only; no `docs/*.md` domain doc change is
required.

## Out of Scope
- Generating or auto-updating work-list files (memo lists).
- Enforcing order at execution time; this issue reports only.
- Changing any sibling-resolution behavior in `detect_stale_references.py`.

## Dependencies
- `issues/20261223-092803_wf001_traceability-citation-exact-paths.md` adds a step
  that runs the traceability checker at generation; independent, no order required.
- No open issue covers this problem; the Phase 4 sibling check found no overlap
  (`view_workitem.py` was last extended by the completed plan `wkitem002`, no
  conflict).

## Unresolved Questions
- Which tool hosts the mapping and order report — `Needs confirmation`, decide at
  planning.
- Whether the order finding gates exit status or stays informational —
  `Needs confirmation`, recommended informational, consistent with
  `--plan-coverage` being an opt-in mode.

## AI Implementation Instruction
Choose one tool before editing and update only its `TOOL_DESCRIPTIONS.md` row.
Extend the existing finding vocabulary; do not add a new checker. Add one test per
acceptance case. Do not touch execution workflow behavior.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-093124
- **Related target files**: tools/check_workitem_traceability.py, tools/check_plan_target_rows.py, tools/view_workitem.py, tools/TOOL_DESCRIPTIONS.md
