## Goal
- Add the workflow routing point to both `append_plan_work_items.py` rows of `tools/TOOL_DESCRIPTIONS.md` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `tools/TOOL_DESCRIPTIONS.md` only.

## Assumptions
- The two rows are the inventory table row and the Work Items table row; `rg -n '^\| `append_plan_work_items.py`' tools/TOOL_DESCRIPTIONS.md` finds exactly those two.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: only the two flowopt Issue files changed, both outside this row's evidence).
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap (recorded in the Plan's `Assumptions`).

## Design decisions
- Append one clause to each row's last description cell; no new row, so no inventory count changes.
- Do not name the Issue path in the row; say the tool is used by `plan-to-implementation-procedure` Step 4 and that a refusal on a current-format Plan is covered in `workflow-edge.md`.

## Alternatives considered
N/A: wording-only change; the alternative placement (all text in `workflow.md`) does not fit its 218 B headroom.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
Edit the two table rows in place.

### Method
Inventory row: append `; used by `plan-to-implementation-procedure` Step 4` before the closing pipe, keeping the existing `see the Work Items section below`. Work Items row: append a sentence before the usage cell: `Used by `skills/plan-to-implementation-procedure/workflow.md` Step 4 (preferred over a hand edit); `workflow-edge.md` lists the checks it lacks and its known refusals.`

### Details
Match each row by its unique start; do not touch adrr009 or adrr011 rows (parallel Plans edit the same file).

## Compatibility considerations
N/A: documentation text; no consumer parses the added clause (`tools/check_tool_descriptions_sync.py` reads the tool name column only).

## Security considerations
N/A: instruction text only, no code or data path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py`.
- `uv run python tools/check_docs_structure.py` is not applicable (`tools/` file); `rules/tool-gates.md` lists the sync checker for this edit.

## Completion criteria
Both rows state the workflow use; the sync checker exits 0.

## Out of Scope
- Changing `tools/append_plan_work_items.py` or its tests (Issue constraint; the fix is tracked as flowopt014).
- Any file other than the target.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two `append_plan_work_items.py` rows | Completed | 20261129-091014 | 20261129-091014 | Changed tools/TOOL_DESCRIPTIONS.md; stale check clean |
| 2 | Run `tools/check_tool_descriptions_sync.py` | Completed | 20261129-091014 | 20261129-091014 | N/A: documentation-only change; skill and tool checkers (check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync) pass; full suite: 3 baselined git MCP failures only |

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
- **Requirement ID**: `REQ-003` (state where the workflow uses the tool)
- **Source issue**: issues/20261127-120101_flowopt003_append-work-items-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-084626_flowopt003_append-work-items-reference.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-085512
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
