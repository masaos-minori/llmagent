# Batch Review — Workflow

## Input

The target list the user names: review areas, files, or `issues/`/`plans/`/`implementations/`
paths, inline or in a `memo*.md` file. Read a memo file by its absolute path in the main tree.
The list may start at any stage; earlier stages are then skipped for those items.

## Stages

One round runs these stages in order. Each stage follows the cited skill in full.

| Stage | Skill | Batch |
|---|---|---|
| 1 Review | `skills/python-code-review/SKILL.md` | one review area |
| 2 File Issues | `skills/issue-creator/SKILL.md` | the findings of one area |
| 3 Plan | `skills/issue-to-plan/SKILL.md` | the Issues of the round |
| 4 Procedures | `skills/plan-to-implementation-procedure/SKILL.md` | the Plans that do not take the direct route |
| 5 Implement | `skills/code-implementation/SKILL.md` | one Plan |
| 6 Publish | `skills/git-commit-and-sync/SKILL.md` | the finished Plans |

The session claim of `rules/workflow-lifecycle.md` "Session worktree and claim" covers the whole run.

## Progress file

`memo_batch_progress.md` in the main tree (ignored by git through `memo*.md`). Update it after
each batch. It holds:

- the round number and the current stage;
- `Done`: finished items, one per line, with their output path;
- `Remaining`: items not finished, one per line, with the blocker if any;
- the Issues filed in this round, with their priority.

A later session resumes from `Remaining`. If the file names another target list than the one
given, ask before replacing it.

## Report

After each batch, report the stage, the finished items, the remaining count, and each blocker. A
blocked item stays in `Remaining`; continue with items that do not depend on it.

## Stop rule

At the end of a round, count the Issues the round filed by their `## Priority`:

- none is `High` (including no Issue at all): stop. Report the counts per priority and the
  Issues left open.
- at least one is `High`: finish the round's items, then start the next round.

A run over a list that starts after stage 2 files no Issue, so it ends when `Remaining` is empty
or only holds blocked items.
