# Stop select_cycle_tests.py from escalating to the full suite for work-item documents

## Priority
Medium

## Summary
`tools/select_cycle_tests.py` treats every `.md` path as a blind input and escalates to the filtered full suite. A cycle always changes its own `implementations/*.md`, so the "targeted" run of the code-implementation Step 4 is likely a full run. Exclude the work-item directories from the blind-input set.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). `BLIND_SUFFIXES` contains `.md`, and `classify_path` returns the blind-input rule for any path with a suffix in that set (`Explicit in code`, `tools/select_cycle_tests.py`, `BLIND_SUFFIXES`, `classify_path`). `skills/code-implementation/workflow-edge.md` line 138 maps a blind-input path to the filtered full suite (`Explicit in code`; `rg -n 'blind-input set' skills/code-implementation/workflow-edge.md`). The tool also lists untracked files (`git ls-files --others --exclude-standard`, `tools/select_cycle_tests.py` line 220), so a procedure document that is new or modified is in the change set (`Explicit in code`). `skills/code-implementation/workflow.md` Step 3 writes Execution Status into the procedure document during the cycle (`Explicit in code`). That a real cycle therefore always escalates was derived from the code and was not measured (`Needs confirmation`).

## Problem
If the derivation holds, the targeted run of Step 4 is a full filtered run, and the once-per-unit full run runs it again. Test time per cycle roughly doubles. A work-item document is not read by any test at runtime, so the escalation buys no safety.

## Reason for Change
Test execution is the longest step of every implementation cycle, and the cost is paid by every cycle of every plan.

## Implementation Intent
Keep the blind-input set for files tests really read at runtime. Treat `issues/`, `plans/`, `implementations/` and their `done/` subdirectories as paths that need no test, and keep the escalation for every other `.md` file. First reproduce the escalation with a procedure document in the change set and record it, so the effect is measured before and after.

## Target Files or Areas
- `tools/select_cycle_tests.py`
- `tests/tools/` tests of `select_cycle_tests.py`
- `skills/code-implementation/workflow-edge.md` (Cycle scope escalation table)
- `rules/toolchain.md` section 6 (the paragraph that names the escalation)

## Required Changes
- Reproduce: run the tool with only a modified `implementations/*.md` in the change set and record the chosen scope and reason.
- Classify the work-item directories as not requiring tests (a rule name of its own), so a change set holding only such paths selects nothing to run, and a mixed change set follows the other paths.
- Check that the empty-selection guard still never counts an empty run as a pass.
- Update the escalation table and its tests.

## Constraints
- A `.md` file that a test reads at runtime (for example under `docs/`, `skills/`, `rules/`, `templates/`) stays in the blind-input set.
- The marker filter of the delegated run is unchanged.

## Acceptance Criteria
- A change set containing only `implementations/*.md`, `plans/*.md` or `issues/*.md` files (including `done/`) does not escalate to the full suite.
- A change set with one such file and one `scripts/` Python file selects by the Python file only.
- A change set with a `docs/*.md` file still escalates.
- The escalation table in `workflow-edge.md` states the new rule.

## Testing Expectations
- Unit tests in `tests/tools/` for the new rule, the mixed case and the unchanged `docs/` case.
- `uv run python tools/select_cycle_tests.py --dry-run` before and after, recorded in the PR or commit message.

## Documentation Impact
`skills/code-implementation/workflow-edge.md` Cycle scope table and `rules/toolchain.md` section 6 state the escalation rule; update both to the new set. The `tools/TOOL_DESCRIPTIONS.md` row is updated if its text names the set.

## Out of Scope
- Changing the testmon freshness rule or the filter.
- Changing how `run_validation_gates.py` selects gates.

## Dependencies
- `issues/20261223-174406_wfeff007_skill-load-rule-dedup.md` edits `skills/code-implementation/`; no order is required, but re-read the table before editing.

## Unresolved Questions
- Whether a real cycle always has the procedure document in the change set (derived from the code, not measured): `Needs confirmation`. The reproduction in Required Changes settles it.

## AI Implementation Instruction
Change only the classification and its tests and the two documents that state it. Do not touch the testmon logic. Reproduce first; if no escalation occurs, stop and report instead of changing the tool.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `classify_path` returns `blind-input set` for `implementations/a.md`, `plans/a.md`, `issues/done/a.md` and `docs/a.md` alike, so every code cycle that writes its own procedure document escalates. A documentation-only cycle does not run the tool at all (Step 4, documentation-only case), so the cost falls on code cycles only.
- Gap: a change set holding only work-item paths cannot be fixed by reclassification alone. With nothing escalated, `decide` chooses the selection run, testmon collects nothing, and the empty-selection guard runs the full suite. A separate "no test required" decision is needed, placed before the freshness rule, reported as nothing executed rather than as a passed run.
- Confirmed: the tests that read `plans/` from the repository carry the `repo_scan` marker (`tests/tools/test_workitem_markdown.py`), which the delegated filter deselects, so work-item edits are not read by the delegated run.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192355
- **Related target files**: `tools/select_cycle_tests.py`, `skills/code-implementation/workflow-edge.md`, `rules/toolchain.md`
