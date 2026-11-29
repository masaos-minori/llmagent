## Goal
- Replace the hand-edit sentence in Step 4 "Record the generated documents in the Plan" with the preferred-tool sentence and a pointer to the edge section (`REQ-001`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/plan-to-implementation-procedure/workflow.md` only.

## Assumptions
- Row 1 (the edge section) is implemented first, so the pointer resolves.
- The old sentence wraps across a line: it reads `Adding these rows is a direct` then `edit.` on the next line (a single-line search for `a direct edit` finds nothing).
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: only the two flowopt Issue files changed, both outside this row's evidence).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap (recorded in the Plan's `Assumptions`).

## Design decisions
- One sentence of at most 253 B replaces the 35 B sentence: net growth at most 218 B (ceiling 34853 B).
- The fallback stays explicit so a refusal never leaves Step 4 without a way to record the rows.

## Alternatives considered
N/A: wording-only change; the alternative placement (all text in `workflow.md`) does not fit its 218 B headroom.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
Replace the two-line sentence `Adding these rows is a direct` / `edit.` in the paragraph that starts `Add one row to the Plan's ### Work Items Created table`.

### Method
Use Edit with the old text copied across the line break exactly as it stands; keep the following sentence (`Updating their Status after execution ...`) unchanged.

### Details
New text (216 B; line-wrap it at about 90 columns like the surrounding paragraph):
`Prefer `uv run python tools/append_plan_work_items.py {prefix} {plan_path}`, which checks the pass and writes the rows; on a refusal or absence, edit directly (`workflow-edge.md` "Step 4: append_plan_work_items.py").`
Measure after the edit with `tools/check_skill_size.py --headroom`; if it exceeds 218 B of growth, shorten the sentence, do not move other text.

## Compatibility considerations
N/A: the fallback is the previous behavior (direct edit), so a run that ignores the tool behaves as before.

## Security considerations
N/A: instruction text only, no code or data path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py skills/plan-to-implementation-procedure/workflow.md` (at most 34853 B).
- `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`.

## Completion criteria
Step 4 names the tool as preferred with the direct edit as fallback and points to the edge section; the file is at most 34853 B; the checks pass.

## Out of Scope
- Changing `tools/append_plan_work_items.py` or its tests (Issue constraint; the fix is tracked as flowopt014).
- Any file other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the hand-edit sentence in `workflow.md` Step 4 | Completed | 20261129-091014 | 20261129-091014 | Changed skills/plan-to-implementation-procedure/workflow.md; stale check clean |
| 2 | Run the skill checkers and confirm at most 34853 B | Completed | 20261129-091014 | 20261129-091014 | N/A: documentation-only change; skill and tool checkers (check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync) pass; full suite: 3 baselined git MCP failures only |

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
- **Requirement ID**: `REQ-001` (name the tool as preferred), `REQ-004` (stay within the ceiling)
- **Source issue**: issues/20261127-120101_flowopt003_append-work-items-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-084626_flowopt003_append-work-items-reference.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-085512
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
