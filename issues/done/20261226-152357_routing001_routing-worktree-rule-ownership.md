# Give the cycle-start worktree rule one owner without growing the universal default load

## Priority
Medium

## Summary
`routing.md` now carries a normative rule (a cycle that writes files takes its own worktree before the first write) whose full text is owned by `rules/workflow-lifecycle.md`. Decide where the one reachable pointer to that rule belongs, and make `routing.md` hold only the shortest form that still reaches every writing cycle, so the universal default load (`AGENTS.md` + `routing.md`) stops growing for content that is not a task-to-skill mapping.

## Background
- The universal default load is loaded before any skill is chosen (`AGENTS.md` Global Rule 2 and Context Loading Flow). It measured 189 lines when the `prompts/05_skills.md` run started and 193 on the current `master`. Commands: `wc -l AGENTS.md routing.md` (110 + 83), and `git show 97bd6fd77:routing.md | wc -l` (79 lines at that point). `AGENTS.md` did not change in between; the whole increase is in `routing.md`.
- Two commits grew `routing.md`:
  - `cc7f8b834` (`feat(git): take a claimed worktree at the start of every writing cycle`) added 3 lines: a paragraph in the "Always load alongside the skill" section saying a cycle that writes files first reads the "Session worktree and claim" section of `rules/workflow-lifecycle.md` and takes its worktree before the first write.
  - `b6514eb75` added 1 line: a task row for batch runs (`skills/batch-review`). That row is a task-to-skill mapping, which `routing.md` owns; it is not a problem and is not in scope here.
- The 3-line paragraph was added on purpose. `plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md` and its procedure `implementations/done/20261226-085708_02_routing.md.md` ("Point every writing cycle to the rule") state the reason: the worktree route was previously reached only at commit time, after files had already changed in the shared tree. The pointer must therefore reach every writing cycle, including cycles whose skill never loads `rules/workflow-lifecycle.md`.
- The canonical text already exists: `rules/workflow-lifecycle.md` has a section "Session worktree and claim" (found with `grep -n '^## ' rules/workflow-lifecycle.md`).
- Earlier work shows the same pressure and its precedent: `issues/done/20261219-180135_wfopt002_step0-load-scope.md` (narrow default loads, including `routing.md`) and `plans/done/20261223-194615_wfimp004_trim-always-loaded-rules.md` (rules loaded with every code change made at least 30 percent smaller).
- Ownership model in `prompts/05_skills.md` "Canonical Ownership Model": `routing.md` is the only canonical source for task-to-skill and source-to-document mappings; `AGENTS.md` holds repository-wide constraints every task needs; `rules/*.md` holds workflow rules loaded selectively. The paragraph is a constraint, not a mapping.

## Problem
- `routing.md` holds a normative constraint ("takes its worktree before the first write") rather than a mapping or a pointer, which blurs its ownership. The constraint is stated in `routing.md` and again in `rules/workflow-lifecycle.md`, so a later change to the rule can leave the two statements different. Evidence label: Documentation only (both are documents; no code enforces either text).
- Every future cycle-start rule has the same easy home (`routing.md`), so the universal default load can keep growing by a few lines per rule. Evidence label: Needs confirmation (only one such case exists so far; the trend is a risk, not an observed pattern).

## Reason for Change
The universal default load is paid by every task. The increase so far is small (4 lines, one of them a legitimate mapping row), so there is no urgency. The cost of deciding now is low, and the same question will come back at the next `prompts/05_skills.md` run, where this paragraph is a Step 1 candidate. Deciding the owner now also keeps the rule reachable by every writing cycle, which the completed worktree plan requires.

## Implementation Intent
- Keep the rule reachable by every writing cycle. Do not simply delete the paragraph: that would undo the purpose recorded in `plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md`.
- Keep the normative text in one place only: `rules/workflow-lifecycle.md`, section "Session worktree and claim", stays canonical. Every other mention becomes a short cross-reference in the format `See <file path>, section "<heading>".` and adds no new requirement.
- Choose where the single reachable pointer lives, using the `AGENTS.md` vs. `rules/*.md` boundary test of `prompts/05_skills.md` (universality, adoption, then size), and record which check decided it:
  - Option A: keep a one-line pointer in `routing.md`.
  - Option B: move the pointer to `AGENTS.md` as a global rule, because it applies to every writing cycle. This fixes ownership but does not shrink the universal load.
  - Option C: put the pointer in each writing skill's Step 0. This shrinks the universal load but adds a line to every skill's default load and can miss a skill.
