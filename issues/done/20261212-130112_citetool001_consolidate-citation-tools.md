# Consolidate the source-line citation tools

## Priority
Low

## Summary
Decide, tool by tool, which of the six tools that verify or repair `path:line` citations in Plans and procedures stay as separate commands, which merge into one, and which are retired, then give the survivors tests.

## Background
Verified against master at 7f6e7ee35 (labels per `skills/DESIGN.md`):
- `Explicit in code`: six tools handle line citations. `tools/check_plan_citations.py` prints the cited lines of a Plan (used at `plan-to-implementation-procedure` Step 3a). `tools/check_procedure_line_citations.py` confirms that each backticked identifier on a citing line appears inside the cited range and reports `drift` with the real line. `tools/verify_procedure_citations.py` prints each citation with the source line it resolves to and flags a missing symbol. `tools/locate_citation_candidates.py` imports `verify_procedure_citations` and prints candidate lines for each flagged citation. `tools/fix_procedure_line_citations.py` applies the findings of `check_procedure_line_citations.py` under the one-line-one-identifier rule. `tools/fix_citation_drift.py` (about 580 lines) renumbers citations after a rebase by mapping lines through diff hunks. `tools/_workitem_citation_check.py` is the shared library of the first.
- `Explicit in data` (rg over `tests/`, run on 2026-12-12): tests reference `check_plan_citations`, `check_procedure_line_citations`, and `_workitem_citation_check`; no test references `verify_procedure_citations`, `locate_citation_candidates`, `fix_procedure_line_citations`, or `fix_citation_drift` by name.
- `Explicit in data` (rg over `skills/`, `prompts/`, `rules/`): apart from `check_plan_citations`, none of the six is referenced by a skill or rule.
- `Explicit in docs`: `skills/DESIGN.md` "No source-code line numbers" prefers symbol-only citation, and `fix_procedure_line_citations.py` already rewrites toward that form, so the demand for line-number tooling depends on how many line citations new documents still contain.
- `Needs confirmation`: how much `verify_procedure_citations.py` and `check_procedure_line_citations.py` overlap in practice (the first reads a document glob or Plan and checks the symbol on the cited line; the second checks the symbol inside the cited range), and whether `_workitem_citation_check.py` and the first tool keep separate citation regular expressions.
- Related archived work: `issues/done/20261202-153145_pipeaudit001_skill-citation-integrity.md` and `issues/done/20261126-151438_wfeff003_plan-path-citations.md`.

## Problem
Six entry points answer variants of one question ("does this citation still say what the document claims"), four have no tests, and a reader must know the order verify, locate, fix to use them. The overlap is unmeasured, so tools may be duplicated or dead.

## Reason for Change
Untested repair tools that rewrite documents are a correctness risk when used after a rebase, and every extra entry point adds a `tools/TOOL_DESCRIPTIONS.md` row to keep in sync. Nothing is currently failing, so this is not time-sensitive.

## Implementation Intent
First produce the evidence (what each tool answers, where they overlap, when each last changed real documents), then decide per tool: keep, merge as a mode of the checker, or retire. Prefer merging read-only reporting (`verify`, `locate`) into `check_procedure_line_citations.py` as report options over a new command, and keep the two repair tools only if the evidence shows current use. Do not change the citation rules in `skills/DESIGN.md`.

## Target Files or Areas
- tools/check_plan_citations.py, tools/check_procedure_line_citations.py, tools/verify_procedure_citations.py, tools/locate_citation_candidates.py, tools/fix_procedure_line_citations.py, tools/fix_citation_drift.py, tools/_workitem_citation_check.py
- tests/tools/ (tests for the surviving tools)
- tools/TOOL_DESCRIPTIONS.md

## Required Changes
- Write the per-tool comparison (question answered, inputs, overlap, last use found in git history) as part of the change description.
- Apply the decision: merge, keep, or retire each tool, with `git mv` or deletion recorded per tool.
- Add tests for every surviving tool that has none, including a before and after check that a repair tool changes nothing in a document that has no findings.
- Update `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- A repair tool keeps its dry-run default and atomic write behavior.
- Retiring more than one file needs explicit user confirmation first (`AGENTS.md` Policy).
- `check_plan_citations.py` stays available at its documented skill step unless the skill is updated in a separate change.

## Acceptance Criteria
- Each of the six tools has a recorded disposition with evidence.
- Every surviving tool has at least one passing test, and retired tools have no remaining reference in the repository.
- A citation check run over the open Plans and procedures reports the same findings before and after the merge.
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Unit tests per surviving tool, including a document with a stale citation and a clean document.
- Comparison of findings before and after over the open work items.
- mypy over `tools`, ruff, bandit on changed files, and the gate runner.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows for merged or retired tools. No `docs/` change is expected.

## Out of Scope
- Changing the citation rules or the skills that state them.
- Rewriting existing line citations in Plans or procedures.
- Merging the citation checks into the procedure-check runner (owned by issues/20261212-130111_procchk001_unify-procedure-check-runners.md).

## Dependencies
- Related, no required order: issues/20261212-130111_procchk001_unify-procedure-check-runners.md (its runners call `check_procedure_line_citations.py`; keep its command line stable or tell that issue).
- Related, no required order: issues/20261212-130113_toolinv001_triage-unreferenced-tools.md (these tools are in its inventory; this issue decides their disposition).

## Unresolved Questions
- When was each repair tool last used on real documents? `不明`; git history may not show it because the documents change, not the tool.
- Do the two read-only reporters answer different questions in practice? `Needs confirmation`.

## AI Implementation Instruction
Gather the evidence first and stop for confirmation before retiring any tool. Keep the citation checker's command line stable. Do not edit skill files or `skills/DESIGN.md`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261212-130112
- **Related target files**: tools/check_plan_citations.py, tools/check_procedure_line_citations.py, tools/verify_procedure_citations.py, tools/locate_citation_candidates.py, tools/fix_procedure_line_citations.py, tools/fix_citation_drift.py, tools/_workitem_citation_check.py, tools/TOOL_DESCRIPTIONS.md
