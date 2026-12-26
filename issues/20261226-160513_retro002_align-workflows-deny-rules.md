# Align workflow commands with the permission deny rules

## Priority
Medium

## Summary
Some commands that sessions compose, and one command a skill prescribes, collide with the permission deny rules of the host. State which commands to use instead and decide how runtime logs are read.

## Background
- `Operationally observed`, from a one-off scan of the Claude Code session transcripts of this host for 2026-12-20 to 2026-12-26 (approximate pattern counts, not reproducible from the repository): about 14 Bash calls were answered with `Permission to use Bash with command ... has been denied`. A search of `build.log` and a `tail` of a coverage run log were also refused.
- `Needs confirmation`: the cause is inferred to be the deny rules for `.git/**`, `*.lock`, and `*.log` in the user settings, since the refused commands named those paths (for example `find` with a `.git` exclusion).
- `Explicit in code`: `skills/python-debug-root-cause/workflow.md` Phase 2 prescribes `tail` on `/opt/llm/logs/agent.log`.

## Problem
A refused call costs a retry, and the prescribed log reading may not be permitted at all.

## Reason for Change
Debugging depends on reading logs. A session that cannot tell a forbidden read from a badly formed command retries in other forms, which the deny rules are meant to prevent.

## Implementation Intent
The owner decides first whether runtime logs under `/opt/llm/logs/` may be read. Then the instructions state the permitted search commands and, if logs stay denied, the debug workflow says to ask the user. Never work around a deny rule.

## Target Files or Areas
- `rules/ai-execution.md`
- `skills/python-debug-root-cause/workflow.md`

## Required Changes
- Record the owner decision about reading runtime logs.
- State that repository search uses `rg` or `git ls-files`, which need no path argument for `.git`.
- Make the debug workflow match the decision.
- State that a refused call is reported and not retried through another tool.

## Constraints
- User settings are changed only by the user.
- No rename or copy of a file to escape a deny pattern.

## Acceptance Criteria
- The debug workflow prescribes no command that the decided permission set refuses.
- The search guidance is stated once.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py`, which covers the skill reference, skill size, and document checks for the changed files. Manually confirm on the host that each prescribed command is permitted.

## Documentation Impact
No `docs/` change. The changed rule or skill text is the documentation.

## Out of Scope
- Editing permission settings from the repository.

## Dependencies
N/A: none

## Unresolved Questions
- 不明: whether `Read(*.log)` also covers `/opt/llm/logs/`.
- 不明: whether the deny rules are meant to apply to runtime logs.

## AI Implementation Instruction
Do not test a deny rule by trying variants of a refused command. Stop and ask for the owner decision before editing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-160513
- **Related target files**: `rules/ai-execution.md`, `skills/python-debug-root-cause/workflow.md`
