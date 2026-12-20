# git-commit-and-sync prints the whole pre-commit hook output on every commit

## Priority
Low

## Summary
`skills/git-commit-and-sync/workflow.md` Phase 6 runs `git commit` in the foreground and does not say how to read the hook output. The pre-commit run prints one line per hook, and for most commits about 27 lines are "Skipped" or "Passed". Each commit puts about 3 KB of this into the context. The outcome is one sentence in Phase 6 that limits what is read, without hiding a failure.

## Background
- Fact (2026-12-20, three commits whose output was shown in one session): each `git commit` returned about 27 hook lines (about 2.8 KB), of which most ended in "(no files to check)Skipped". Assumption: a failing hook is printed in the same list, in hook order.
- Fact: `.pre-commit-config.yaml` has no setting that hides skipped hooks (a search for verbose, fail_fast, and show-skipped options found none). Whether `pre-commit` itself offers such an option is unknown.
- Fact: Phase 6 of `skills/git-commit-and-sync/workflow.md` already says to run the commit in the foreground with the longest timeout, then verify with `git status --short` and `git rev-parse HEAD`, and, on a hook failure, to read the hook output.
- The same mistake is easy the other way: cutting the output with `tail` can hide the failing hook, which is printed in the middle of the list.

## Problem
Every commit of every session spends tokens on lines that carry no decision. A shorter output that still shows any non-passing hook would keep the information needed to act.

## Reason for Change
The skill is used in nearly every change cycle, so a small saving per commit adds up; the risk to avoid is a filter that drops a failure.

## Implementation Intent
Add a sentence to Phase 6: after the commit, read only the lines that are not "Passed" or "Skipped" and the final status; if the commit command fails, read the whole output. Give the filter as an exact command that keeps failure lines (for example, drop lines that end in `Skipped` or `Passed` and keep the rest), and state that the exit status of `git commit` decides success, not the filtered text.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow.md` (Phase 6)
- `skills/git-commit-and-sync/SKILL.md` only if its phase table needs the same note

## Required Changes
- Verify the proposed filter against a real hook failure (a scratch repository or a deliberately failing hook in a scratch clone; not the working repository).
- Add the sentence and the command to Phase 6.
- State that a non-zero exit status always means the whole output is read.

## Constraints
- The filter must run under the shell the skill already uses and must not change the exit status that the skill checks (use a form that keeps the exit status of `git commit`).
- Skill size baseline: the file is large; check `tools/check_skill_size.py --headroom` first.
- Must not suggest `--no-verify` or any way to skip hooks.

## Acceptance Criteria
- Phase 6 gives one filtered command and says when to read the whole output.
- The command, run on a scratch repository with a failing hook, still shows the failing hook name and the commit's non-zero status.
- Skill size and reference checks pass.

## Testing Expectations
- `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`; `uv run python tools/check_skills_references.py`.
- A manual run of the command in a scratch repository, for a passing commit and a failing hook.

## Documentation Impact
Yes: one paragraph in the skill. State the intent (less output), the boundary (failure is never hidden), and the exit status rule.

## Out of Scope
- Changing which hooks run, or their configuration.
- Output of other commands in the skill.

## Dependencies
N/A: none

## Unresolved Questions
- Does `pre-commit` have an option to hide skipped hooks? (Unknown; check its documentation for the installed version)

## AI Implementation Instruction
Test the filter on a failing hook before writing it into the skill. If a safe filter cannot be found, record that in the Plan and close the issue without a change.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-124946
- **Related target files**: `skills/git-commit-and-sync/workflow.md`
