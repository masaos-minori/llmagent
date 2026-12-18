## Goal
- `REQ-001` to `REQ-005` (the finish command): create `tools/finish_plan_procedures.py`, which runs the acceptance check, the Work Items Created append, the step status updates, and the Plan archive in that order through the existing tools' own command lines, stops at the first non-zero exit, supports `--dry-run`, and validates its arguments before any stage.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new module and its companion test module. Not in scope: any change to `tools/finalize_procedures.py`, `tools/append_plan_work_items.py`, `tools/manage_workitem_stage.py`, or `tools/propose_step_mapping.py`; committing.

## Assumptions
- Decided: a new tool, not a subcommand of `tools/manage_workitem_stage.py` (25960 B of the 32768 B gate, owns git moves); recommended and followed (Plan Assumptions).
- Each stage runs as the tool's own command line, because `tools/append_plan_work_items.py` `main()` reads `sys.argv` and has no `argv` parameter. The runner is injectable so tests record commands without starting a process.
- The acceptance stage is `finalize_procedures.py` without `--apply`, so a run never edits a document; the author applies fixes first, as Step 3c says. `finalize_procedures.py` already runs the append `--dry-run` per prefix and the plan-coverage check, so stage 1 covers the Step 4 verification.
- Dependency (owner-decision item, recommendation followed): the `--proposal` option imports `propose` from `tools/propose_step_mapping.py`, created by the wfimp005 Plan whose procedures were generated in this same run but are not yet implemented. Recommendation: generate these documents now (document-only) and mark every pending row `Gated:`, so `code-implementation` stops until the owner clears the marker after the wfimp005 procedures are implemented. `tools/compute_plan_dependency_order.py` reports this Plan `ready` because a Plan that moved to `plans/done/` no longer counts as open, which is why the marker is written by hand here.
- Overlap judgment: the Plans for wfimp007 and wfimp008 edit other rows of `tools/TOOL_DESCRIPTIONS.md`, and wfimp007 edits Step 3a of the workflow and the same baseline row; this module is new, so it is compatible; rows 03 to 05 of this Plan state their own constraints.
- Step 3a verification at generation time: `check_evidence_freshness.py check` reported nothing changed; `check_plan_citations.py` found no missing line; `run` at `tools/finalize_procedures.py:313`, `main` at `:365`, `main()` at `tools/append_plan_work_items.py:263`, `cmd_close_plan` at `tools/manage_workitem_stage.py:449`, and `cmd_set_step_status` at `:593` were read and match; `--step` accepts a comma-separated list and the status is normalized (`tools/_workitem_stage_parser.py`). The Plan's `Depends on` path was re-pointed to `plans/done/` because the dependency moved.

## Design decisions
- Small functions, none above complexity B (9): `build_stages(plan, prefixes, in_progress, completed, dry_run, root)` returns a list of `Stage(name, argv, writes)`; `run_stages(stages, runner, dry_run)` runs them in order and prints `stage {N} {name}: exit {code}` or `stage {N} {name}: not run` or `stage {N} {name}: would run: {argv}`; `validate(args)` returns a message or `None`; `resolve_steps(args, plan_path)` returns the two step lists or raises a refusal; `_default_runner(argv, cwd)`; `main(argv=None, runner=None)`.
- The archive stage is the last element of the list and the loop returns on the first non-zero code, so the archive is unreachable after a failure by construction.
- The default runner starts `[sys.executable, tools/{script}, ...]` with `subprocess.run(..., check=False)` in the repository root, output inherited; mark the call with the repository's usual `# nosec B603` and the import with `# nosec B404` and a one-line reason, as `tools/_inprocess_checks.py` does.

## Alternatives considered
- A `finish-plan` subcommand of `manage_workitem_stage.py` was not chosen: it would import or start the other tools and grow a module that owns git moves. Calling the tools' functions in process was not chosen: `append_plan_work_items.main()` has no `argv`, and changing it is out of scope. Copying the stage logic was not chosen: the Issue forbids it and copies drift.

## Implementation
### Target file
`tools/finish_plan_procedures.py` (new)

### Procedure
1. Create the module: docstring (purpose, stage order, usage, exit codes), `from __future__ import annotations`, the `if __package__ in (None, "")` path shim, imports (`argparse`, `subprocess`, `sys`, `dataclasses`, `pathlib`, `parse_execution_status_rows` from `tools._workitem_status_table`).
2. Add `Stage`, `build_stages` (new), `run_stages` (new), `validate`, `resolve_steps` (new), `_default_runner` (new), `build_arg_parser`, and `main`.
3. Arguments: `plan` (path), `--prefix PREFIX` (repeatable, required at least once), `--in-progress N,M`, `--completed N,M`, `--proposal`, `--dry-run`, `--root DIR` (default repository root).
4. Exit codes: 0 every stage returned 0; 1 a stage returned non-zero, or `--proposal` refused; 2 invalid arguments.

