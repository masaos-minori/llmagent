# Make Traceability source citations resolvable at generation time

## Priority
High

## Summary
Source citations in procedure documents can hold annotation text or trailing
whitespace that `tools/check_workitem_traceability.py` cannot resolve. Write the
exact post-move path at generation (or normalize in the checker), and add the
traceability check to the procedure-generation step so the mismatch is caught at
generation instead of at commit time.

## Background
Operationally observed on 20261223 during batch `20261222-200149`:
`check_workitem_traceability.py --active-only` reported four `missing-source-file`
findings on two procedure documents whose `Source issue` / `Source plan` values
carried a `(moved after generation)` annotation and a trailing space before the
closing backtick. Normalizing the citations to the exact
`issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md` and
`plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md` paths made
the checker Pass. The pipeline moves the plan to `plans/done/` at the end of
procedure generation, so a citation written from the pre-move state is stale by
construction. The exact component that emits the annotation is `Needs
confirmation`: no annotation rule exists in `templates/` or `skills/` at the time
of writing (`rg` over `templates/`, `skills/`, `rules/`, `tools/` finds no
occurrence).

## Problem
The citation form the generator produces is not the form the checker resolves, so
every batch whose plan is moved during generation can fail the commit gate with
false findings and need manual normalization.

## Reason for Change
The mismatch blocked commit creation in this session (the gate is part of the
commit workflow). Detecting it at generation keeps the batch self-verifying per
`rules/ai-execution.md` Repository Tool Usage item 8, instead of deferring the
failure to Phase 4 of the commit.

## Implementation Intent
One side owns the fix, decided at planning. Recommended: the generator writes the
post-move canonical path with no annotation, because the move is its own action
and `clean_path` in `tools/_workitem_fields.py` already normalizes backtick and
`N/A` handling; extending the checker to accept annotations is the fallback if a
documented annotation convention is chosen instead. Separately, add the
traceability check to the post-write checks of
`skills/plan-to-implementation-procedure/quickref.md` Step 3c, next to
`detect_stale_references.py` and `check_workitem_structure.py`.

## Target Files or Areas
- `tools/check_workitem_traceability.py` (and `clean_path` in
  `tools/_workitem_fields.py` under the checker-side option)
- `skills/plan-to-implementation-procedure/quickref.md` (Step 3c post-write checks)
- `templates/implementation-procedure.md` (citation form guidance)

## Required Changes
- One documented rule: a `Source issue` / `Source plan` value is the exact
  repository-relative path, with no annotation and no trailing whitespace.
- The generator writes the post-move path (recommended) or the checker resolves
  annotation and whitespace, per the decision above.
- Step 3c runs `check_workitem_traceability.py` on the generated document.

## Constraints
- The checker stays read-only (`tools/check_workitem_traceability.py` docstring:
  never writes, renames, moves, or deletes work items).
- Exit-status semantics of the checker's finding categories must not change;
  `missing-source-file` remains a gating category.

## Acceptance Criteria
- A generated procedure whose plan is moved to `plans/done/` during generation
  cites the post-move path and the checker reports no `missing-source-file`
  finding without manual editing.
- Step 3c lists the traceability check among the post-write checks.
- A unit test pins the chosen behavior (annotation rejected, or annotation
  resolved) and the whitespace case.

## Testing Expectations
- Unit tests in the existing `tests/tools/` test set for the checker or
  `clean_path`, covering: annotated citation, trailing-space citation, exact path.
- Re-run the checker over `implementations/done/` and `plans/done/` for the batch
  `20261222-200149`; result must be Pass with no manual fix.

## Documentation Impact
Skill-workflow documentation only (`skills/plan-to-implementation-procedure/`,
template guidance); no `docs/*.md` domain doc change is required.

## Out of Scope
- Backfilling historical archived documents beyond re-verifying them read-only.
- Changing any other finding category of the checker.
- Line-number citation policy (covered by `plans/20261223-072921_gov003_stale-line-citations.md`
  and `plans/20261223-072931_gov006_nc-line-number-validation.md`, both out of this issue's scope).

## Dependencies
- Complementary to `plans/20261223-072921_gov003_stale-line-citations.md` (governance
  documents, explicitly excludes tool-side line validation) and
  `plans/20261223-072931_gov006_nc-line-number-validation.md`; no order required.
- No open issue covers this problem (`issues/` has no open file; the Phase 4
  sibling check found no full overlap).

## Unresolved Questions
- Which side owns the fix (generator writes post-move paths vs checker
  normalizes annotations) — `Needs confirmation`, recommended generator-side.
- The component that wrote the `(moved after generation)` annotation is unconfirmed;
  a Needs-Confirmation marker must be placed at the heading in the affected
  `skills/`/`templates/` section only when a Needs-Confirmation item is actually added to a document — here the marker lives in this issue's Background only.

## AI Implementation Instruction
Decide the fix side before editing; do not implement both. Keep the checker
read-only. Add one test per decision-table case. Do not rewrite archived
documents; only verify them. State the assumption above if a generator rule is
chosen instead of checker normalization.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-092803
- **Related target files**: tools/check_workitem_traceability.py, tools/_workitem_fields.py, skills/plan-to-implementation-procedure/quickref.md, templates/implementation-procedure.md
