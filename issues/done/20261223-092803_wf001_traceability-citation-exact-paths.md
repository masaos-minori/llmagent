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
the checker Pass. The exact component that emits the annotation is `Needs
confirmation`: no annotation rule exists in `templates/` or `skills/` at the time
of writing (`rg` over `templates/`, `skills/`, `rules/`, `tools/` finds no
occurrence).

Verification (2026-12-23, adversarial pass):
- A pre-move citation is not stale by construction: `_source_path_exists` in
  `tools/check_workitem_traceability.py` resolves a missing or extra `done/` segment (its
  docstring records 544 of 550 sampled misses resolving that way).
- No generator emits the annotation: `rg -n "moved after generation" --glob '!issues/**'
  --glob '!plans/done/**' --glob '!implementations/done/**' .` has no hit, and
  `tools/generate_workitem.py` writes `plan_ref.as_posix()` unannotated. The annotation was
  typed by the executing session, so the generator needs no change.
- `templates/implementation-procedure.md` already requires the "exact repository-relative path"
  (`Source plan` field).
- The checker failure is real and comes from `clean_path` in `tools/_workitem_fields.py`: it splits
  on whitespace before unwrapping the backtick pair. Measured with `uv run python -c` on
  `clean_path`: `` `plans/x.md ` (moved after generation) `` and
  `` `plans/x.md (moved after generation) ` `` both return `` `plans/x.md `` (a leading backtick, so
  the path is reported missing), while `` `plans/x.md` (moved after generation) `` resolves.
- Step 3c post-write checks (`skills/plan-to-implementation-procedure/quickref.md`) hold
  `detect_stale_references.py` and `check_workitem_structure.py` only; `check_workitem_traceability.py
  --plan-coverage` runs at Step 4 and reports coverage findings only, so `missing-source-file` first
  appears at the commit gate.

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
Decided 2026-12-23 (user): fix the checker side and add the generation-time check; the generator is
unchanged. `clean_path` unwraps the first backtick pair and returns the first token inside it, so a
trailing space or an annotation inside the backticks no longer breaks the value (the checker stays
read-only). `tools/check_workitem_traceability.py` gains a `--file PATH...` filter so the findings
of the generated document alone can be read, and Step 3c of `plan-to-implementation-procedure` runs
it next to `detect_stale_references.py` and `check_workitem_structure.py`.

## Target Files or Areas
- `tools/_workitem_fields.py` (`clean_path`)
- `tests/tools/test_workitem_fields.py`
- `tools/check_workitem_traceability.py` (`--file`)
- `tests/tools/test_check_workitem_traceability.py`
- `tools/TOOL_DESCRIPTIONS.md` (rows of the two changed tools)
- `skills/plan-to-implementation-procedure/quickref.md` and `workflow.md` (Step 3c post-write checks)

## Required Changes
- `clean_path` returns the same path for the exact, trailing-space, and annotated forms of one citation.
- `check_workitem_traceability.py --file PATH...` restricts the reported findings to the named
  documents (still read-only; exit codes unchanged).
- Step 3c lists `check_workitem_traceability.py --file {procedure_path}` among the post-write checks,
  in `workflow.md` and in the card `quickref.md`.

## Constraints
- The checker stays read-only (`tools/check_workitem_traceability.py` docstring:
  never writes, renames, moves, or deletes work items).
- Exit-status semantics of the checker's finding categories must not change;
  `missing-source-file` remains a gating category.

## Acceptance Criteria
- A citation with a trailing space or an annotation inside the backticks resolves to the exact path
  and produces no `missing-source-file` finding.
- `--file` reports only the named documents' findings and keeps the exit-code rule.
- Step 3c names the traceability check in `workflow.md` and `quickref.md`.
- Unit tests pin: exact path, trailing-space citation, annotated citation, and the `--file` filter.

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
- Complementary to `plans/20261223-072921_gov003_stale-line-citations.md` and
  `plans/20261223-072931_gov006_nc-line-number-validation.md`; no order required.
- Shares `tools/TOOL_DESCRIPTIONS.md` with the plans of wf002 and wf004 (different rows).

## Unresolved Questions
N/A: the fix side was decided on 2026-12-23 (checker side plus Step 3c); the annotation source is confirmed as the executing session by the `rg` command in Background.

## AI Implementation Instruction
Keep the checker read-only and change no finding category. Add one test per case above. Do not rewrite
archived documents; only verify them read-only. Net-zero byte edit for `workflow.md` if its size
equals its ceiling.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-092803
- **Related target files**: tools/check_workitem_traceability.py, tools/_workitem_fields.py, skills/plan-to-implementation-procedure/quickref.md, templates/implementation-procedure.md
