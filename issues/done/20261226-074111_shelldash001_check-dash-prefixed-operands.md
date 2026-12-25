# Check dash-prefixed operands after -- before shell_run auto-approval

## Priority
Medium

## Summary
`cat` and `ls` operands that start with `-` and follow `--` are not path-checked, so such a call is auto-approved while it reads outside `allowed_root`.

## Background
Commit `cdb033c32` resolves path candidates against the request `cwd`; the candidate extraction itself did not change.

## Problem
`_iter_path_candidates()` skips every token that starts with `-`. After `--`, `cat` and `ls` treat such a token as a file name. With a symlink `ws/-link` pointing outside `allowed_root`, `_shell_run_risk()` returns `none` for `["cat","--","-link"]` (the same target written as `../outside.txt` returns `high`), and `cat` prints the outside file. `_is_allowed_flag()` also accepts `--` because `cat` and `ls` accept every flag.

Verification (2026-12-26): Confirmed. The fix must add to the existing extraction, not replace it: `--` may be a flag value (`grep -e --`).

## Reason for Change
Auto-approval must not read a path that was never checked. The precondition is a dash-prefixed symlink or directory inside the workspace, which checked-out repository content can supply.

## Implementation Intent
Treat every token after the first `--` as a path candidate.

## Target Files or Areas
- `scripts/agent/tool_policy.py`
- `tests/agent/test_tool_policy.py`

## Required Changes
- In `_iter_path_candidates()`, add all tokens after the first `--` as candidates.

## Constraints
Fail closed; keep the current decision for commands without `--`.

## Acceptance Criteria
- `["cat","--","-link"]` with an outside symlink is `high`.
- `["cat","--","file"]` inside `allowed_root` keeps its current decision.

## Testing Expectations
Unit tests for both acceptance cases; `uv run pytest tests/agent/test_tool_policy.py`.

## Documentation Impact
None expected: the documented rule already says that every path candidate is checked.

## Out of Scope
The shape rules for other executables.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Reproduce the behavior with a failing test first, then make the smallest change in the listed files. Do not refactor unrelated code.

## Traceability
- **Workflow phase**: N/A: adversarial review of fix commits
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074111
- **Related target files**: `scripts/agent/tool_policy.py`
