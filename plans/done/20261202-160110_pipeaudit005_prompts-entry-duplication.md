## Goal
- Reduce the three pipeline entry prompts to a role line and a pointer to the skill and workflow that own the steps, so each fact about a step has one owner. This removes a rule in `prompts/01_issue-to-plan.md` that contradicts its workflow and that outranks it, and keeps every reference to the prompts valid.

## Priority
Low

## Scope
- **In-Scope**: rewrite `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, and `prompts/03_implementation.md` as pointer-only entry prompts; retarget the one step-level citation of a prompt in `routing.md`; record the disposition of the two rules that exist only in a prompt.
- **Out-of-Scope**: the `SKILL.md` Phase overview tables (kept unchanged), the other prompts (`04` to `08`) and `prompts/document-sync-governance-review.md`, `prompts/05_skills.md`, any change of workflow behavior or step order, the citation fixes of the skill-citation Plan (pipeaudit001), and the Step 0 load reduction (pipeaudit004).
- **Dependencies**: The Plan for the skill-citation issue (pipeaudit001) retargets the "Out of Scope" pointers of the same three prompts; this Plan rewrites those files afterwards, so it waits for that phase. The Plans for the batch-generator, tool-reference, and Step 0 issues do not touch these files.
  - **Depends on**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md | phase 2 | the entry-prompt scope pointers are corrected there first; this Plan then rewrites the same three files

## Background
Verified against master on 2026-12-02 (checked in Step 2 and Step 3):
- The three prompts total 12136 B (6156, 2859, 3121). Each has the blocks Workflow position, Allowed file operations, Shared Rules, Repository Tool Usage, Out of scope, then Tasks. Most blocks say "see `skills/<skill>/workflow.md` <section>"; the Tasks of `prompts/02_plan-to-implementation-procedure.md` and `prompts/03_implementation.md` are "Follow `workflow.md` Step N in full" for each step.
- `rules/ai-execution.md` Instruction Precedence ranks entry-point prompts above workflow procedures, so any rule a prompt restates overrides the workflow's own rule.
- `prompts/01_issue-to-plan.md` has two prompt-only items. (1) A step titled "Check for existing plans" that says to dedup by filename glob on the Issue's ID, and to check `plans/done/` when only a timestamp exists; the workflow's Step 1b says the opposite: the check is content-based (the Issue path in a Plan's Traceability) because Plan filenames carry the Plan's own timestamp. That step also tells the AI to follow the workflow's Step 2, which is the claim-assessment step, so the prompt has two steps numbered 2. (2) An "Evidence gap handling" rule that classifies a gap as Blocking or Non-blocking and reports `Evidence Gap: {specific item}`; its substance is in the workflow's Step 2 (an item `Needs confirmation` carries forward) and Step 6 (a Blocking Unknown stops the cycle), and the label `Evidence Gap:` appears nowhere else in the repository outside archived work items.
- Only one citation of a prompt's step exists outside the prompts: `routing.md` ("Document workflow directories", the `issues/` row) says unresolved unknowns and risks are filed "automatically by `prompts/01_issue-to-plan.md` Step 6". `routing.md`, `templates/plan.md`, and `templates/requirement-traceability.md` also cite the prompt files by name only. No tool or test reads a prompt's headings.
- `prompts/05_skills.md` lists `prompts/*.md` as entry-point prompts to audit for restated content "the same as any skill file"; it prescribes no block structure for them.
- The `SKILL.md` Phase overview tables restate the step goals (1864, 935, 1143 B); no instruction cites them by name. They are kept in this Plan.
- Headroom is large for all four files (14 to 17 KB for the prompts, 8536 B for `routing.md`).

## Problem
A change to a step must be made in the prompt, the `SKILL.md` table, and the `workflow.md` heading, and the copies drift: one prompt now contradicts its workflow, and because prompts outrank workflows the stale rule wins. Two entry points also let an AI load both the prompt and the skill for one cycle.

## Reason for Change
Maintenance cost, a recurring token cost, and one concrete contradiction. Low priority: no wrong action is recorded, but the contradiction is a latent one.

## Implementation Intent
- One owner per fact: the workflow owns the steps; the prompt, kept at the owner's decision, is only an entry pointer with the role line.
- No prompt-only rule survives: the filename-glob dedup rule is removed because the workflow contradicts it, and the `Evidence Gap:` rule is removed because its substance is in Steps 2 and 6 of the workflow.
- Keep the prompt file names, so `routing.md` and the templates stay valid; fix the one step-level citation.

## Requirements
- `REQ-001`: In `routing.md`, the `issues/` row of "Document workflow directories" cites `skills/issue-to-plan/workflow.md` Step 6 instead of the step of the prompt.
- `REQ-002`: `prompts/01_issue-to-plan.md` is rewritten to the role line and a pointer naming `skills/issue-to-plan/SKILL.md` and `skills/issue-to-plan/workflow.md` Steps 0 to 10 in order, one Issue at a time; it restates no step rule, and contains neither the filename-glob dedup step nor the `Evidence Gap:` rule.
- `REQ-003`: `prompts/02_plan-to-implementation-procedure.md` is rewritten the same way for `skills/plan-to-implementation-procedure/SKILL.md` and `workflow.md` Steps 0 to 4.
- `REQ-004`: `prompts/03_implementation.md` is rewritten the same way for `skills/code-implementation/SKILL.md` and `workflow.md` Steps 0 to 7, with one pointer line each for Rollback on Failure and Final Report.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 checks passed on 2026-12-02: `tools/check_workitem_structure.py`, `tools/audit_plan_target_paths.py`; every row is `Verified`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `routing.md` | Modify: retarget the one step-level citation of a prompt | The citation names a step heading that the rewrite removes | REQ-001 / AC-1 | The `issues/` row cites `prompts/01_issue-to-plan.md` Step 6; `rg` finds no other step-level citation of prompts 01 to 03 outside the prompts; headroom 8536 B (checked in Step 3) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/01_issue-to-plan.md` | Modify: reduce to role line and pointer; drop the contradicted dedup step and the `Evidence Gap:` rule | Restated and stale content that outranks the workflow | REQ-002 / AC-2, AC-5 | 6156 B; the "Check for existing plans" step contradicts `skills/issue-to-plan/workflow.md` Step 1b; the prompt has two steps numbered 2 (checked in Step 2) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/02_plan-to-implementation-procedure.md` | Modify: reduce to role line and pointer | Restated blocks duplicate the workflow | REQ-003 / AC-3 | 2859 B; the Tasks block is a step-by-step "Follow workflow Step N in full" list (checked in Step 2) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |
| `prompts/03_implementation.md` | Modify: reduce to role line and pointers | Restated blocks duplicate the workflow | REQ-004 / AC-4 | 3121 B; Tasks block, Rollback on failure, and Final Report are pointers to the workflow and its edge file (checked in Step 2) | N/A: instruction text; checked by `tools/check_skills_references.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/issue-to-plan/workflow.md` | Owner of the steps the prompt points to; Step 1b and Step 6 are the sections the contradiction and the routing citation concern | REQ-001, REQ-002 |
| `skills/plan-to-implementation-procedure/workflow.md` | Owner of Steps 0 to 4 | REQ-003 |
| `skills/code-implementation/workflow.md` | Owner of Steps 0 to 7 and Final Report | REQ-004 |
| `skills/code-implementation/workflow-edge.md` | Owner of Rollback on Failure | REQ-004 |
| `prompts/05_skills.md` | Confirms the prompts are audited for restated content and have no prescribed block structure | REQ-002, REQ-003, REQ-004 |
| `rules/ai-execution.md` | Instruction Precedence ranks entry-point prompts above workflows | REQ-002 |
| `tools/check_skill_size_baseline.txt` | Confirms no covered file is near its ceiling | REQ-002, REQ-003, REQ-004 |

## Acceptance Criteria
- AC-1 (REQ-001): `routing.md` cites the workflow step, not a prompt step, and no step-level citation of a prompt remains in `routing.md`, `templates/`, `rules/`, or `skills/`.
- AC-2 (REQ-002): `prompts/01_issue-to-plan.md` names the skill, the workflow, and the step range, and restates no step rule; the filename-glob dedup step and the `Evidence Gap:` rule are absent.
- AC-3 (REQ-003): `prompts/02_plan-to-implementation-procedure.md` names the skill, the workflow, and Steps 0 to 4, and restates no step rule.
- AC-4 (REQ-004): `prompts/03_implementation.md` names the skill, the workflow, Steps 0 to 7, Rollback on Failure, and Final Report, and restates no step rule.
- AC-5 (REQ-002): the change description records the disposition of the two prompt-only items (the glob rule removed as contradicted by Step 1b, the `Evidence Gap:` rule removed as covered by Steps 2 and 6) and the before and after bytes of the three prompts.
- AC-6 (REQ-001 to REQ-004): `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, and `uv run python tools/check_skill_size.py` pass, and no ceiling is raised.

## Tests
- `REQ-001` to `REQ-004`: instruction-text edits are checked by `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/check_skill_size.py`; no unit test applies.
- A read-through of each rewritten prompt against its workflow confirms that every step range is named and no rule is restated.

## Documentation Impact
N/A: no `docs/*.md` change. The affected documents are the entry prompts and `routing.md`, listed as target rows.

## Assumptions
- The owner decided to keep the prompts as short pointers, not to retire them, so the file names and their references in `routing.md` and the templates stay.
- The `SKILL.md` Phase overview tables stay unchanged: the owner's decision concerns the prompts, and no instruction cites the tables.
- The `Evidence Gap:` rule is removed, not moved: its substance (classify a gap, carry a non-blocking one forward, stop on a blocking one) is in Steps 2 and 6 of the workflow, and the label has no consumer. The filename-glob dedup rule is removed, not moved: moving it would reintroduce the contradiction with Step 1b.
- Overlap judgment (Step 8b): the three prompts are also targets of the skill-citation Plan (pipeaudit001), a sequencing dependency recorded as the `Depends on` bullet above; the Plan edits the pointer lines of the same files, and this Plan rewrites the files after it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a person or automation outside the repository relies on the prompts' step list as a checklist | Usage records of the prompts | The owner chose to keep the prompts as pointers; the workflow headings carry the same step names, so a checklist can be read from there | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `routing.md` | Modify | Medium | 16 | High (97% single author) | not applicable (not rsynced) |
| `prompts/01_issue-to-plan.md` | Modify | Medium | 1 | High (90% single author) | not applicable (not rsynced) |
| `prompts/02_plan-to-implementation-procedure.md` | Modify | Low | 1 | High (91% single author) | not applicable (not rsynced) |
| `prompts/03_implementation.md` | Modify | Low | 2 | High (90% single author) | not applicable (not rsynced) |

## Design
Path B (more than three files). Analysis recorded in this cycle:
- Architecture and dependency graph: all four targets are Markdown instruction files with no import relation. References into the three prompts are by file name from `routing.md`, `templates/plan.md`, and `templates/requirement-traceability.md`, and by one step-level citation in `routing.md`. `tools/check_skills_references.py` and `tools/check_skills_heading_cycles.py` read the prompts as sources; neither depends on a prompt heading.
- Target shape of each prompt: the existing role line (for example "You are a senior software architect, requirements analyst, and planning specialist."), then two to four sentences: the skill and workflow files that own the steps, the step range to run in order and one target at a time, and the pointer lines the prompt keeps (`prompts/03_implementation.md` also names Rollback on Failure in the edge file and Final Report in the workflow). No Workflow position, Allowed file operations, Shared Rules, Repository Tool Usage, Out of scope, or per-step Tasks blocks remain; the workflows own those. The expected size is under 1 KB per prompt.
- Compatibility: file names are unchanged; the only broken citation (`routing.md` Step 6) is fixed in the first phase. Reversibility: easy (revert the commit).
- Predictable fallout check (recorded per `workflow-edge.md`): module size: no Python file changes; skill size: the four files shrink or change by a few bytes and have headroom; pinned counts: none; tool inventory: no tool change; generated blocks: none.
- Historical analysis (30 days): `routing.md` 16 commits, `prompts/03_implementation.md` 2, `prompts/02_plan-to-implementation-procedure.md` 1, `prompts/01_issue-to-plan.md` 1. The high churn of `routing.md` means the one-line edit must be made against current content.
- Operational dependency inspection and persisted schema check: not applicable.
- Validation quality baseline: N/A: no Python target. Diff coverage: N/A: no target row is under `scripts/`.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Retarget the routing citation**
   - [ ] In `routing.md`, cite the workflow's Step 6 instead of the prompt's Step 6 in the `issues/` row (REQ-001)
2. **Phase 2: Rewrite the three entry prompts**
   - [ ] Rewrite `prompts/01_issue-to-plan.md` as role line and pointer, and record the disposition of its two prompt-only items (REQ-002)
   - [ ] Rewrite `prompts/02_plan-to-implementation-procedure.md` as role line and pointer (REQ-003)
   - [ ] Rewrite `prompts/03_implementation.md` as role line and pointers (REQ-004)
3. **Phase 3: Verification** (no deployment: no `scripts/` or `config/` file changes; hand-off to `git-commit-and-sync`)
   - [ ] Run `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, `uv run python tools/check_skill_size.py`, a search for step-level citations of the prompts, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Four instruction files | Consistency | `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py` | No findings |
| Four instruction files | Size | `uv run python tools/check_skill_size.py` | No ceiling raised |
| `routing.md` and prompts | Citation search | `rg -n "prompts/0[123]_[a-z_-]+[.]md.? Step" routing.md templates rules skills` | No step-level citation of a prompt remains |
| All target files | Gate | `uv run python tools/run_validation_gates.py` | No `Fail` or `Blocked` |

## Risks
- **Risk**: an AI that started from a prompt loses a rule that existed only there → **Mitigation**: the two prompt-only items were identified by comparison and dispositioned in Design (one contradicted, one covered by the workflow); the executor repeats the comparison for the final text before deleting any block.
- **Risk**: `routing.md` has high churn, so a concurrent edit conflicts with the one-line change → **Mitigation**: edit only the `issues/` row and re-read the file immediately before the edit.
- **Risk**: the rewrite lands before the skill-citation Plan's prompt phase and the two edits conflict → **Mitigation**: the `Depends on` bullet makes this Plan wait for that phase.
- **Risk**: the step-to-row mapping tools read only backticked paths that contain a slash (`tools/generate_requirement_traceability.py` and the Plan step update), so the root-level `routing.md` is not mapped to Phase 1 by them → **Mitigation**: the Requirement Traceability row names Phase 1 by hand, and `plan-to-implementation-procedure` Step 4 treats Phase 1 as a step to confirm manually (its documented rule for a step whose rows the tool cannot map).
- **Risk**: a person relies on the prompt step list as a checklist → **Mitigation**: the workflow headings carry the same names (UNK-01).

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the routing citation | Completed | — | 20261202-165510 |  |
| 2 | Rewrite the three entry prompts | Completed | — | 20261202-165500 |  |
| 3 | Verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-161849_01_routing.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261202-161849_02_prompts_01_issue-to-plan.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161849_03_prompts_02_plan-to-implementation-procedure.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261202-161849_04_prompts_03_implementation.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261202-153149_pipeaudit005_prompts-entry-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-160110
- **Evidence revision**: e611c12eb5826cef9b701f29ad33a339dea1fc3b
- **Related target files**: `routing.md`, `prompts/01_issue-to-plan.md`, `prompts/02_plan-to-implementation-procedure.md`, `prompts/03_implementation.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Background (routing citation) and Required Changes (update routing) | `routing.md` | 1 | AC-1 | Validation plan: consistency and citation search rows | Confirmed by repository evidence |
| REQ-002 | Issue Background (contradiction) and Required Changes (shrink, no prompt-only rule lost) | `prompts/01_issue-to-plan.md` | 2 | AC-2, AC-5 | Validation plan: consistency and size rows | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (shrink) | `prompts/02_plan-to-implementation-procedure.md` | 2 | AC-3 | Validation plan: consistency and size rows | Explicit in issue |
| REQ-004 | Issue Required Changes (shrink) | `prompts/03_implementation.md` | 2 | AC-4 | Validation plan: consistency and size rows | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-161849 -->
