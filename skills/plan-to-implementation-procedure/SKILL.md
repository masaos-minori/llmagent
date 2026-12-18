---
name: plan-to-implementation-procedure
description: |
  Use this skill PROACTIVELY when converting an approved work plan (`plans/*.md`)
  into file-level implementation procedure documents (`implementations/*.md`), one
  per row of the Plan's frozen `Implementation Target Files` table. Covers: matching
  target file rows against existing implementation procedures to avoid duplicate
  work, applying narrow `python-design` guidance to a few fields, generating a
  sortable, collision-safe output filename, and moving the processed plan to
  `plans/done/` once validated.
  Use when breaking an approved plan into concrete, file-level implementation and
  test procedures — not to design architecture, and not to implement anything.
---

# Plan To Implementation Procedure Skill

## Purpose

Turn an approved work plan into file-level implementation procedure documents, one per
target file in the plan's `Implementation Target Files` section (`templates/plan.md`),
the canonical, frozen source of implementation scope.
Document-only — see `rules/skill-runtime.md` Analysis-only phase constraint. The only writes
are implementation procedure documents in `implementations/` and the move of the
processed plan file to `plans/done/`. This skill MUST NOT modify source code files or
`docs/*.md`.

---

## Phase overview

| Step | Name | Goal / AI Action |
|---|---|---|
| 0 | Load required instructions | Read routing, rules, templates, and this skill before starting. |
| 1 | Identify the target plan file(s) | Confirm every specified `plans/{filename}.md` path exists before starting any processing. |
| 2 | Read the target plan file | Check structure and `Frozen`, check the Plan-level start conditions, revalidate the frozen inventory, then read the Plan's orientation sections, not the whole file. |
| 3 | Create implementation procedure documents | For each row in the Plan's `Implementation Target Files` table, check whether it is already implemented; if not, generate a new document per `templates/implementation-procedure.md`. |
| 4 | Move the completed plan file | Update the Plan's Execution Status and `Work Items Created`, then `git mv` only once Step 3 passes. |

See `workflow.md` for the detailed per-step procedure and multi-file processing rules.

---

## Core Execution Rules

- **One target file = one procedure document**: each cycle generates at most one
  document per `Implementation Target Files` row; a document MUST NOT contain
  modification instructions for more than one file. For a `Partially implemented` row,
  the existing document that already covers part of the row and the one remainder
  document this cycle generates together cover the row.
  Exception, for test files only: a test file that is a companion of a code row's document
  is covered by that document and gets none of its own. A test file is a companion only when
  all of the following hold: (1) it is a row of this Plan's `Implementation Target Files`
  table and lies under `tests/`; (2) exactly one other row names it in its `Related Tests`
  cell; (3) it needs no design decision of its own; (4) the document's `Related target
  files` lists the target first, then each companion. The document records each companion in
  its `### Companion test files` section (defined in `templates/implementation-procedure.md`).
  A companion MUST NOT also be the target or a companion of another document. The rule is
  unchanged for source files, docs, config, and any test file that fails a condition.
- Every other rule (duplicate-work check, naming, frozen-inventory revalidation, new target discovery, the move) lives in `workflow.md` only.
- Out-of-scope paths: see `rules/skill-runtime.md` Out-of-scope paths.
- Output language: see `rules/skill-runtime.md` §Output language.

---

## Output format

Generate `implementations/{timestamp}_{seq}_{target_file_slug}.md` (naming: `workflow.md`
Workflow position) using the exact Markdown structure defined in
`templates/implementation-procedure.md`. MUST NOT omit any section. Sorting filenames by
`seq` reproduces the plan's implementation order — see `workflow.md` Step 3.

---

## Composes with
- `python-design` — for the "Design decisions" / "Alternatives considered" /
  "Compatibility considerations" / "Security considerations" / "Rollback
  considerations" fields (a few relevant bullets only, not a full invocation)
- `code-implementation` — executes the generated implementation procedure documents,
  applying `python-implementation`'s guidance

## Called by
- `issue-to-plan` — as the next pipeline phase once a Plan is approved

---

## Improvement feedback

A consistently missing or unclear document field: update
`templates/implementation-procedure.md` (the canonical output format), not this file. A Step needing clarification or a
false positive/negative duplicate-work check: update `workflow.md`.
