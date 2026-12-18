# issue-to-plan: quick reference

A card, not a rule source: `workflow.md` owns every rule and wins on any difference. Load a Step only when it is reached, with the section-read command that `SKILL.md` names (the exact heading of the Step). Read a `workflow-edge.md` section only when a Step names it; `workflow-path-b.md` only after Step 3 says Path B.

## Order (one Issue at a time, Steps 1-10)
0. Load once per session: `routing.md`, `rules/ai-execution.md`, `rules/workflow-lifecycle.md`, `templates/issue.md`, `rules/skill-runtime.md`, `SKILL.md`, this card. Plan-only files load at the Step that needs them (`templates/plan.md` at Step 4).
1. Confirm every `issues/{filename}.md` exists.
1b. `uv run python tools/view_workitem.py list --kind plan --dir all --source-issue {issue_path}`: a match means no new Plan (Frozen or archived: report and go to Step 10; Draft: resume at Step 8).
2. Read the Issue in full; verify each claim against source; classify every item (`Explicit in issue`, `Confirmed by repository evidence`, `Derived from confirmed evidence`, `Needs confirmation`). Resolved or inapplicable: no Plan, Step 10.
3. Path A or B; inspect the targets (`rg`). Consumer scan and predictable fallout check via `workflow-edge.md`.
4. Map every Issue field to a Plan section; nothing stays unmapped.
5. Baseline `radon cc`, `vulture`, `bandit` (only for a Python target under `scripts/` or `tools/`). `date +%Y%m%d-%H%M%S`; repeat 1b; scaffold with `uv run python tools/generate_workitem.py --kind plan --source-issue {issue_path}`; fill the Plan (rows in implementation order, evidence ending `(checked in Step N)`, `Affected areas` via `tools/fill_affected_areas.py` for Path B, one Execution Status row per step).
6. Unknowns and Risks; a blocking Unknown ends the cycle `Blocked`.
7. `uv run python tools/check_evidence_freshness.py record {plan_path}`; `uv run python tools/generate_requirement_traceability.py {plan_path} --insert` (`--columns FILE` for the author cells).
8a. `uv run python tools/finalize_plan.py {plan_path} --apply`. 8b. Freeze only when every row is `Verified`, then `uv run python tools/finalize_plan.py {plan_path} --stage post-freeze` (judge each overlap). 8c. Report `Pass`, `Fail`, `Partial`, or `Blocked`.
9. Report (compact form unless a deviation).
10. `uv run python tools/manage_workitem_stage.py close-issue {issue_path}`.

## Stop: report `Blocked`, the Issue stays in `issues/`
- An Issue too vague to act on (ask); a `Blocking? = True` Unknown; a slug outside `[a-z0-9_-]+`.
- Step 8 cannot reach `Pass` within `rules/workflow-lifecycle.md` Correction-and-Recheck Cycle Bound; a Plan that is not `Frozen`; an overlap judged a conflict.

## Never
- Create a duplicate Plan, or edit an existing one in Step 1b.
- Write a `Needs confirmation` item into `Assumptions` (it is an Unknown); invent requirements.
- Implement anything; modify files outside `plans/`, `issues/`, and the Issue being moved.
- Name another Plan or Issue by path in the prose `Dependencies` line (use a `Depends on` bullet); put a directory, glob, or vague phrase in a target row.
- Run Issue cycles in parallel; move the Issue before `Frozen`; use `mv` or `--force`.
