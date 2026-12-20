# Give the local full-suite run one canonical command, with its output handling and measured size

## Priority
Medium

## Summary
The local full-suite run is written in three places with two different test selections, and one of them is verbose and has no instruction for handling its output. A second place still says the suite size was not measured. The outcome is one canonical command in `rules/toolchain.md`, with how to read its result, and the other places pointing to it.

## Background
- Review of 2026-12-20 on token use and ambiguous instructions (items taken from `memo-issue.md`).
- Fact: the local full-suite run appears as:
  - `rules/toolchain.md:121`: `pytest -n logical -m "not repo_scan" -v`, commented "full suite (parallel)".
  - `rules/toolchain.md:161` (section 7, the coverage command): `-m "not integration and not production_paths_allowed and not repo_scan"` with `--cov`.
  - `skills/python-test-and-fix/workflow.md:302`: the same filter as `:161`, without coverage, followed by "Run it in the background with the output redirected to a file in a temporary directory outside the repository, and read only the summary line and the `FAIL`/`ERROR` lines."
- Fact: `rules/toolchain.md:168` is a different thing: it describes what CI runs (`-v -n logical --cov ...` over all tests) and says why the local filter differs. It is not a local instruction and is not part of this issue.
- Measured on 2026-12-20 (8 logical CPUs): the filtered selection collects 20156 of 20308 tests; wall time 179 s; summed test time 897 s. The 114 tests excluded by the integration and `production_paths_allowed` parts of the filter start real subprocesses or opt out of the production-path guard (marker text in `pyproject.toml:154` and `tests/conftest.py:331`).
- Fact: one verbose line per test is about 111 bytes under `-n 2 -v` (27 lines, 2996 bytes). The unfiltered output of the 20156-test run would be about 2.2 MB; the `-q` run redirected to a file was 33 KB (399 lines). The 2.2 MB figure is an extrapolation, not a measured full run.

## Problem
1. Two local selections for "the full suite": the one at `rules/toolchain.md:121` also runs the 114 integration and production-path tests that the other two exclude. Which is intended is unknown; an executor that follows the first line gets a different set of tests than the baseline comparison tools expect (`tools/select_cycle_tests.py` uses the filtered selection, line 152; whether `tools/compare_test_baseline.py` assumes the same selection is unknown).
2. The command at `rules/toolchain.md:121` is verbose and has no output handling. Only the skill carries the redirect instruction, so an executor that reads only the rule puts the whole stream into its context.
3. `skills/python-test-and-fix/workflow.md:303` says the size "was not measured when this was written". `rules/toolchain.md:168` already gives a time (about 260 s filtered on a 4-thread host) and the suite has been measured above.

## Reason for Change
Ambiguity here costs either a different test set or a very large output in the context window, and the fix is a small wording change.

## Implementation Intent
Keep one local full-suite command (the filtered selection that the tools use) in `rules/toolchain.md` section 6 with a short "how to run and read it" sentence (redirect to a file outside the repository, read the summary and the failure lines). Let `skills/python-test-and-fix/workflow.md` refer to it instead of repeating the selection. Replace the "not measured" sentence with the measured figures and the host dependence.

## Target Files or Areas
- `rules/toolchain.md` (section 6, line 121 and its surrounding note)
- `skills/python-test-and-fix/workflow.md` (lines 302 to 304)
- Unknown: other files that quote the local full-suite command; search `skills/`, `rules/`, `prompts/`, `templates/`, `docs/` before editing.

## Required Changes
- Decide, with the maintainer if the choice is not obvious, whether the local "full suite" includes the integration tests. Record the decision in the Plan.
- Make section 6 state the single command and the output handling; remove `-v` from it.
- Replace the second spelling in the skill with a reference.
- Replace the "size was not measured" sentence with the measured numbers (tests collected, wall time and host, summed time) and say they depend on the host.
- Keep the CI description at `rules/toolchain.md:168` unchanged.

## Constraints
- Skill and rule size ceilings (`tools/check_skill_size.py --headroom`): record size and headroom for both files before editing; the net text must not grow past the baseline row.
- The reference checks (`tools/check_skills_references.py`) must pass.
- Do not change the pytest options in `pyproject.toml` in this issue.

## Acceptance Criteria
- A search for the local full-suite command finds one command and references to it.
- The command's selection equals the selection `tools/select_cycle_tests.py` uses.
- The output handling sentence is next to the command.
- The "not measured" sentence is gone and the numbers are stated with their date and host.

## Testing Expectations
- `uv run python tools/check_skill_size.py --headroom rules/toolchain.md skills/python-test-and-fix/workflow.md`
- `uv run python tools/check_skills_references.py`, `uv run python tools/run_validation_gates.py`

## Documentation Impact
Yes: the two instruction files above. State the intent (one selection for local full runs), the boundary (CI runs everything), and the output rule.

## Out of Scope
- Changing which tests are marked integration or `production_paths_allowed`.
- Changing `addopts` or xdist options.
- Test speed-ups (issues `testdur001` and `testwait001`).

## Dependencies
- Related: `issues/20261220-121037_testdur001_serial-test-duration-measurement.md` (it edits the same table in `rules/toolchain.md`; check for overlap at planning time).

## Unresolved Questions
- Is the inclusion of the integration and production-path tests at `rules/toolchain.md:121` intended? (Unknown)
- Is a runtime of about 15 minutes of summed test time a figure worth recording, or only the wall time? (Unknown)

## AI Implementation Instruction
Search for every spelling of the command before editing. Do not weaken the repo_scan note. Verify the measured numbers again on the day of the edit.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261220-124946
- **Related target files**: `rules/toolchain.md`, `skills/python-test-and-fix/workflow.md`
