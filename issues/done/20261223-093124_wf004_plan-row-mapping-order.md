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

Verification (2026-12-23, adversarial pass):
- `tools/check_plan_target_rows.py plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
  prints `companion: seq 6 tests/rag/test_rag_utils.py <- row 1` but no covering document per row.
- `uv run python tools/check_workitem_traceability.py --plan-coverage <that plan>` reports
  `No findings` and prints no mapping.
- The issue omits `tools/view_workitem.py order`: it already lists a Plan's procedures in phase order
  (`cmd_order`), but only globs `implementations/*.md`, so an archived batch prints
  `No procedures found`. `view_workitem.py trace` lists the procedures of a Plan including `done/`.
- `generate_workitem.py` assigns `seq`, so the Plan's row order is the order to check against.

## Problem
From a filename-only work list, a companion-covered row looks like missing work.
Execution order is a convention: a wrong order surfaces late as a
sibling-resolution failure rather than as a flagged wrong order.

## Reason for Change
The manual cross-check was actually paid in this batch. Without a mapping report,
every multi-procedure batch re-pays it, and order correctness stays unverifiable.

## Implementation Intent
Decided 2026-12-23: host the report in `tools/view_workitem.py order` (the issue's decision point;
the tool already owns "procedures of one Plan in order"). `order` also reads `implementations/done/`
and prints, per Plan target row, the seq, the path, and the covering document, or `companion of
row N`; an uncovered row is printed as such. Optional work-list paths after `--work-list` are checked
against the Plan's seq: a deviation is printed as an informational `order` line (exit code
unchanged). Both tools stay read-only; `check_workitem_traceability.py` is unchanged.

## Target Files or Areas
- `tools/view_workitem.py` (`order`)
- `tests/tools/test_view_workitem.py`
- `tools/TOOL_DESCRIPTIONS.md` (`view_workitem.py` row)

## Required Changes
- `order` includes `implementations/done/` and prints the row-to-document mapping, companion rows
  pointing to the parent row.
- `order --work-list PATH...` prints an `order` line for a list not in Plan seq order.
- `TOOL_DESCRIPTIONS.md` updated for the changed row.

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
- No order required against the wf001 issue (it adds a Step 3c check; independent).
- Shares `tools/TOOL_DESCRIPTIONS.md` with the plans of wf001 and wf002 (different rows).

## Unresolved Questions
N/A: host tool decided (`view_workitem.py order`) and the order finding stays informational, on 2026-12-23.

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
