# Use the filtered and isolated test command in git-commit-and-sync post-sync validation

## Priority
High

## Summary
`skills/git-commit-and-sync/workflow.md` Phase 7 runs `uv run pytest tests/ -x -q` with no marker filter. Other skills state that an unfiltered run has side effects on this host. Replace it with the documented filtered command or delegate to the gate tool.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). The Phase 7 fallback reads "Run the whole suite only when no matching test file exists or the user asks" and shows `uv run pytest tests/ -x -q` (`Explicit in code`; `rg -n 'pytest tests/ -x -q' skills/git-commit-and-sync/workflow.md`, line 387). `skills/python-test-and-fix/SKILL.md` line 24 says that running the suite has real side effects on this host and defaults to `-m "not integration and not production_paths_allowed"`. `rules/toolchain.md` section 6 documents the filtered parallel command (`Explicit in code`). A related project note says the test isolation of production `/opt/llm` was implemented, so the practical effect of the unfiltered run today is `Needs confirmation`.

## Problem
Two instructions disagree on the same command. An AI that follows the git skill runs an unfiltered, serial, whole suite after a sync, which is both slower and outside the documented safe selection.

## Reason for Change
The command is the only place in the skills that tells the AI to run the suite without the documented filter, and the fallback is reached whenever a touched file has no mirror test.

## Implementation Intent
Make Phase 7 delegate test selection to the existing tools. The fallback names the filtered command of `rules/toolchain.md` section 6 (or `tools/select_cycle_tests.py`) instead of a literal unfiltered command.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow.md` (Phase 7, lines near 376-395)

## Required Changes
- Replace the literal command with the filtered, parallel command of `rules/toolchain.md` section 6, or with `select_cycle_tests.py`.
- Keep the rule that the whole suite runs only when no matching test exists or the user asks.

## Constraints
- Phase 7 keeps its non-blocking rule for an unrelated failure.

## Acceptance Criteria
- No command in `skills/git-commit-and-sync/` runs `pytest tests/` without the marker filter (`rg -n 'pytest tests/' skills/git-commit-and-sync/`).
- The Phase 7 text points to one canonical command.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The change is in `skills/git-commit-and-sync/workflow.md` only; no `docs/` change.

## Out of Scope
- Changing Phase 4 or the pre-commit step.
- Changing the isolation mechanism.

## Dependencies
- `issues/20261223-174402_wfeff003_pytest-addopts-verbose.md` also edits test commands in skills; no order required.

## Unresolved Questions
- Whether the unfiltered run can still reach `/opt/llm` after the isolation work: `Needs confirmation`; the fix does not depend on the answer.

## AI Implementation Instruction
Edit only the Phase 7 command block and the sentence around it. Do not reword other phases.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `skills/git-commit-and-sync/workflow.md` line 387 is the only unfiltered whole-suite command under `skills/` (`rg -n 'uv run pytest' skills`).
- The filtered command to cite is the parallel full-suite line of `rules/toolchain.md` section 6. An unfiltered run also collects `integration`, `production_paths_allowed` and `repo_scan` tests; the second group is exempt from the `/opt/llm` guard.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192356
- **Related target files**: `skills/git-commit-and-sync/workflow.md`
