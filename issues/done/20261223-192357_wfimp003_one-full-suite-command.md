# Name one full-suite command and one run order across toolchain.md and the skills

## Priority
Medium

## Summary
The full test suite is described with three or more different commands in `skills/code-implementation/`, and `rules/toolchain.md` section 6 lists six pytest commands without saying which to run when. State one command per purpose and one order.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). In `skills/code-implementation/workflow.md` the full suite is "full suite once (`--cov` only if `scripts/` Python changed)" (line 396), "the parallel command of `rules/toolchain.md` section 6" (line 412) and `run_validation_gates.py --full --only pytest,diff-cover` (line 426); `quickref.md` line 10 and `workflow-direct.md` line 47 say "the full suite ... then `uv run diff-cover`" (`Explicit in code`; `rg -n 'full suite|diff-cover' skills/code-implementation/`). `rules/toolchain.md` section 6 lists the targeted run, `select_cycle_tests.py`, the full suite, a boundary run, and the characterization and contract runs as one list, and section 7 runs the full suite again with `--cov` (`Explicit in code`). Line 131 of the same file starts "The added command is a cycle-time decision" and names no command (`Explicit in code`; `rg -n 'The added command' rules/toolchain.md`). `rules/toolchain.md` line 28 calls `run_validation_gates.py` the single entry point (`Explicit in code`).

## Problem
One reading runs the suite and then a separate `diff-cover`, or runs the section 6 suite and then the section 7 suite, which is two full runs. Another reading is one gate call. The AI cannot tell which is intended.

## Reason for Change
A full run is the most expensive command of a cycle. An ambiguous instruction can double it, and an AI can also pick a command that ignores the marker filter.

## Implementation Intent
Define the purposes in `rules/toolchain.md` once: per-step run (targeted or `select_cycle_tests.py`), once per run unit (`run_validation_gates.py --full --only pytest,diff-cover`), and optional local runs (boundary, characterization, contract). Make each skill cite that definition instead of restating a command.

## Target Files or Areas
- `rules/toolchain.md` sections 6 and 7
- `skills/code-implementation/workflow.md`, `quickref.md`, `workflow-direct.md`
- `skills/python-implementation/workflow.md` (the "unfiltered `uv run pytest -v`" comparison near line 350)

## Required Changes
- Rewrite section 6 as per-step, once-per-unit and optional groups, and merge section 7's suite command into the once-per-unit group.
- Replace or delete the dangling "The added command" sentence by naming `select_cycle_tests.py`.
- Replace the three code-implementation descriptions and the python-implementation comparison with one reference.

## Constraints
- The filter, `-n logical` and the coverage threshold stay as they are.
- The wording of `run_validation_gates.py` options must match its `--help`.

## Acceptance Criteria
- Every skill file that mentions the full suite names the same command or points to the same `rules/toolchain.md` heading.
- `rules/toolchain.md` has no sentence whose referent is missing (`rg -n 'The added command' rules/toolchain.md` returns nothing).
- No instruction can be read as two full runs in one cycle.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py` and `uv run python tools/check_skills_references.py`.

## Documentation Impact
`rules/toolchain.md` and three skill files state the command. `rules/tool-gates.md` is read to confirm that the gate options named there are current.

## Out of Scope
- Adding or removing a gate.
- Trimming historical measurements (see issues/20261223-192358_wfimp004_trim-always-loaded-rules.md).

## Dependencies
- issues/20261223-192358_wfimp004_trim-always-loaded-rules.md (same file, `rules/toolchain.md`): do this issue first or in the same batch to avoid conflicting edits.
- `issues/20261223-174402_wfeff003_pytest-addopts-verbose.md` changes `-v` in the same commands.

## Unresolved Questions
- None.

## AI Implementation Instruction
Do not change a command's behavior; only make the instruction single. Re-read `run_validation_gates.py --help` before writing any option.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: the three descriptions in `skills/code-implementation/workflow.md` and the dangling "The added command" sentence (`rules/toolchain.md` line 131; the referent is `select_cycle_tests.py`).
- Wider than written: `skills/python-debug-root-cause/workflow.md` lines 575 and 633 and `skills/python-implementation/workflow.md` line 350 give a serial wider suite without `-n logical` and without deselecting `repo_scan`.
- Found: `quickref.md` line 10 and `workflow-direct.md` line 47 write `uv run diff-cover` with no argument, which exits with `the following arguments are required: coverage_files`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192357
- **Related target files**: `rules/toolchain.md`, `skills/code-implementation/workflow.md`, `skills/code-implementation/quickref.md`, `skills/code-implementation/workflow-direct.md`, `skills/python-implementation/workflow.md`
