# State how to wait for a background command

## Priority
Low

## Summary
Skills say when to start a long command in the background but not how to wait for it. Sessions poll with `sleep` and `cat`.

## Background
- `Operationally observed`, from a one-off scan of the Claude Code session transcripts of this host for 2026-12-20 to 2026-12-26 (approximate pattern counts, not reproducible from the repository): about 80 to 100 Bash calls contained `sleep`, about 140 minutes of call time in total. Part of that time is necessary waiting.
- `Explicit in code`: `rules/toolchain.md` section 6 and `skills/python-test-and-fix/workflow.md` say to start long runs in the background; neither says how to wait (`rg -n 'background|sleep|Monitor' rules skills`).

## Problem
A fixed sleep ends too early or too late, and each poll spends another call with the full context.

## Reason for Change
Not time-sensitive.

## Implementation Intent
Add one sentence next to the existing background guidance: wait for the completion notification, or use a condition-based wait, and do not poll with a fixed sleep.

## Target Files or Areas
- `rules/toolchain.md`

## Required Changes
- State how to wait for a background run.

## Constraints
- The wording must also fit a client that has no completion notification.

## Acceptance Criteria
- The guidance is stated once and the existing background rules are unchanged.

## Testing Expectations
Run `uv run python tools/run_validation_gates.py`, which covers the skill reference, skill size, and document checks for the changed files.

## Documentation Impact
No `docs/` change. The changed rule or skill text is the documentation.

## Out of Scope
- Changing the gate or test commands.

## Dependencies
N/A: none

## Unresolved Questions
- N/A: none

## AI Implementation Instruction
Keep the change to one or two sentences.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-160515
- **Related target files**: `rules/toolchain.md`
