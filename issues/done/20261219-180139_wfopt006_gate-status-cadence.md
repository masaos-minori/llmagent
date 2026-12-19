# Measure and reduce repeated validation-gate runs and Execution Status writes

## Priority
Low

## Summary
A `code-implementation` cycle runs `tools/run_validation_gates.py` up to three times and writes its Execution Status table at every step transition. Measure what these cost on representative changes, then decide whether to add an incremental gate option and a wider reduced-cadence rule. No change is made before the measurement.

## Background
- `skills/code-implementation/workflow.md` runs the gates in Step 3e, again in Step 4 for the documentation-only case (reusing the Step 3e run for the files it covered), and again in Step 6 after Step 5's edits (Explicit in docs). `uv run python tools/run_validation_gates.py --help` lists `--base`, `--full`, `--coverage`, `--ci-parity`, `--jobs`, `--verbose`, and `--failures-only`; none restricts a run to gates not yet passed or to a file subset (Operationally observed).
- The same workflow writes the procedure's Execution Status at every transition within Steps 3 to 6, up to about eight `set-step-status` calls per cycle. A reduced cadence of two writes applies only when the procedure's table has at most two rows and the cycle is documentation-only (Explicit in docs).
- No duration was measured on a real change set: a run with no changed file took about 0.17 s, which says nothing about a real run (Operationally observed). The saving is 不明.
- Source: pipeline review of 2026-12-19 in the session chat.

## Problem
If a repeated gate run is slow, the second and third runs re-run gates that already passed. If each status write is a separate tool call, a cycle spends several calls on bookkeeping. Without data neither can be judged worth changing.

## Reason for Change
The potential saving is unproven, so the issue starts with measurement. It is Low because it is a non-blocking efficiency improvement.

## Implementation Intent
Measure first: time `run_validation_gates.py` in fast mode on a documentation-only change, a `scripts/` change, and a `tools/` change, and count the `set-step-status` calls of a typical cycle. If the repeated runs cost a meaningful share of a cycle, add an option that skips gates already passed on unchanged inputs, with tests. Separately, decide with the owner whether the reduced cadence can cover more procedures without losing the interruption record.

## Target Files or Areas
- `tools/run_validation_gates.py` and its tests under `tests/tools/` (only if the measurement justifies a change)
- `skills/code-implementation/workflow.md`
- `skills/code-implementation/workflow-edge.md`
- `rules/tool-gates.md` (only if gate behavior changes)

## Required Changes
- Record the measurements (commands, change sets, wall time) in the issue's follow-up Plan.
- If justified: add the incremental option, its tests, and the matching `tools/TOOL_DESCRIPTIONS.md` row, and point the workflow's Step 6 to it.
- If the owner agrees: widen the reduced-cadence condition and keep the Notes file list that a resumed run reads.

## Constraints
- A gate that failed or whose inputs changed MUST still be re-run; the option may skip only a gate that passed on identical inputs.
- Do not remove the persisted record that lets an interrupted session resume.
- A change to a `tools/*.py` file follows `routing.md` "Adding a new tool" (ruff, mypy, bandit, smoke test, `check_tool_descriptions_sync.py`).

## Acceptance Criteria
- The measurements exist and state whether the repeated runs and status writes are worth changing.
- If a tool change is made: a test shows a passed gate on unchanged inputs is skipped and a changed input re-runs it; `uv run python tools/check_tool_descriptions_sync.py` and the validation gates pass.
- If the cadence is widened: a resumed run can still read this cycle's earlier edits from the Notes.

## Testing Expectations
If a tool change is made: unit tests for the skip and re-run decision under `tests/tools/`, plus the tool validation sequence of `routing.md` "Adding a new tool". Otherwise not required.

## Documentation Impact
Yes if the workflow text changes: Step 3e, Step 4, Step 6, and the Progress recording cadence. Otherwise none.

## Out of Scope
- The full-suite test run and its parallelism (`rules/toolchain.md`).
- Adding gates or changing what a gate checks.

## Dependencies
- Related to `issues/20261219-180136_wfopt003_ambiguous-instructions.md` and `issues/20261219-180138_wfopt005_restatement-close-paths.md`, which edit `skills/code-implementation/workflow.md`.
- Related to the Plan `cigat001` (`plans/done/20261219-143853_cigat001_close-ruff-format-scope.md`), whose procedures (`implementations/20261219-152436_01_tools__validation_gate_defs.py.md` to `implementations/20261219-152436_03_rules_tool-gates.md.md`) edit `tools/_validation_gate_defs.py` and `rules/tool-gates.md`; re-read both files after those procedures are executed. Adversarial verification (2026-12-19): the `--help` option list and the three gate runs in Steps 3e, 4, and 6 were re-checked and match this issue.

## Unresolved Questions
- How long do the repeated gate runs take on a real change set? (不明; the first Required Change answers it.)
- Is the interruption record needed at every transition, or only at the ends? (不明; an owner decision.)

## AI Implementation Instruction
Do not change any tool or workflow text before the measurement is recorded. Report the measurement even if it shows no change is worthwhile, and close the issue as no-change in that case.

## Measurement and Disposition (2026-12-19)
Measured with `uv run python tools/run_validation_gates.py --base <commit>` on three past change sets, so the working tree was not modified (fast mode, wall time of one run, all gates Pass):
- Documentation-only, 7 changed files: 5 gates, about 2.1 s.
- `scripts/` change set, 134 changed files (commit `44a441f31` onward): 26 gates, about 45 s.
- `tools/` change set, 95 changed files (commit `23e9375d5` onward): 16 gates, about 45 s.

These are large batch change sets, so they bound a typical single-procedure cycle from above. At most two repeated runs per cycle add about 90 s in the worst measured case and about 4 s for a documentation-only cycle, against a full-suite run of several minutes in the same cycle. The incremental gate option is therefore not justified by cost, and no tool change is made (Acceptance Criteria: the measurement states the repeated runs are not worth changing).

The Execution Status write cadence (about 8 `set-step-status` calls per cycle, a count taken from the workflow text, not timed) is an owner decision about the interruption record; no change is made without it. Reopen as a new Issue if the owner wants a wider reduced cadence or considers 45 s per gate run meaningful.

Disposition: closed without a Plan (the Issue's own instruction for a measurement that shows no change is worthwhile).

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-180139
- **Related target files**: `tools/run_validation_gates.py`, `skills/code-implementation/workflow.md`, `skills/code-implementation/workflow-edge.md`, `rules/tool-gates.md`
