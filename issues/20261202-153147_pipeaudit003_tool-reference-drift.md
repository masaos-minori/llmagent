# docs(tools): align tool descriptions that claim a workflow step with the steps that actually run them

## Priority
Low

## Summary
A tool whose description says it is used at a named workflow step is not named by that step, so an AI follows the longer manual route and the tool goes unused. Make each such claim true by wiring the tool into the step (with a fallback), or correct the description; do not add tools.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- `tools/check_plan_citations.py` prints the source lines that a Plan cites as `path:LINE`. Its docstring and both of its `tools/TOOL_DESCRIPTIONS.md` rows say it is used at `plan-to-implementation-procedure` Step 3a. Step 3a in `skills/plan-to-implementation-procedure/workflow.md` instead calls `tools/check_evidence_freshness.py` and tells the AI to verify claims "via `rg`/Read"; no file under `skills/`, `rules/`, `prompts/`, or `routing.md` names `check_plan_citations.py`.
- Plans still carry such citations: 94 of the 142 Plans archived since 2026-11-20 (and the one open Plan) contain at least one `path:LINE` citation in backticks. The tool reads any Markdown file and does not require the `plans/` location.
- `tools/build_batch_close_records.py` is described as building the records for a `code-implementation` batch close; `skills/code-implementation/workflow.md` Step 7 names only `close-implementation` and `close_procedures_batch.py`, and no skill, rule, prompt, or `routing.md` names `build_batch_close_records.py` or `set_step_status_batch.py`.
- `apply_phase4_cycle.py`, `close_phase4_cycles.py`, and `complete_doc_procedure.py` have descriptions that name a "Phase 4" cycle or a docs wave; none is referenced from `skills/`, `rules/`, `prompts/`, `routing.md`, or `docs/`, so which workflow owns them is not stated.
- Earlier work (`issues/done/20261117-123333_wftool004_orphan-tool-routing.md`, `issues/done/20261127-120101_flowopt003_append-work-items-reference.md`) wired other tools the same way; these five were not covered.

## Problem
The tool exists and its description promises a workflow position, but the workflow does not use it. The manual claim verification in Step 3a repeats work the tool does mechanically (reading each cited line), costs time on every Plan, and relies on the AI remembering to look the tool up. For the other tools it is unclear whether they are live steps of a workflow or leftovers of a finished wave.

## Reason for Change
Time per Plan in the procedure phase, and a mismatch between the tool catalog and the workflows that an AI reads first. Priority Low: no correctness risk observed; the manual route still works.

## Implementation Intent
- For each tool, decide: wire it into the step it claims (with the existing fallback wording) or correct its description to the real use or retire it. Do not add a tool.
- Start with `check_plan_citations.py`: it fits Step 3a and could also serve `issue-to-plan` Step 2 for issues that cite lines.
- The decision for the other five rests on whether the workflow they belong to is still in use (owner input).

## Target Files or Areas
- `skills/plan-to-implementation-procedure/workflow.md` (Step 3a), possibly `skills/issue-to-plan/workflow.md` (Step 2)
- `skills/code-implementation/workflow.md` (Step 7), `routing.md` if a tool row is added
- `tools/TOOL_DESCRIPTIONS.md` rows and the tool docstrings of the five tools
- `tools/check_plan_citations.py` (only if its location assumption is relaxed)

## Required Changes
- Wire `check_plan_citations.py` into Step 3a as the first mechanical pass (its output is compared with the Plan's claims), with a fallback when the tool is unavailable; adjust its description to the final use.
- For `build_batch_close_records.py` and `set_step_status_batch.py`: either state in Step 7 when a batch close uses them, or correct their rows to say they are optional helpers.
- For the three Phase 4 tools: record the owning workflow in their rows, or mark them retired if the wave is complete.

## Constraints
- Keep `skills/` files at or under their ceilings in `tools/check_skill_size_baseline.txt`; any added sentence must be offset.
- Do not add or rename tools; a tool change follows `routing.md` "Adding a new tool" and `check_tool_descriptions_sync.py`.
- Preserve the existing `check_evidence_freshness.py` skip rule in Step 3a.

## Acceptance Criteria
- Every tool row that names a workflow step is named by that step, or the row no longer claims it.
- Step 3a uses `check_plan_citations.py` before manual verification and still skips unchanged evidence.
- The five tools are each either referenced by one workflow or marked with their real status.

## Testing Expectations
- `uv run python tools/check_tool_descriptions_sync.py`, `tools/check_skills_references.py`, `tools/check_skill_size.py`, `uv run python tools/run_validation_gates.py`.
- A manual run of Step 3a on one real Plan showing the tool's output replaces the repeated reads.

## Documentation Impact
Updates the workflow steps and the tool descriptions; records any retired tool.

## Out of Scope
- New tools, changes to how `check_evidence_freshness.py` works, or restructuring Step 3a.

## Dependencies
- Independent of the other issues in this batch; related to issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md only through the skill size ceilings.

## Unresolved Questions
- 不明: whether the "Phase 4" and docs-wave tools belong to a workflow still in use (owner input).
- 不明: whether `check_plan_citations.py` should also run in `issue-to-plan` Step 2 for issues (open issue files cite lines in some cases; measure before wiring).

## AI Implementation Instruction
- Make the smallest change per tool; do not rewrite Step 3a.
- Stop and report for the three Phase 4 tools until the owner states their status.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-153147
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tools/check_plan_citations.py`
