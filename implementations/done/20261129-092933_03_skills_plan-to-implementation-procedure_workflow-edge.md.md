## Goal
- Replace the "Known refusals" paragraph and the earlier-pass non-check of `### Step 4: append_plan_work_items.py` with the post-fix behavior (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/plan-to-implementation-procedure/workflow-edge.md` only.

## Assumptions
- Row 1 (the tool) is implemented first, so the text describes behavior that exists.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 15 unchanged, 0 changed); the Plan's stale line citations of the tool were corrected in Step 3a (`DOC_RELEASE_UNIT_RE` at `:43-45`, `PATH_RE` at `:46`, uncovered-row handling at `:187-206`).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap.

## Design decisions
- State what the tool does and does not check, not a dated defect list, so it cannot go stale the same way.

## Alternatives considered
Keep the defect list with a "fixed" note, rejected: it would grow without informing a reader.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow-edge.md`

### Procedure
Edit the section; no other section of the file changes.

### Method
Two Edit calls on the section, each with the old text copied exactly (the lines wrap as shown).

### Details
1. Replace the whole bullet `- rows covered by an earlier pass (`Already implemented`, `Partially implemented`): it` / `  reports them as `rows with no document`.` by nothing (delete both lines); the intro line `It does not check, so Step 4's checklist still applies (by hand, or `tools/finalize_procedures.py`):` stays.
2. Replace the paragraph that starts `Known refusals on 2026-11-29` through `omits `skills/`, `rules/`, `prompts/`, `issues/`.` with:
   `It reads backticked `File Path` cells, takes the phase check from the Plan's `### Release units` (a document naming a unit needs that unit declared and the row cited in one of its phases; a document with `N/A` needs the row's citing phases outside every unit), counts any backticked path in `Implementation steps`, and skips a row already covered by an earlier document of the same Plan (same `Source plan` file name, the row as target or companion, under `implementations/` or `implementations/done/`).`
3. Replace the last paragraph (`A refusal naming one of these parser causes ...` through `... not a reason to edit by hand.`) with: `A finding is a real coverage failure and is `Blocked` per Step 4, not a reason to edit by hand; the direct edit is for a run where the tool is unavailable.`

## Compatibility considerations
N/A: text only; `workflow.md` cites the section by its unchanged heading.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/plan-to-implementation-procedure/workflow-edge.md` (headroom 10515 B, the section shrinks).
- `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`.

## Completion criteria
The section describes the post-fix behavior, lists no defect, and the three checks pass.

## Out of Scope
- Changing `workflow.md` (flowopt003 owns its Step 4 sentence).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the three passages of the section | Completed | 20261129-095500 | 20261129-095500 | Changed workflow-edge.md; also aligned the first paragraph and the checklist bullet with the new behavior |
| 2 | Run the skill checkers | Completed | 20261129-095500 | 20261129-095500 | skill checkers pass |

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
- **Requirement ID**: `REQ-005` (describe the behavior after the fix)
- **Source issue**: issues/20261129-084626_flowopt014_append-work-items-current-formats.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092431_flowopt014_append-work-items-current-formats.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-092933
- **Related target files**: `skills/plan-to-implementation-procedure/workflow-edge.md`
