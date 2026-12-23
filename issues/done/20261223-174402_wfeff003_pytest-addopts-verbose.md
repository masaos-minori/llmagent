# Remove always-on -v from pytest addopts and use -q in the documented commands

## Priority
Low

## Summary
`pyproject.toml` sets `addopts = "-v --tb=short"`, so every pytest run prints one line per test. Drop `-v` from the defaults and make the documented AI-facing commands quiet.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). `pyproject.toml` `[tool.pytest.ini_options]` has `addopts = "-v --tb=short"` (`Explicit in code`). `rules/toolchain.md` already uses `-n logical` for the full suite and `-q` for the marker runs, but its targeted command uses `-v` (`rg -n 'pytest' rules/toolchain.md`).

## Problem
A passing run of thousands of tests produces thousands of output lines that an AI session reads, and `-v` in `addopts` cannot be turned off by a later `-q` (the two cancel one level only).

## Reason for Change
Test output costs tokens and reading time without adding information when the tests pass.

## Implementation Intent
Remove `-v` from `addopts`, keep `--tb=short`, and make the commands in `rules/toolchain.md` and the python-test-and-fix skill use `-q`. Keep `-v` documented as an option for debugging.

## Target Files or Areas
- `pyproject.toml`
- `rules/toolchain.md`
- `skills/python-test-and-fix/`

## Required Changes
- Change `addopts`.
- Update the documented commands that rely on `-v`.
- Check that no tool parses the verbose output (`rg -n 'PASSED|-v' tools/*.py`).

## Constraints
Tools that read pytest output (for example the failure summarizer and `compare_test_baseline`) must keep working.

## Acceptance Criteria
- `addopts` no longer contains `-v`.
- A full run prints a progress line and a summary, not one line per test.
- `uv run python tools/summarize_pytest_failures.py` and the baseline comparison still work on the new output (one run recorded for each).

## Testing Expectations
- `uv run pytest tests/tools -n logical` passes.
- `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
Update the command lines in `rules/toolchain.md` and the python-test-and-fix skill.

## Out of Scope
- Changing the marker selection or `-n` usage.

## Dependencies
N/A: none

## Unresolved Questions
Whether any CI job or script depends on per-test lines is unknown (check `.github/` and `tools/`).

## AI Implementation Instruction
Change defaults and documented commands only. Check every consumer of pytest output before removing `-v`.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `addopts` holds `-v`. `summarize_pytest_failures.py` reads the `FAILED`/`ERROR` summary lines and `compare_test_baseline.py` reads JUnit XML, so both keep working.
- Added: `skills/test-audit/workflow.md` documents a full run with `-v`, and a comment in `tools/check_ci_results.py` names the old `addopts`; both are in scope.
- Decided: CI keeps its explicit `-v`, and the debugging commands in `python-debug-root-cause` keep `-v`. Assertion diffs are shorter without `-v`; `-v` stays the documented way to see them in full.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174402
- **Related target files**: pyproject.toml, rules/toolchain.md, skills/python-test-and-fix/
