# Measure the commit hooks and the full suite and correct the documented timings

## Priority
Low

## Summary
Every commit in the 2026-12-11 session exceeded the 120-second command limit and needed a background run, and the full suite took 529 s although `rules/toolchain.md` documents 165 s. Measure which hooks and tests dominate, record the numbers, and fix or document the slow parts.

## Background
- Most commits of the session (seven runs) needed background execution because the pre-commit hooks ran longer than 120 s; in the first timed-out run the output ended inside `Check work item Traceability links (active items only)` (Operationally observed; the slowest hook is not proven by that line, `不明`).
- The full run `pytest tests/ -n logical --cov=scripts ...` took 529.59 s on 2026-12-11 (19116 passed) while `rules/toolchain.md` section 7 states 165 s with `-n logical` on a 2-core host (Explicit in docs and Operationally observed; the host and test count differ, `不明`).
- The commit workflow already tells the executor to run `git commit` in the foreground with the longest timeout and to use background runs when that is exceeded (Explicit in docs).

## Problem
Slow hooks and an outdated timing note make every commit a multi-step operation and hide whether a regression in speed occurred.

## Reason for Change
A measured baseline is the precondition for any speed work and for keeping the documentation true.

## Implementation Intent
Record per-hook wall times (`pre-commit run --all-files --verbose` or per-hook timing) and the slowest tests (`pytest --durations`), report the top contributors, fix the clear wins, and update the timing statements to measured values with the host description.

## Target Files or Areas
- `.pre-commit-config.yaml`
- `rules/toolchain.md`

## Required Changes
- Measure hooks on a typical staged set and on the full tree; record the five slowest.
- Measure the full suite with `--durations=25` and record the slowest tests.
- Update `rules/toolchain.md` section 7 with the measured numbers and host.
- Open separate Issues for any slow hook or test that needs code changes.

## Constraints
- Do not drop or reorder a hook, or add `--no-verify`, to gain speed.
- Measurement only unless a fix is a one-line configuration change.
- `rules/toolchain.md` is a covered instruction file: check `tools/check_skill_size.py --headroom` before the edit.

## Acceptance Criteria
- The five slowest hooks and tests are recorded with wall times.
- The documented timings match the measurement and name the host.
- Any follow-up work is filed as separate Issues.

## Testing Expectations
Measurement commands with recorded output; `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` before and after.

## Documentation Impact
`rules/toolchain.md` section 7 timing statements.

## Out of Scope
- Speeding up individual tools or tests in this Issue.

## Dependencies
- N/A: none.

## Unresolved Questions
- Which hook is the slowest (`不明`; the first task of the Issue).

## AI Implementation Instruction
Measure first and report the numbers. Do not weaken any hook. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104229
- **Related target files**: `.pre-commit-config.yaml`, `rules/toolchain.md`
