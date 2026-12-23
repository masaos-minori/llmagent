# Remove repeated Plan-wide checks from procedure authoring and implementation

## Priority
Medium

## Summary
The plan-to-implementation-procedure Step 3a tells the AI to run two Plan-wide checks per row, and the Step 3c per-document checks overlap with `finalize_procedures.py`. The code-implementation Steps 3e, 4 and 6 run `run_validation_gates.py` repeatedly. Run each once at the right point.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `skills/plan-to-implementation-procedure/quickref.md` line 10 labels `check_evidence_freshness.py check {plan_path}` and the `check_plan_citations.py` drift check "per row", but both take the Plan path (`Explicit in code`; `rg -n 'check_evidence_freshness|check_plan_citations' skills/plan-to-implementation-procedure/`). Step 3c runs `detect_stale_references.py` and `check_workitem_traceability.py --file` per document (`workflow.md` lines 311-312), and `finalize_procedures.py {plan_path}` (line 313) and `finish_plan_procedures.py` (line 387, which runs `finalize_procedures.py`) check the whole Plan again (`Explicit in code`). In `skills/code-implementation/workflow.md` Step 3e (line 363) runs the gate tool, the documentation-only case of Step 4 (line 392) names it, and Step 6 (line 458) runs it again (`Explicit in code`); the sentence at line 363 and line 458 both say "once", which can be read as once per Step or once per cycle. Per-document traceability cost is the subject of `wfeff001`.

## Problem
The same Plan-wide checks run N times for N rows, and the gate runs up to three times per cycle without an intervening edit.

## Reason for Change
These are mechanical repeats on the critical path of every plan, and "once" wording invites both too many and too few runs.

## Implementation Intent
Run the Plan-wide checks once at the start of Step 3 and again only after a Plan correction. Generate all rows, then run `finalize_procedures.py` once, keeping per-document checks only for a mismatch. In code-implementation, run the gate after the last edit of the cycle; run it in Step 6 only when Step 5 edited a file.

## Target Files or Areas
- `skills/plan-to-implementation-procedure/workflow.md` (Steps 3a-3c, 4), `quickref.md`
- `skills/code-implementation/workflow.md` (Steps 3e, 4, 6), `quickref.md`, `workflow-direct.md`

## Required Changes
- Move the two Plan-wide checks out of the per-row loop; state when they re-run.
- State the order "all rows, then one `finalize_procedures.py`".
- Reword the "once" sentences so each says once per what.
- Keep the Step 6 run conditional on an edit in Step 5.

## Constraints
- A check that a row's own content needs (stale references of one document) stays per document.
- No checker is removed from the gate set.

## Acceptance Criteria
- Each Plan-wide check appears once in the Step 3 loop text, with the re-run condition.
- The three code-implementation gate runs have an explicit condition each.
- `uv run python tools/check_skills_references.py` reports no finding.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The two quickrefs and workflows only.

## Out of Scope
- Making `check_workitem_traceability.py --file` faster (`wfeff001`).
- Automating procedure bookkeeping (`wfeff005`).

## Dependencies
- `issues/20261223-174400_wfeff001_traceability-file-scope.md` and `issues/20261223-174404_wfeff005_procedure-bookkeeping-auto.md` concern the same Steps; no order is required.
- issues/20261223-192357_wfimp003_one-full-suite-command.md rewrites the full-suite wording of `skills/code-implementation/`; do it first.

## Unresolved Questions
- Whether Step 3a's per-row repeat was meant to follow a Plan correction (`Needs confirmation`); the intent is read from the text only.

## AI Implementation Instruction
Do not change which checks exist. Only move them and fix their frequency wording.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: Step 3a runs `check_evidence_freshness.py check {plan_path}` and the citation drift check inside the per-row loop, and `finish_plan_procedures.py` runs `finalize_procedures.py` again after Step 3c may have run it.
- Mostly refuted for `code-implementation`: Step 6 already skips when Step 5 made no edit, and the documentation-only case already says Step 6 reruns the gate only for Step 5's edits. Only the wording of "once" remains to be qualified.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192400
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/quickref.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/quickref.md`