- Prefer the option with the smallest total increase that still reaches every writing cycle, and report the universal default load before and after.

## Target Files or Areas
- `routing.md` (the paragraph in the "Always load alongside the skill" section)
- `rules/workflow-lifecycle.md` (section "Session worktree and claim", canonical text; no change expected)
- `AGENTS.md` (only if Option B is chosen)
- The `SKILL.md` or `workflow.md` of each writing skill (only if Option C is chosen)

## Required Changes
- Apply the boundary test and record the owner and the check that decided it.
- Reduce the `routing.md` paragraph to the shortest cross-reference, or move it, according to the decision.
- Keep exactly one statement of the normative text, in `rules/workflow-lifecycle.md`.
- Measure the universal default load (`AGENTS.md` + `routing.md`) and the default load of each skill the change touches, before and after, with `wc -l`.
- Run the reference and cycle checkers after the edit.

## Constraints
- The pointer must still reach a cycle that loads no skill file other than its own, including cycles run from `prompts/*.md`.
- Do not change the meaning of the worktree rule itself; that is owned by the completed plan `plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md`.
- Do not increase any skill's default load unless the increase is justified, per `prompts/05_skills.md` "Context Loader Pattern Validation".
- Do not add task-to-skill mappings to `AGENTS.md`.

## Acceptance Criteria
- The text of the worktree rule appears in one file; the other files cite it in the `See <file path>, section "<heading>".` format.
- The universal default load is not larger than its value on the current `master` (193 lines by `wc -l AGENTS.md routing.md`), or the increase is justified in the plan.
- The reference checker and the heading-cycle checker report no issues.
- A cycle that writes files still reaches the "Session worktree and claim" section from `routing.md` or from the document the decision names, and this is shown by a quoted line.
- The decision and the deciding boundary check are recorded in the plan or the commit message.

## Testing Expectations
- `uv run python tools/check_skills_references.py` reports no issues.
- `uv run python tools/check_skills_heading_cycles.py` reports no issues.
- `uv run python tools/check_skill_size.py` reports no new violation.
- `uv run python tools/run_validation_gates.py` reports no `Fail` for the changed files.
- Manual: `wc -l AGENTS.md routing.md` before and after, recorded.

## Documentation Impact
Documentation must be updated. The affected information is intent and boundaries: which file owns the cycle-start worktree rule and which file only points to it. No `docs/*.md` change is expected; the change is limited to instruction files (`routing.md`, `rules/*.md`, `AGENTS.md`, `skills/**`).

## Out of Scope
- The batch-run row added by `b6514eb75`. It is a task-to-skill mapping, which `routing.md` owns.
- The meaning, claim format, or branch naming of the worktree rule.
- Other non-mapping text in `routing.md` (for example the "Documentation row exception" and "Tools and pipeline layout" sections). Raise them in a separate issue if wanted.
- Any change under `scripts/`, `tests/`, or `docs/`.
- The deferred item of the previous `prompts/05_skills.md` run (the document-sync prompts).

## Dependencies
N/A: none. No open issue or plan overlaps; the sibling check (`uv run python tools/view_workitem.py list --dir all --since 20261126 --target routing.md`) found only completed work. The completed items `plans/done/20261226-075400_sesstree001_enforce-per-session-worktree.md` and `issues/done/20261219-180135_wfopt002_step0-load-scope.md` are context, not dependencies.

## Unresolved Questions
- 不明: which option (A, B, or C) fits best. This is the decision the plan must make with the boundary test.
- 不明: whether any writing cycle loads neither `routing.md` nor `AGENTS.md`. If one exists, the pointer must also be reachable from that entry point.
- Assumption: the 4-line increase is small enough that the work is a cleanup, not a defect. If the user treats the universal load as a hard budget, raise the priority.

## AI Implementation Instruction
- Change only the lines the decision names; do not rewrite `routing.md`, `AGENTS.md`, or any skill file wholesale.
- Do not weaken or reword the worktree rule; relocate or cite it only.
- Do not delete the pointer; reduce or move it.
- Measure line counts with `wc -l` before and after and report them.
- Stop and report any contradiction between `routing.md` and `rules/workflow-lifecycle.md` instead of resolving it by editing the rule.
- Do not implement out-of-scope items.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-152357
- **Related target files**: `routing.md`, `rules/workflow-lifecycle.md`, `AGENTS.md`, the `SKILL.md` or `workflow.md` of each writing skill (only if Option C is chosen)
