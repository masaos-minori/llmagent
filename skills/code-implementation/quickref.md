# code-implementation: quick reference

A card, not a rule source: `workflow.md` owns every rule and wins on any difference. Load a Step only when it is reached, with the section-read command that `SKILL.md` names (the exact heading of the Step). Read a `workflow-edge.md` section only when a Step names it.

## Order (one procedure at a time, Steps 1-7)
0. Load once per session: `routing.md`, `rules/ai-execution.md`, the four `rules/workflow-lifecycle.md` sections of `workflow.md` Step 0, `templates/implementation-procedure.md`, `templates/execution-status.md`, `SKILL.md`, this card. `rules/coding.md`, `rules/toolchain.md`, and the Python skills load at the end of Step 2, only for a code change.
1. Confirm `implementations/{filename}.md` exists. Gate: `uv run python tools/view_workitem.py list --kind implementation-procedure --prefix {timestamp} --format json`, then `uv run python tools/compute_plan_dependency_order.py --plan {plan_path}` (`gated` or a `Gated:` marker: report, do not start).
2. `uv run python tools/check_workitem_structure.py --file {procedure_path}`; read the procedure in full; `uv run python tools/detect_stale_references.py {procedure_path}` (any mismatch: abort and report).
3a. `uv run python tools/check_evidence_freshness.py check {procedure_path}`; verify the claims against source. 3b. Correct the procedure on a finding. 3c. Cross-file conflict check. 3d. `git status --short` baseline, then implement; record the file list in the Notes. 3e. Formatting, lint, types, `uv run mypy {file}` for a `tools/*.py` file, then `uv run python tools/run_validation_gates.py` once (`git add -N` new files first; never `--full`).
4. `uv run python tools/select_cycle_tests.py` for the targeted scope; the full suite exactly once per run unit (`rules/toolchain.md` section 6), coverage with `uv run diff-cover` when `scripts/` changed. A documentation-only cycle runs `run_validation_gates.py` instead.
5. Update `docs/*.md` only for a changed file with a `docs/00_index.md` task-scope row. 6. `uv run python tools/run_validation_gates.py`; confirm structure, links, and fences.
7. `uv run python tools/close_procedures_batch.py {procedures...} --plan {plan_path} --plan-steps {N,M}` (`--dry-run` first), or `uv run python tools/manage_workitem_stage.py close-implementation {procedure_path}`. Then the Final Report (compact form unless a deviation).

## Stop
- `Blocked`: a file with uncommitted changes not from this cycle; a cross-file conflict; a validator or test at the 3-attempt limit (Rollback on Failure in `workflow-edge.md`); an unmet completion criterion; a move that fails.
- Abort and report: stale references. Ask: an ambiguous procedure.

## Never
- Correct a stale procedure and continue; implement around a stale description.
- Change anything under the procedure's `## Out of Scope`; edit docs before Step 5.
- Treat a 0-collected run as a pass; run tests in Step 6; run `run_validation_gates.py` with `--full` in Step 3e.
- Move the procedure before Steps 5 and 6 are complete or while a row is `Pending`; use `mv`.
