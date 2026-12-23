---
name: issue-to-plan
description: |
  Use this skill PROACTIVELY when converting a raw, unformatted issue
  (`issues/*.md`) directly into a concrete Python implementation plan
  (`plans/*.md`), with no standalone requirement document in between.
  Covers: verifying the issue's claims against current source, deciding
  whether the issue is already resolved or too vague to act on, task-size
  classification (Path A/B), architecture/dependency/historical analysis,
  operational dependency inspection, validation quality analysis, and
  uncertainty tracking.
  Use when the task needs scope definition, affected files, implementation
  steps, test strategy, risks, assumptions, unknowns, or execution
  sequencing before coding — starting directly from a raw issue.
---

# Issue To Plan Skill

## Purpose

Turn a raw issue directly into a concrete, reviewable implementation plan: verify the
issue's claims against current source, then ground the plan in architecture analysis and
historical data. No standalone requirement document is produced; evidence verification
and planning happen in one continuous cycle. Document-only — see `rules/skill-runtime.md`
Analysis-only phase constraint; this skill's only writes are the plan document in
`plans/`, optional `issues/{timestamp}_unknowns.md` / `issues/{timestamp}_risks.md`
files, and moving the processed issue file to `issues/done/`. It MUST NOT modify source
code files or `docs/*.md`.

Issue filenames follow `{timestamp}_{id}_{slug}.md` (defined in `skills/issue-creator`
Issue Filename Generation). Duplicate-Plan detection (`workflow.md` Step 1b) is
content-based — it matches the Issue's path in a Plan's Traceability — and does not parse
the filename.

---

## Loading order

Load `quickref.md` first: it lists the ordered commands, stop conditions, and prohibitions of Steps 0 to 10 on one page. Then load a `workflow.md` Step only when it is reached, with `uv run python tools/view_md_sections.py skills/issue-to-plan/workflow.md --section "## Step N: {title}"` (the exact heading of the Step). A `workflow-edge.md` section is read the same way (`rules/skill-runtime.md` Pipeline skill loading order). `workflow.md` wins over the card on any difference.
See `workflow-path-b.md` for the Path B-only toolchain and analysis (load it at Step 5, only when
Step 3 determined Path B).

---

## Routing (AI Task Size Assessment)

Before any analysis step, execute **Step 3's classification** (this skill's task-size
assessment). Assess the current Issue
against the following criteria to determine the execution path.

The classification is provisional until Step 5: decide it from the Issue's
`Target Files or Areas` and Step 2's verification, count every file that would need
modification (source, test, configuration, schema, deployment, and documentation files
each count), and when unsure whether an
interface is public/runtime-facing, classify Path B. If inspection or Step 5 reveals
a Path B criterion, reclassify to Path B, record the change, and load `workflow-path-b.md`
before continuing.

### [Path A] Small Task
**Criteria (MUST satisfy ALL):**
- [ ] Affects ≤ 3 files
- [ ] No public or runtime-facing interface changes
- [ ] No database schema changes

A Plan classified Path A whose `Implementation Target Files` has more than 3 rows is
reclassified to Path B or split into separate Issues before it is frozen.

**Execution Path:**
Perform Step 3's direct-verification inspection only (no architecture/dependency/
historical/operational analysis) → record the validation quality baseline in
Step 5 (the `diff-cover` number) → Steps 6-10 run unconditionally.

A Path A Plan with no open design decision may choose the opt-in `direct` implementation route
(no procedure document): read the "Direct route" section of `workflow-edge.md`.

### [Path B] Large Task
**Criteria (Satisfies ANY):**
- [ ] Affects > 3 files
- [ ] Creates a new module or package
- [ ] Changes a public/runtime interface
- [ ] Modifies or adds a database schema

**Execution Path:**
Load `workflow-path-b.md` at Step 5 (not eagerly in Step 0 — only once Step 3 determines
Path B) and perform its full analysis (architecture, dependency graphing, historical
analysis, operational dependency inspection), then `workflow.md` Step 5's validation
quality analysis. MUST NOT skip any analysis.

> Tool Availability Guard: applies to `pydeps` and any other tool
> used in `workflow.md` / `workflow-path-b.md` — see `rules/skill-runtime.md` Tool availability
> guard.

---

## Core Execution Rules

- **Incrementalism**: Design implementation steps in small, reviewable increments; reuse
  this skill's Path A ≤3-file threshold (see Routing above) as the size bound per step,
  where applicable. Each step MUST leave the codebase in a testable state.
- The rules of each Step (claim verification, unknowns, the frozen scope, the move) live in `workflow.md` only.
- Out-of-scope paths: see `rules/skill-runtime.md` Out-of-scope paths.
- Output language: see `rules/skill-runtime.md` §Output language.

---

## Output format

Generate `plans/{timestamp}_{id}_{slug}.md` (e.g. `plans/20260702-120000_eventbus001_dlq-requeue-transactional.md`
for the Issue `issues/20260701-090000_eventbus001_dlq-requeue-transactional.md`) using the
exact Markdown structure defined in `templates/plan.md`. Every `##` heading MUST be present; a Path A
Plan MAY collapse the sections that `templates/plan.md` lists as collapsible to `N/A: {short reason}`
under the condition in `workflow.md` Step 4. The
plan file is the working document: update it as scope changes. MUST NOT implement
directly from it; the next pipeline phase is `plan-to-implementation-procedure`, which
produces the file-level procedure documents `code-implementation` executes (see Composes with).

## Composes with
- `plan-to-implementation-procedure` — the next pipeline phase once the plan is approved; converts it into file-level implementation procedure documents
- `code-implementation` — executes the resulting implementation procedure documents, applying `python-implementation`'s guidance
- `python-design` — Path B only, narrowly (`workflow.md` Step 5 "Design decisions"), when the Issue leaves a design choice open
- `python-refactoring` — if the plan involves structural module changes
- `mcp-server-add` — if the plan includes adding a new MCP server

## Improvement feedback

After running this skill: a tool not installed or a step with no useful
evidence: update `workflow.md` with the lightweight alternative and the "if installed"
guard. A missing Plan field the user consistently requested: `templates/plan.md` (not here). A consistently missing or ambiguous Issue input field:
`templates/issue.md` (shared with `skills/issue-creator`), not this skill's files. A Step needing clarification:
`workflow.md`.
