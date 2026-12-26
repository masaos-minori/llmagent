# Code Implementation — Direct Route Workflow

Input: a Frozen Plan `plans/{filename}.md` with `**Implementation route**: direct` (`skills/issue-to-plan/workflow-edge.md` "Direct route"). No procedure document exists: the Plan holds, per target file, the change location, the method, and the validation command in `### Direct route details`. Use this file instead of `workflow.md`; every gate of the procedure route is kept, and the table below says where each one moves. `workflow.md` wins on any detail this file does not restate; a step named there applies to the Plan in place of the procedure.

Placeholders: `{plan_path}` = `plans/{filename}.md`.

## Gate map

| Gate of the procedure route | Direct route |
|---|---|
| Step 1 gated check (`compute_plan_dependency_order.py`) | D1, on `{plan_path}` directly |
| Plan revalidation of `plan-to-implementation-procedure` Step 2 (`Frozen`, no `Blocking? = True` Unknown, target overlaps, frozen inventory) | D1 |
| Step 2 structure check and full read | D2 |
| Step 2 stale detection | D2: `detect_stale_references.py`, `audit_plan_target_paths.py`, `check_evidence_freshness.py check` on the Plan |
| Step 3a-3c verification, correction, cross-file conflict | D3, correcting the Plan itself |
| Step 3d baseline and implementation | D4 |
| Step 3e validation | D5 |
| Step 4 tests | D6 |
| Independent verification (`workflow-edge.md`) | after D6, when the Plan is `independent` |
| Step 5 and 6 documentation | D7 |
| Step 7 archive | D8: `close-plan` (no `close-implementation`) |

## D1: Entry gate

- `uv run python tools/check_workitem_structure.py --file {plan_path}` must report no `direct-route` finding. Any finding: stop; the Plan is not a valid direct Plan (fix the Plan or use the procedure route).
- `uv run python tools/compute_plan_dependency_order.py --plan {plan_path}`: `gated` ends the cycle (report, do not start). `uv run python tools/check_plan_target_overlaps.py`: each overlap naming this Plan is read and judged as in `plan-to-implementation-procedure` Step 2; a conflict is `Blocked`.
- A Plan that is not `Frozen`, or holds a `Blocking? = True` Unknown, is `Blocked`.

## D2: Read and stale detection

- Read the Plan in full. If it is ambiguous, stop and ask.
- Run `uv run python tools/detect_stale_references.py {plan_path}`, `uv run python tools/audit_plan_target_paths.py {plan_path}`, and `uv run python tools/check_evidence_freshness.py check {plan_path}`. A stale reference or a missing target path aborts the cycle and is reported; it is never corrected here and implemented around (as Step 2 of `workflow.md`).

## D3: Verify the Plan's claims

Apply `workflow.md` Step 3a-3c with the Plan as the source: check each `### Direct route details` entry against current source with `rg`/Read, correct a finding in the Plan itself (bounded by `rules/workflow-lifecycle.md` Correction-and-Recheck Cycle Bound), and stop `Blocked` on a conflict with an earlier file of the same batch.

## D4: Implement

Record `git status --short` first; a target file that already shows as modified and is not from this cycle is `Blocked`. Implement each target as its detail entry states, in the Plan's row order, applying `skills/python-implementation/SKILL.md` and `skills/python-lint-typecheck/SKILL.md` (none for a documentation-only cycle). Change nothing outside the target rows. Record the changed file list in the Notes of the Plan's `### Execution Status` row for this phase.

## D5: Validate

`workflow.md` Step 3e: formatting, lint, types, `uv run mypy {file}` for a `tools/*.py` file, the validation command of each detail entry, then `uv run python tools/run_validation_gates.py` once (`git add -N` each new file first; never `--full`). Attempt Limit and Rollback on Failure are those of `workflow.md`.

## D6: Tests

`workflow.md` Step 4: `uv run python tools/select_cycle_tests.py`, the full suite and coverage once per run unit with `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover`. A documentation-only cycle runs `run_validation_gates.py` instead. A 0-collected run is not a pass.

## D7: Documentation

`workflow.md` Steps 5 and 6: update `docs/*.md` only for a changed file with a `docs/00_index.md` task-scope row, then run `uv run python tools/run_validation_gates.py`.

## D8: Close

- Set each finished `### Execution Status` row of the Plan: `uv run python tools/manage_workitem_stage.py set-step-status plan {plan_path} --step {N} Completed`. A row whose outcome is unknown stays open and the cycle is `Blocked`.
- `uv run python tools/manage_workitem_stage.py close-plan {plan_path}`. It refuses a direct Plan with a `Pending`, `In Progress`, or `Blocked` row. Do not use `mv`, `finalize_procedures.py` (it exits 1 for a Plan without procedures), or `--force`.
- Final Report: the compact form of `workflow.md` Final Report, with the Plan as the work item and "Procedure: none (direct route)", including the `independent check` outcome of an `independent` Plan.
