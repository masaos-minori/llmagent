---
name: code-implementation
description: |
  Use this skill PROACTIVELY when converting an approved file-level implementation
  procedure document (`implementations/*.md`) into actual code changes, tests, and
  documentation updates. Covers: implementing the procedure, running lint/type/
  security validation, running targeted and full test suites, updating `docs/*.md`
  only where `docs/00_index.md`'s task-scope mapping applies, and moving the
  processed procedure document to `implementations/done/` once validated.
  Use when the task is to execute an already-written implementation procedure into
  the actual codebase — not to design, plan, or write the procedure itself.
  A direct-route Plan (`**Implementation route**: direct`) is accepted as input
  through `workflow-direct.md`.
---

# Code Implementation Skill

## Purpose

Turn an approved file-level implementation procedure document into real code changes,
tests, and (where the routing table calls for it) documentation updates. Final phase
of the issue → plan → implementation-procedure → code pipeline. Unlike the two
upstream phases, this phase legitimately modifies source code and `docs/*.md`.

## Loading order

Load `quickref.md` first: it lists the ordered commands, stop conditions, and prohibitions of Steps 0 to 7 on one page. Then load a `workflow.md` Step only when it is reached, with `uv run python tools/view_md_sections.py skills/code-implementation/workflow.md --section "## Step N: {title}"` (the exact heading of the Step). A `workflow-edge.md` section is read the same way (`rules/skill-runtime.md` Pipeline skill loading order). `workflow.md` wins over the card on any difference.
See `templates/implementation-procedure.md` for the input document's structure.

A Frozen Plan with `**Implementation route**: direct` (`skills/issue-to-plan/workflow-edge.md` "Direct route") has no procedure document: read `skills/code-implementation/workflow-direct.md` instead of `workflow.md`.

## Core Execution Rules

- Code and docs are in scope, unlike the two upstream phases (`workflow.md` Allowed file
  operations gives the boundary). The rules of each Step live in `workflow.md` only.
- The procedure's `Validation plan`, `Completion criteria`, `Rollback considerations`, and
  `Out of Scope` sections are binding inputs to Steps 3-7, not background.
- Out-of-scope paths: see `rules/skill-runtime.md` Out-of-scope paths.

## Output format

Output is code changes, test changes, and (conditionally) `docs/*.md` edits, not a
single generated document. See `workflow.md` Final Report for the chat-reporting
structure (one-line traceability summary, Execution Status, Blocker Log, Work Items
Created).

## Composes with
- `python-implementation` — Step 3's implementation guidance
- `python-lint-typecheck` — Step 3's validation guidance
- `python-test-and-fix` — Step 4's testing guidance
- `python-debug-root-cause` — Step 4, only when a failure's cause is not immediately obvious
- `python-documentation` — Step 5, only when at least one changed file has a matching `docs/00_index.md` task-scope row
- `git-commit-and-sync` — run after the cycle(s) to commit the changes together with the staged archival rename; this skill never commits the code itself
- `deploy` — only on the user's request, after the change is pushed, when `scripts/` files were added, removed, or renamed

## Called by
- `plan-to-implementation-procedure` — as the next pipeline phase, once implementation procedure documents exist under `implementations/`

## Improvement feedback

After running, if a Step needed clarification or a documentation-mapping edge case was
missed, update `workflow.md` (a missing Final Report field goes in `workflow.md` Final Report, not here).
