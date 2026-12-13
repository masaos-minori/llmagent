# Decide whether repeated docs and skill checkers need a changed-file scope

## Priority
Low

## Summary
Measure the full-run cost of the checkers that workflow steps run most often, and add a changed-file scope option only to a checker where the measured cost justifies it; otherwise record that no change is needed.

## Background
Verified against master at 9e70fe4ff (labels per `skills/DESIGN.md`):
- `Operationally observed` (29 session transcripts under the project's Claude session store, 2026-11-29 to 2026-12-13, Bash calls that name `tools/*.py`): `check_skill_size.py` 417 calls, `check_docs_structure.py` 395, `check_docs_consistency.py` 356, `check_docs_quality.py` 278. The counts include calls inside tool test commands and are not per-step.
- `Explicit in data` (measured 2026-12-13 on this host, one run each, warm cache): `check_skill_size.py` 0.11 s; `check_docs_structure.py` 1.04 s full and 0.15 s with one file; `check_docs_quality.py` 1.59 s full and 0.17 s with one file; `check_docs_consistency.py --domain mcp` 0.46 s; `check_workitem_structure.py --file` 0.12 s. The other `check_docs_consistency.py` domains were not measured (`不明`).
- `Explicit in code`: `check_docs_structure.py` already takes glob arguments and `check_docs_quality.py` already takes file arguments. `check_skill_size.py` and `check_docs_consistency.py` take no file list.
- `Explicit in code`: in `tools/_validation_gate_defs.py` the gates `check_docs_quality`, `check_docs_structure`, and `check_docs_consistency` fire on any change under `docs/**` and run without a changed-file argument in their registered commands, while `check_workitem_structure` already receives the changed files.
- `Explicit in docs`: `issues/20261212-215343_compatshim001_check-compat-shims-costs.md` handles the one checker (`check_compat_shims.py`, 19.83 s) whose cost is large; it is not in this issue.

## Problem
The most frequently run checkers cost roughly 0.1 to 1.6 s each in a full run, so a changed-file scope may bring little. The question has not been answered from measurement, and an unneeded option would add code and tests to maintain.

## Reason for Change
The checkers run in nearly every documentation task, so their cost multiplies, but the measured cost per run is small. This issue exists to settle the question with data, not to commit to a change. It is not time-sensitive.

## Implementation Intent
Measure first, across all `docs/` domains and in the fast-mode gate set for a typical docs-only change. Compare the total with the single-checker figures above.
- If the total saving from scoping is small (the Plan sets the threshold, for example under 2 s per gate run), record the numbers in the Plan and make no tool change.
- If a checker exceeds the threshold, give it the same optional file-list shape that `check_docs_quality.py` already has, keep the default behavior (full scan) unchanged, and let the gate pass the changed files through `CHANGED_FILES_SENTINEL`.
Cross-file checks (links, registry, inventory) must keep scanning the whole tree, because a one-file scope can miss a break caused by the change in another file.

## Target Files or Areas
- tools/check_docs_consistency.py
- tools/check_skill_size.py
- tools/_validation_gate_defs.py
- tools/TOOL_DESCRIPTIONS.md

## Required Changes
- Record per-checker full-run and scoped-run times (all domains for `check_docs_consistency.py`) in the Plan, with the command and host.
- Record the decision per checker: scope option added, or no change with the measured reason.
- For a checker that gets the option, add tests that show the scoped result equals the full result for the changed file, and that a cross-file break is still reported.

## Constraints
- Default (no argument) behavior and exit codes of every checker stay unchanged.
- `tools/_validation_gate_defs.py` and `rules/tool-gates.md` must stay in agreement (`run_validation_gates.py drift`).
- Module size baselines (`tools/check_module_size_tools_baseline.txt`) must not regress.

## Acceptance Criteria
- The Plan contains the measured full and scoped run times for each checker named in Background, including every `check_docs_consistency.py` domain.
- Each checker has a recorded decision with its numbers.
- Every checker that gained an option reports the same findings for the changed file as a full run, and its tests pass.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- New tests under `tests/tools/` only for a checker that gains an option: scoped versus full equivalence and a cross-file break case.
- `uv run mypy` and `uv run ruff check` on each changed tool; `uv run python tools/check_tool_descriptions_sync.py`.
- If no tool changes, no test is required beyond the documentation gates.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` changes for each checker whose options change. State intent and the default-unchanged rule; do not copy the timing tables into docs.

## Out of Scope
- `check_compat_shims.py` and the mypy hook (see `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`).
- Any change to what a checker reports on a full run.
- Work item checkers (`check_workitem_structure.py`); they already take a file.

## Dependencies
- Related to `issues/20261212-215343_compatshim001_check-compat-shims-costs.md`: same theme (hook and gate cost), different checker; independent.
- Related to `issues/20261213-110832_stepchk001_redundant-step-checks.md`: both reduce repeated checking; independent.

## Unresolved Questions
- What per-gate-run saving justifies a new option? This is a maintainer decision; the Plan proposes a threshold. `不明`.
- Does any domain of `check_docs_consistency.py` run much longer than the `mcp` domain? `不明` until measured.
- Do the transcript counts reflect checker runs inside gate runs, or direct calls only? `不明`.

## AI Implementation Instruction
Measure before changing any tool. Do not add an option to a checker whose measured cost is small. Do not alter default behavior, rules, or exit codes. If no checker needs the option, record the numbers and stop.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-110854
- **Related target files**: tools/check_docs_consistency.py, tools/check_skill_size.py, tools/_validation_gate_defs.py, tools/TOOL_DESCRIPTIONS.md
