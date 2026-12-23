# plan-to-implementation-procedure: quick reference

A card, not a rule source: `workflow.md` owns every rule and wins on any difference. Load a Step only when it is reached, with the section-read command that `SKILL.md` names (the exact heading of the Step). Read a `workflow-edge.md` section only when a Step names it.

## Order (one Plan at a time, Steps 1-4)
0. Once per session, read `workflow.md` Step 0 (section-read command of `SKILL.md`): it is the single list of files to load and when. `SKILL.md` and this card are already loaded.
1. Confirm every `plans/{filename}.md` exists.
2. `uv run python tools/check_workitem_structure.py --file {plan_path}`, then the orientation read of Step 2 (`tools/view_md_sections.py`, five sections). `Freeze status` must be `Frozen`. Start conditions: a `Blocking? = True` Unknown; `uv run python tools/compute_plan_dependency_order.py --plan {plan_path}`; `uv run python tools/check_plan_target_overlaps.py`. Revalidate the frozen inventory. When every row already has a document, go to Step 4.
3b (once, first). One shared pass timestamp for the pass (`generate_workitem.py` shares it).
3a (per row, after 3b). `uv run python tools/check_evidence_freshness.py check {plan_path}` (exit 0: do not re-verify; exit 1: only the files it lists), `uv run python tools/check_plan_citations.py {plan_path} --drift`. Correct the Plan itself on a finding.
3c. `uv run python tools/check_plan_target_rows.py {plan_path}` (companion rows get no document). One document per row: `uv run python tools/generate_workitem.py --kind implementation-procedure --source-plan {plan_path} --target-file-path {path} --seq {seq}`, or `tools/generate_repeated_procedures.py` (identical rows) or `tools/generate_procedures_from_spec.py` (one spec). Then `uv run python tools/detect_stale_references.py {procedure_path}`, `uv run python tools/check_workitem_traceability.py --file {procedure_path}`, and `uv run python tools/check_workitem_structure.py --file {procedure_path}`. A file outside the table: `tools/amend_plan.py`.
3d. Record a caveat from a non-blocking `Needs confirmation` in the document's `Assumptions` and the step `Notes`; its Execution Status rows stay `Pending`.
4. `uv run python tools/propose_step_mapping.py {plan_path}`, then `uv run python tools/finish_plan_procedures.py {plan_path} --prefix {prefix} [--proposal | --in-progress N,M --completed N,M] [--dry-run]` (acceptance check, Work Items rows, step statuses, archive; stops at the first failing stage).

## Stop: report `Blocked`, the Plan stays in `plans/`
- Structure check finds a missing section (load `workflow-edge.md` "Non-conforming Plan structure").
- `Freeze status` is not `Frozen` (never freeze here).
- A `Blocking? = True` Unknown; a `gated` dependency result (ask; do not decide the order); an overlap that is a conflict.
- A duplicate `File Path` row; a blocking evidence gap; a row with no document (`Blocked`, `Plan Gap`, terminal `Needs confirmation`).
- A correction that does not converge within `rules/workflow-lifecycle.md` Correction-and-Recheck Cycle Bound.

## Never
- Read more than the current Plan; batch-read the next one.
- Write a document for more than one file (companions of a code row excepted); implement anything.
- Re-derive the file list from prose; freeze a Plan; leave a mapped Execution Status row `Pending`.
- Move a procedure to `implementations/done/` (`code-implementation` does); use `mv` for the Plan; move the Plan before Step 3 and the Step 4 checks pass; skip Step 4.
