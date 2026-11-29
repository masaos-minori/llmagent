## Goal
- Make `skills/plan-to-implementation-procedure/workflow.md` Step 4 name `tools/append_plan_work_items.py` as the preferred way to write the `Work Items Created` rows (direct edit as the fallback), and state what the tool does and does not check, without changing the tool.

## Priority
Medium

## Scope
- **In-Scope**: a Step 4 pointer in `workflow.md`; a new `Step 4: append_plan_work_items.py` section in `workflow-edge.md` holding the comparison and the known refusals; the routing point on the tool's rows in `tools/TOOL_DESCRIPTIONS.md`.
- **Out-of-Scope**: changing the tool or its tests; changing Step 4's checklist semantics.
- **Dependencies**: the tool's parsers refuse the current Plan and procedure formats (see Background); that fix is filed as the Issue flowopt014 (append-work-items-current-formats) and is sequencing only: the fallback in this Plan makes the wording valid before and after the fix. No `Depends on` is recorded.

## Background
- Step 4 "Record the generated documents in the Plan" says "Adding these rows is a direct edit" (`skills/plan-to-implementation-procedure/workflow.md`); no file under `skills/`, `rules/`, `routing.md`, or `prompts/` names the tool (checked in Step 2 with `rg append_plan_work_items`).
- Adversarial verification (Step 2), running the tool with `--dry-run` on a scratch copy of the archived Plan `adrr003` and its procedures, found the tool refuses real data: (1) it compares the backticked `File Path` cell with the document's unbackticked target; (2) it requires `**Release unit**: ... (Phase N)`, which the current documents do not carry; (3) `PATH_RE` omits `skills/`, `rules/`, `prompts/`, `issues/`. These are filed as the Issue named in Scope.
- Comparison with Step 4's checklist (the first Required Change): the tool checks one document per code or standalone row, companion coverage and exclusivity, one target file per document, `Pending` Execution Status, and the phase mapping. It does not run `tools/check_workitem_traceability.py --plan-coverage`, does not check that no file outside `Implementation Target Files` was added, does not update the Plan's `### Execution Status` rows, does not check `Needs confirmation` caveats in `Assumptions`, and reports `Already implemented` / `Partially implemented` rows (no document in this pass) as `rows with no document`.

## Problem
An existing verifying tool is unused, while the workflow instructs an unverified hand edit; and the tool as it stands cannot yet accept a current Plan, so a bare "preferred" would send every run into a refusal.

## Reason for Change
Each Plan repeats a hand-written edit and skips the verification the tool performs.

## Implementation Intent
Name the tool as preferred with the direct edit as the fallback, and put the comparison and the known refusal causes in `workflow-edge.md`, because `workflow.md` has 218 B of headroom.

