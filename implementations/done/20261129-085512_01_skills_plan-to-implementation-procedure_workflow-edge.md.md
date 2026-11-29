## Goal
- Add a `### Step 4: append_plan_work_items.py` section stating what the tool checks against Step 4's checklist, what it lacks, and its known refusals (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/plan-to-implementation-procedure/workflow-edge.md` only.

## Assumptions
- Place the section directly above `### Final report: full form`, so the last section stays the report form.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: only the two flowopt Issue files changed, both outside this row's evidence).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap (recorded in the Plan's `Assumptions`).

## Design decisions
- Put the detail here, not in `workflow.md` (218 B headroom; this file has 11966 B).
- State the known refusal causes as of 2026-11-29 and name flowopt014 as their fix, so the list is dated.

## Alternatives considered
N/A: wording-only change; the alternative placement (all text in `workflow.md`) does not fit its 218 B headroom.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow-edge.md`

### Procedure
Insert a new `### Step 4: append_plan_work_items.py` section above `### Final report: full form`.

### Method
Text edit; the heading starts with `Step 4:` like the file's other `### Step N:` sections, so `workflow.md` can cite it by name.

### Details
The section MUST contain, in English:
- What the tool does: `uv run python tools/append_plan_work_items.py {prefix} {plan_path}` verifies one document per code or standalone row, companion coverage and exclusivity, one target file per document, `Pending` Execution Status, and the phase each document names against the phases citing its row, then writes the `### Work Items Created` rows; `--dry-run` writes nothing.
- What it does not check, so Step 4's checklist still applies by hand or by `tools/finalize_procedures.py`: `tools/check_workitem_traceability.py --plan-coverage`; that no file outside `Implementation Target Files` was added; the Plan's `### Execution Status` row updates (`manage_workitem_stage.py set-step-status`); the `Needs confirmation` caveats in each document's `Assumptions`; and rows covered by an earlier pass (`Already implemented`, `Partially implemented`), which it reports as `rows with no document`.
- Known refusals on 2026-11-29 (tracked by the Issue flowopt014, append-work-items-current-formats): it compares the backticked `File Path` cell with the document's unbackticked target; it requires `**Release unit**: ... (Phase N)`, which current documents lack; its path pattern omits `skills/`, `rules/`, `prompts/`, `issues/`.
- Rule: a refusal naming a parser cause above allows the direct edit once Step 4's checklist is verified by hand; a finding that is a real coverage failure is `Blocked` per Step 4, not a reason to edit by hand.

## Compatibility considerations
N/A: adds a section; no existing section changes and `workflow.md` does not cite it until row 2.

## Security considerations
N/A: instruction text only, no code or data path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow-edge.md` (limit 20480 B).
- `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, `uv run python tools/check_workitem_structure.py --file the generated document under `implementations/``.

## Completion criteria
The section exists above `### Final report: full form`, contains the four items, and the checks pass.

## Out of Scope
- Changing `tools/append_plan_work_items.py` or its tests (Issue constraint; the fix is tracked as flowopt014).
- Any file other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `### Step 4: append_plan_work_items.py` section to `workflow-edge.md` | Completed | 20261129-091014 | 20261129-091014 | Changed skills/plan-to-implementation-procedure/workflow-edge.md; stale check clean |
| 2 | Run the skill checkers (`tools/check_skill_size.py`, `check_skills_references.py`, `check_skills_heading_cycles.py`) | Completed | 20261129-091014 | 20261129-091014 | N/A: documentation-only change; skill and tool checkers (check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync) pass; full suite: 3 baselined git MCP failures only |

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
- **Requirement ID**: `REQ-002` (state the tool-vs-Step 4 differences)
- **Source issue**: issues/20261127-120101_flowopt003_append-work-items-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-084626_flowopt003_append-work-items-reference.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-085512
- **Related target files**: `skills/plan-to-implementation-procedure/workflow-edge.md`