### Method
- `build_stages` (new): stage 1 `[sys.executable, "tools/finalize_procedures.py", plan]` (add `--root` only when it differs from the default); stage 2, one per prefix, `[..., "tools/append_plan_work_items.py", prefix, plan]` plus `--dry-run` when `dry_run`; stage 3, one per non-empty status list, `[..., "tools/manage_workitem_stage.py", "set-step-status", "plan", plan, "--step", "1,2", "In Progress"]` (and the `Completed` list); stage 4 `[..., "tools/manage_workitem_stage.py", "close-plan", plan]`. Stages 3 and 4 have `writes=True`.
- `run_stages` (new): in a dry run, stages with `writes` are printed as `would run` and never passed to the runner. Otherwise run in order; on a non-zero code print the failed stage, list every later stage as `not run`, and return 1.
- `validate`: the Plan file exists; at least one `--prefix`; every named step label is a `Step` cell of the Plan's `### Execution Status` rows (`parse_execution_status_rows`); no step is named twice or in both lists; `--proposal` is not combined with `--in-progress` or `--completed`.
- `resolve_steps` (new) for `--proposal`: import `propose` from `tools.propose_step_mapping` inside the function; refuse with exit 1 before stage 1 when any step is `uncertain`, when `Proposal.gaps` is not empty, or when a mapped step has no status, printing each; otherwise take the mapped steps with status `In Progress` and `Completed`.

### Details
- Print only stage lines and the failed stage's exit code; the stages' own output is inherited, so failures are explained by the tool that failed.
- Stages are idempotent: the append refuses a duplicate Item ID and `set-step-status` rewrites a cell to the same value, so a re-run after fixing the cause continues.
- Keep the module far under the 32768 B gate.

### Companion test files
- `tests/tools/test_finish_plan_procedures.py` (new)
  - Procedure: create the module with a recording runner (returns canned exit codes per stage name and records argv), a fixture Plan in `tmp_path` with an `### Execution Status` table of four steps, and tests written first.
  - Tests: all stages 0 gives the commands in order (finalize, append once per prefix, set-step-status once per status with the step list, close-plan) and exit 0; a failure at each stage in turn (finalize, first append, second append, set-step-status, close-plan) records no later command and prints the later stages as `not run` with exit 1; `--dry-run` passes `--dry-run` to the append command and records neither the set-step-status nor the close-plan command, which are printed as `would run`; invalid arguments (no `--prefix`, an unknown step, a step in both lists, a step twice, a missing Plan, `--proposal` with an explicit list) exit 2 and record nothing; `--proposal` with a fake `propose` (monkeypatched module attribute) holding an uncertain step, a gap, or a mapped step without status exits 1 and prints each, with nothing recorded; `--proposal` with a clean proposal builds the same commands as the explicit options; each built `set-step-status` and `close-plan` argv parses with `tools._workitem_stage_parser` (the real parser), so a changed CLI fails here.
  - Validation: `uv run pytest tests/tools/test_finish_plan_procedures.py -v`; each stop-rule test fails when the loop continues after a failure.

## Compatibility considerations
- New file only; no existing tool, option, or test changes. The manual path of Step 4 stays in `skills/plan-to-implementation-procedure/workflow-edge.md`.

## Security considerations
- N/A: starts only the repository's own scripts with fixed argv, no shell, no user-controlled command text beyond the Plan path and prefixes passed as list items.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_finish_plan_procedures.py -v`; `uv run ruff format` and `uv run ruff check` on both files; `uv run mypy tools/finish_plan_procedures.py`; `uv run bandit tools/finish_plan_procedures.py`; `uv run radon cc tools/finish_plan_procedures.py -s`; `uv run vulture tools/finish_plan_procedures.py --min-confidence 80`.
- Dry run on live data, after the wfimp005 module exists: `uv run python tools/finish_plan_procedures.py plans/{an active Plan with generated documents}.md --prefix {its pass timestamp} --proposal --dry-run`, then `git status --short` must be unchanged.

## Completion criteria
- `AC-1` to `AC-6` of the Plan; the dry run changes nothing.

## Out of Scope
- Step 4 text (03), the size baseline (04), the tool rows (05); changing the stage tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests and confirm the stop-rule tests fail first | Completed | 20261218-124426 | 20261218-124426 | Cleared 20261218: owner ordered wfimp005 before wfimp006 in memo3; tools/propose_step_mapping.py now exists |
| 2 | Implement the module | Completed | 20261218-124426 | 20261218-124426 | Cleared 20261218: owner ordered wfimp005 before wfimp006 in memo3; tools/propose_step_mapping.py now exists Files: tools/finish_plan_procedures.py, tests/tools/test_finish_plan_procedures.py; stop-rule mutation fails 5 tests; dry run over wfimp007 left the tree unchanged; Gated markers cleared by owner order in memo3 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the dry run | Completed | 20261218-124426 | 20261218-124426 | Cleared 20261218: owner ordered wfimp005 before wfimp006 in memo3; tools/propose_step_mapping.py now exists |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-007`
- **Source issue**: issues/20261217-195117_wfimp006_single-finish-command.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-114913_wfimp006_single-finish-command.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-120651
- **Related target files**: `tools/finish_plan_procedures.py`, `tests/tools/test_finish_plan_procedures.py`