## Requirements
- `REQ-001`: Step 4 names `tools/append_plan_work_items.py` as the preferred way to write the rows, with the direct edit as the fallback when the tool is unavailable or refuses.
- `REQ-002`: The differences between the tool's checks and Step 4's checklist are stated, and a refusal caused by a coverage finding is not treated as permission to hand-edit.
- `REQ-003`: The tool's rows in `tools/TOOL_DESCRIPTIONS.md` state where the workflow uses it.
- `REQ-004`: The skill checks pass and `workflow.md` stays within its ceiling.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Modify: add a `### Step 4: append_plan_work_items.py` section with the comparison and the known refusal causes | `workflow.md` has 218 B of headroom, so the detail goes to the edge file (11966 B headroom) (checked in Step 3) | `REQ-002`; AC-2 | `tools/check_skill_size.py --headroom` output; last section is `### Final report: full form` (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: replace "Adding these rows is a direct edit." in Step 4 "Record the generated documents in the Plan" with the preferred-tool sentence and a pointer to the edge section | Step 4 instructs a hand edit and names no tool (checked in Step 3) | `REQ-001`, `REQ-004`; AC-1, AC-4 | Step 4 text in the section "Record the generated documents in the Plan"; `Toolchain` list lacks the tool (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the workflow routing point to the tool's two rows | The inventory row and the Work Items row name no consuming workflow step (checked in Step 3) | `REQ-003`; AC-3 | Rows beginning `append_plan_work_items.py` in the inventory table and the Work Items table (checked in Step 3) | `N/A: documentation row, checked by check_tool_descriptions_sync.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure): one row per file, paths in backticks, rows in
implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/append_plan_work_items.py` | The checks to compare with Step 4; not changed (Issue constraint) | `REQ-002` |
| `tests/tools/test_append_plan_work_items.py` | Shows the plan format the tool's tests assume (unbackticked rows) | `REQ-002` |
| `issues/20261127-120101_flowopt003_append-work-items-reference.md` | The source Issue | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): Step 4 in `workflow.md` names `tools/append_plan_work_items.py` as preferred and the direct edit as the fallback when the tool is unavailable or refuses.
- AC-2 (`REQ-002`): `workflow-edge.md` lists each check the tool lacks against Step 4's checklist, the known refusal causes, and that a genuine coverage finding means `Blocked` per Step 4, not a hand edit.
- AC-3 (`REQ-003`): both `tools/TOOL_DESCRIPTIONS.md` rows say the tool is used by `plan-to-implementation-procedure` Step 4.
- AC-4 (`REQ-004`): `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/check_tool_descriptions_sync.py` pass; `workflow.md` is at most 34853 B.

## Tests
- `REQ-001`, `REQ-002`, `REQ-004`: the skill checkers named in AC-4 (no code changes, so no pytest).
- `REQ-002`: the scratch dry-run recorded in Background is the comparison with the manual result; the Issue's "run on a scratch copy" is satisfied by it and is not repeated, since the tool refuses (a manual result has nothing to compare against until the tool fix lands).
- `REQ-003`: `uv run python tools/check_tool_descriptions_sync.py`.

## Documentation Impact
Yes. The workflow step and the tool rows (`REQ-001`, `REQ-003`); `docs/*.md` is not affected.

## Assumptions
- Overlap (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the Plans adrr009 and adrr011; this Plan edits only the two `append_plan_work_items.py` rows, a compatible overlap.
- The Issue's ceiling of 34876 B is stale: `tools/check_skill_size.py --headroom` reports 34853 B (baseline) for `workflow.md` at 34635 B (checked in Step 2).
- Putting the detail in `workflow-edge.md` follows the existing pattern of `workflow.md` ("load `workflow-edge.md` and follow its section"); the Issue's target list gains that file as a Plan decision, because the stated headroom does not fit a comparison.
- A direct edit stays valid after a refusal caused by a parser defect once the Step 4 checklist has been verified by hand; the refusal cause is read from the tool's findings.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the earlier-pass row case (`Already implemented`) should be skipped or refused by the tool | Owner decision on the tool's contract | `issues/20261129-084626_flowopt014_append-work-items-current-formats.md` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Modify | Low: read only when Step 4 or the final report loads it | N/A | N/A | not applicable (rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: the instructions every procedure pass follows | N/A | N/A | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: inventory text | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: 3 target rows, no interface or schema change.
- `workflow.md` Step 4 replaces "Adding these rows is a direct edit." (35 B) with one sentence of at most 253 B: the preferred command `uv run python tools/append_plan_work_items.py {prefix} {plan_path}`, the fallback, and the pointer to the edge section.
- The edge section holds: the checks the tool has, the five it lacks (see Background), the three known refusal causes, and the rule that a coverage finding that is real is `Blocked` per Step 4 while a parser refusal allows the direct edit.
- Predictable fallout check (Step 3): module size not affected (no code); skill size: recorded above (`workflow.md` 218 B headroom, edge file 11966 B headroom); pinned counts: not affected (`rg "plan-to-implementation-procedure/workflow" tests/` finds no size or count assertion on these files); tool inventory: not affected (no tool added or removed; the row text only changes); generated blocks: not affected (no generated-reference domain).

## Implementation steps
1. **Phase 1: Edge section (`REQ-002`)**
   - [ ] Add `### Step 4: append_plan_work_items.py` to `skills/plan-to-implementation-procedure/workflow-edge.md` (`REQ-002`).
2. **Phase 2: Step 4 pointer (`REQ-001`, `REQ-004`)**
   - [ ] Replace the hand-edit sentence in `skills/plan-to-implementation-procedure/workflow.md` with the preferred-tool sentence, within 218 B of net growth (`REQ-001`, `REQ-004`).
3. **Phase 3: Tool rows (`REQ-003`)**
   - [ ] Add the routing point to both rows of `tools/TOOL_DESCRIPTIONS.md` (`REQ-003`).
4. **Phase 4: Validation (`REQ-004`)**
   - [ ] Run the skill checkers and `tools/check_tool_descriptions_sync.py`; no deploy step, since no `scripts/` or `config/` file changes (`REQ-004`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Size and reference checks | `uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py` | exit 0; at most 34853 B |
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Same checks | same commands | exit 0 |
| `tools/TOOL_DESCRIPTIONS.md` | Inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | exit 0 |

## Risks
- **Risk**: the edge section's known-refusal list goes stale when the tool is fixed → **Mitigation**: the section names the Issue that fixes it and is marked as the state on 2026-11-29; the follow-up Issue's acceptance includes updating it.
- **Risk**: "preferred" sends every run into a refusal until the tool is fixed → **Mitigation**: the fallback is explicit and the refusal causes are listed, so a run recognizes them at once.
- **Risk**: the Step 4 sentence exceeds the 218 B headroom → **Mitigation**: Phase 2 measures with `tools/check_skill_size.py --headroom`; the edge section absorbs any overflow.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edge section | Completed | — | 20261129-091032 |  |
| 2 | Step 4 pointer | Completed | — | 20261129-091032 |  |
| 3 | Tool rows | Completed | — | 20261129-091032 |  |
| 4 | Validation | Completed | — | 20261129-091100 | skill checkers and check_tool_descriptions_sync pass; full suite: only the 3 baselined git MCP failures |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-085512_01_skills_plan-to-implementation-procedure_workflow-edge.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-085512_02_skills_plan-to-implementation-procedure_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261129-085512_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120101_flowopt003_append-work-items-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-084626
- **Evidence revision**: 5df08bc1799c1895f0b76204611c44982d4048dc
- **Related target files**: `skills/plan-to-implementation-procedure/workflow-edge.md`, `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes 1; Background comparison (scratch dry-run) | `skills/plan-to-implementation-procedure/workflow-edge.md` | 1 | AC-2 | Skill checkers | Confirmed by repository evidence |
| REQ-001 | Required Changes 2 | `skills/plan-to-implementation-procedure/workflow.md` | 2 | AC-1 | Skill checkers | Explicit in issue |
| REQ-004 | Acceptance Criteria 3; Constraints | `skills/plan-to-implementation-procedure/workflow.md` | 2, 4 | AC-4 | Skill checkers | Derived from confirmed evidence |
| REQ-003 | Required Changes 3 | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-3 | `check_tool_descriptions_sync.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-085512 -->