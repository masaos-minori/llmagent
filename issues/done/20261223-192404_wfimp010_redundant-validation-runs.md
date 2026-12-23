# Remove redundant validation commands from three skills

## Priority
Low

## Summary
`python-implementation` Phase 9 lists the individual tools and then the gate tool, `git-commit-and-sync` runs the gates and then the pre-commit hooks, and `python-lint-typecheck` Step 9 repeats a serial tox run. State one path and keep the individual tools for diagnosis only.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `skills/python-implementation/workflow.md` Phase 9 (lines near 336-350) runs `ruff`, `mypy`, `lint-imports`, `pytest`, `run_validation_gates.py`, `check_compat_shims.py` and `pre-commit run --files` in order (`Explicit in code`), while `rules/toolchain.md` line 28 calls `run_validation_gates.py` the single entry point (`Explicit in code`). Whether the gates already cover ruff, mypy and lint-imports for the changed files is `Needs confirmation` (see `tools/_validation_gate_defs.py`). `skills/python-lint-typecheck/workflow.md` Step 9 (line 269) runs `tox -e lint`, `-e typecheck` and `-e tests` serially (`Explicit in code`). `skills/git-commit-and-sync/workflow.md` Phase 4 runs the gates and the Phase 6 commit then triggers the pre-commit hooks, which share checkers with the gates (`Needs confirmation`).

## Problem
The same checkers run two or three times per task, each pass costing seconds to minutes (for example `rules/toolchain.md` records mypy at about 20 s per hook trigger).

## Reason for Change
Repeated runs add time to every task, and a list of seven commands can be read as "run all seven".

## Implementation Intent
First compare the gate definitions with the individual commands to confirm what is covered. Then change Phase 9 to "targeted tests, then `run_validation_gates.py`; run individual tools only to diagnose a failure", mark the tox run "only when the user asks", and state in the git skill whether the hooks run again after the gates.

## Target Files or Areas
- `skills/python-implementation/workflow.md` (Phase 9)
- `skills/python-lint-typecheck/workflow.md` (Step 9)
- `skills/git-commit-and-sync/workflow.md` (Phases 4 and 6)
- `tools/_validation_gate_defs.py` (read only)

## Required Changes
- Produce a table of which command each gate covers and which individual commands are redundant, with the evidence (`rg` output or the gate definitions).
- Edit the three skills to the single path.

## Constraints
- A check that no gate covers (for example `check_compat_shims.py` if uncovered) stays in the list.
- The commit-time hooks are not disabled.

## Acceptance Criteria
- The coverage table exists in the commit message or the PR description.
- No skill lists a command that a gate it also lists already runs on the same files, unless marked for diagnosis.

## Testing Expectations
Not required: documentation-only change. Run `uv run python tools/run_validation_gates.py`.

## Documentation Impact
The three skill files only.

## Out of Scope
- Changing the gate set or the hooks.
- The gate speed (`wfeff006`).

## Dependencies
- issues/20261223-192357_wfimp003_one-full-suite-command.md rewrites the full-suite wording in `skills/python-implementation/workflow.md`; do it first.
- `issues/20261223-174405_wfeff006_changed-file-gate-modes.md` concerns gate speed; independent.

## Unresolved Questions
- What the gates cover for the changed files: `Needs confirmation`; settled by the first Required Change.

## AI Implementation Instruction
Establish the coverage from the gate definitions before editing any skill. If a command is not covered by a gate, keep it.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Correction: fast mode, the default, runs no `mypy`, `lint-imports` or `pytest` gate. Replacing the Phase 9 list with "targeted tests, then the gate tool" would drop the type and import checks.
- Redundant in Phase 9: `ruff` (fast gate and commit hook), `check_compat_shims.py` (fast gate with no path pattern, and a hook), and the explicit `mypy` command when `pre-commit run --files` follows (the `mypy` hook runs). `lint-imports` has no fast gate and no hook and must stay.
- `python-lint-typecheck` Step 9: the `tox` line is offered as an alternative runner; marking it "only when the user asks" is sufficient.
- `git-commit-and-sync`: the hooks run by themselves at commit and cannot be listed away; only a sentence stating the overlap is possible.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192404
- **Related target files**: `skills/python-implementation/workflow.md`, `skills/python-lint-typecheck/workflow.md`, `skills/git-commit-and-sync/workflow.md`
