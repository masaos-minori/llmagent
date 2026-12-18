## Goal
- Audit the three pipeline `workflow.md` files against `rules/ai-execution.md` and `rules/workflow-lifecycle.md` for restated rules, list each restatement with its location, the rule it repeats, and its size, let the owner decide per item, and apply only the approved removals without changing any rule's meaning, recording the size reduction.

## Priority
Low

## Scope
- **In-Scope**: the restatement list (location, repeated rule, bytes, proposed action: remove, point to the rule, or keep with a reason) for `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, and `skills/code-implementation/workflow.md`; the owner's decision per item, recorded before any edit; the approved removals; the re-recorded ceiling rows of `tools/check_skill_size_baseline.txt`; the recorded total size reduction.
- **Out-of-Scope**: editing `rules/*.md`; editing any tool; the quick-reference cards (wfimp011); the section-limited Plan read (wfimp009); the `workflow-edge.md` and `workflow-path-b.md` files (the Issue names the three `workflow.md` files); any removal the owner does not approve.
- **Dependencies**: N/A: none blocking. The Plans for wfimp009 (Step 2 text of the procedure workflow) and wfimp011 (cards derived from the workflows) are related by title: they touch other lines of the same files, and the card Plan is recommended after this one so its cards quote the final text; the earlier wfimp003 marker-guidance Issue that edited the same file is implemented and archived.

## Background
- Sizes now: `skills/issue-to-plan/workflow.md` 39977 B (ceiling row 40003 B in `tools/check_skill_size_baseline.txt:27`), `skills/plan-to-implementation-procedure/workflow.md` 31214 B (row 31214, after the wfimp009 Step 2 change), `skills/code-implementation/workflow.md` 41462 B (row 41462, line 20). `MUST NOT` counts: 34, 22, and 28; `MUST` counts: 47, 27, and 28.
- Measured in Step 3 of this cycle, with a sentence-level scan of the three workflows and the two rules (sentences of 80 characters or more, word-set overlap):
  - Workflow against rules: only two sentences overlap a rule sentence at 70% or more, both already cite the rule they echo (`rules/ai-execution.md` Tool Usage at `skills/issue-to-plan/workflow.md`; `rules/workflow-lifecycle.md` Plan Amendment Approval Classes at `skills/code-implementation/workflow.md`), and both state a condition of the workflow, not the rule text. The Issue's premise, that the workflows restate the two rules, is supported only weakly at sentence level; a paraphrase cannot be found by a script, so the implementation step still reads the three workflows against the two rules.
  - Across the workflows: 13 sentence pairs overlap at 60% or more, none inside one file: the "Exit 1 (a re-verify signal, not a defect)" sentence (123 B) at `skills/plan-to-implementation-procedure/workflow.md` line 190 and `skills/code-implementation/workflow.md` line 295; the "This cycle is complete when, and only when" paragraph (about 387 B) at `skills/issue-to-plan/workflow.md` line 635, `skills/plan-to-implementation-procedure/workflow.md` line 445, and `skills/code-implementation/workflow.md` line 569; the pointer sentences "Apply `rules/ai-execution.md` Context Reading ..." (lines 62 and 91, 70 and 91, 90 and 185), "Sequential Target Processing (Base)" (lines 49, 63, 75), and "Correction-and-Recheck Cycle Bound" (lines 178, 204, 307). Together about 3.5 KB over 16 occurrences.
- Each workflow is loaded alone for its cycle, so a cross-skill repeat is a self-containment choice, not a rule restatement; removing one would add a load of another skill's file or a pointer to a rule section.

## Problem
- Text that a rule already owns is read again in each workflow, which costs tokens each cycle and can drift from the rule.

## Reason for Change
- The workflows are the largest recurring inputs (30 to 41 KB each), and a restated rule that drifts from its owner misleads.

## Implementation Intent
- Produce the list from a full read of the three workflows with the two rules, using the measured clusters as the starting points; classify each item; ask the owner per item; apply only approved removals, replacing a removed rule text by the rule's section name where the reader needs the pointer; re-record the baseline rows.

## Requirements
- `REQ-001`: The restatement list exists, with for each item the file and line, the rule file and section it repeats (or the other workflow for a cross-workflow repeat), the size in bytes, and the proposed action (`remove`, `point`, or `keep` with a reason); it covers the three workflows against both rules and the measured cross-workflow clusters, and its total bytes are stated.
- `REQ-002`: The owner's decision for each item is recorded in the Execution Status notes before any workflow file is edited; an item without a decision is not edited; if no item is approved, no workflow file changes and the Plan ends with the list and the decision recorded.
- `REQ-003`: Each approved removal keeps the rule's meaning: the removed sentence's MUST-level statements exist in the cited rule section (or the other workflow it points to), and the workflow keeps a pointer where a reader acts on the rule; the count of `MUST` and `MUST NOT` statements removed from a workflow is listed with the rule section that still carries each.
- `REQ-004`: The size change of each workflow is recorded (before and after bytes, total reduction), and the ceiling row of each shrunk workflow in `tools/check_skill_size_baseline.txt` is set to the new size in the same change.
- `REQ-005`: After the edits `uv run python tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify: remove or replace by a pointer the restatements the owner approves | The cluster scan found the cycle-completion paragraph (line 635) and the pointer sentences (lines 49, 62, 91, 178) repeated in the other workflows | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; AC-1 to AC-5 | 39977 B, ceiling row 40003 at `tools/check_skill_size_baseline.txt:27`; clusters at the cited lines (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: the same for the approved items | Lines 63, 70, 91, 190, 204, and 445 are cluster members | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; AC-1 to AC-5 | 31214 B, ceiling row 31214 at line 37 (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `skills/code-implementation/workflow.md` | Modify: the same for the approved items | Lines 75, 90, 185, 295, 307, and 569 are cluster members | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; AC-1 to AC-5 | 41462 B, ceiling row 41462 at line 20 (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: set the ceiling row of each shrunk workflow to its new size | A shrink must tighten the row in the same change (the Plan template's baseline rule); the issue-to-plan row (40003) is already 26 B above the file | `REQ-004`, `REQ-005`; AC-4, AC-5 | Rows at lines 20, 27, and 37 (checked in Step 3); `tools/check_skill_size.py` reports a stale ceiling | `tools/check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/ai-execution.md` | The rule file the list compares against (Context Reading, Tool Usage, Sequential Target Processing, Archival Move); not modified | `REQ-001`, `REQ-003` |
| `rules/workflow-lifecycle.md` | The rule file with Correction-and-Recheck Cycle Bound, Plan Amendment Approval Classes, and the Freeze criteria; not modified | `REQ-001`, `REQ-003` |
| `tools/check_skill_size.py` | The size gate; not modified | `REQ-004`, `REQ-005` |
| `tools/check_skills_references.py` | Verifies that a pointer kept or added still resolves; not modified | `REQ-005` |
| `tools/check_skills_heading_cycles.py` | Detects a heading-reference cycle a new pointer could create; not modified | `REQ-005` |

## Acceptance Criteria
- AC-1 (`REQ-001`): The list is recorded in the Execution Status notes with file, line, repeated rule, bytes, and action for every item, and states the total bytes.
- AC-2 (`REQ-002`): Each item has a recorded decision; `git diff --stat` shows edits only in files that hold an approved item.
- AC-3 (`REQ-003`): For each approved removal the notes name the rule section that still carries every MUST-level statement removed, and a read of the diff finds no meaning change.
- AC-4 (`REQ-004`): The notes record per-file and total byte reductions; `uv run python tools/check_skill_size.py` reports no stale ceiling.
- AC-5 (`REQ-005`): The four commands of the requirement exit 0.

## Tests
- `REQ-001`, `REQ-002`: review of the recorded list and decisions (no code).
- `REQ-003`: a line-by-line diff review against the cited rule sections.
- `REQ-004`, `REQ-005`: the size checker, the reference and heading-cycle checkers, and the validation gates. No Python changes, so no new unit test.

## Documentation Impact
- `N/A: the changes are the workflow texts themselves`; no `docs/*.md` describes them.

## Assumptions
- Step 3a (2026-12-18, plan-to-implementation-procedure): the cited lines of the 16 cluster members still hold; the procedure workflow grew from 30824 B to 31214 B through the wfimp009 Step 2 change, so its ceiling row is 31214. The owner decision was taken by recommendation (the owner asked for the recommended option when a decision is needed): approve the one `point` item (the next-target tail of the three cycle-completion paragraphs, which Multi-file processing already states) and keep every pointer sentence and the tool-semantics sentence, each with its reason; the procedures record this decision before any edit.
- The owner's decision per item is a step of the implementation (Execution Status step 2), because the Issue's constraint is "edits only after the owner's review"; planning is not blocked by it (UNK-01 is not blocking). The recommended proposals, applied when the owner has no preference, are: `keep` the self-containment repeats across skills (the "This cycle is complete" paragraph and the Exit 1 sentence), `point` where a sentence repeats a rule section's text, and `remove` only a sentence whose rule is already cited in the same Step.
- A pointer sentence of the form "Apply `rules/... ` {section}" is itself a pointer to the rule and not a restatement; it is listed only when the same pointer is repeated in one workflow.
- The expected reduction is small (at most about 1 KB per workflow on the measured clusters, and zero if the owner keeps them); this is an estimate, recorded as such, and the actual reduction is recorded in step 3.
- Overlap judgment (Step 8b): the Plan for wfimp009 edits Step 2 of the procedure workflow and its ceiling row; this Plan edits other lines of the same file and the same baseline file; whichever lands later re-reads the row value before recording. Compatible, no ordering needed beyond that.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which items the owner approves | The owner's decision | Execution Status step 2 asks per item and records the answer; none approved is a valid end | False |
| UNK-02 | How much paraphrased restatement exists | A script finds only near-verbatim overlap (2 workflow-rule sentences, 13 cross-workflow pairs) | Step 1 reads the three workflows against the two rules and records the result, including "none found" for a section | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow.md` | Modify | Medium: read by every `issue-to-plan` cycle | 23 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: read by every procedure cycle | 20 | High (100% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: read by every implementation cycle | 20 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: ceiling rows | 15 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: 4 target rows. No public or runtime interface changes and no schema change; documentation-only.
- Architecture and dependency graphing: the workflows are read by the three skills and by the checkers `check_skill_size.py`, `check_skills_references.py`, and `check_skills_heading_cycles.py`; a removed text must not leave a dangling `Step N` or heading reference (the reference checkers run in the validation plan). `rg` for the removed phrases over `skills/`, `rules/`, `prompts/`, and `tests/` is part of step 3.
- Historical analysis: churn per file in Affected areas (30 days; the workflows are among the most edited files, so the baseline value is re-read just before the edit).
- Chosen approach: list first, decision second, edit third, as three Execution Status steps, so that the Issue's owner gate is a Plan step and not an assumption.
- Alternatives not chosen: (a) removing the measured clusters now: it decides for the owner and breaks per-skill self-containment; (b) a new checker for restatement: out of scope (no tool change) and not decidable on prose; (c) merging the cluster text into one shared rules paragraph: edits a rule, out of scope.
- Predictable fallout check (checked in Step 3): skill size ceilings: all three workflows are baselined (rows at lines 20, 27, 37), a shrink tightens the rows (target row 4); no Python module changes; no tool inventory change; pinned counts: `rg` over `tests/` for the cluster phrases finds none (checked in Step 3); consumer scan: not applicable, no symbol changes.
- Validation baseline: `N/A: no Python target`.

## Implementation steps
1. **Phase 1: Restatement list**
   - [ ] Read `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, and `skills/code-implementation/workflow.md` against the two rule files, classify each item, and record the list in the notes (`REQ-001`; `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`)
2. **Phase 2: Owner decision**
   - [ ] Present the list and record the owner's decision per item before any edit; an item without a decision is not edited (`REQ-002`; `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`)
3. **Phase 3: Approved removals**
   - [ ] Apply the approved removals and pointers, `rg` the removed phrases for dangling references, and record the per-file bytes (`REQ-003`, `REQ-004`; `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`)
4. **Phase 4: Baseline and verification**
   - [ ] Set the ceiling rows of the shrunk workflows, then run `uv run python tools/check_skill_size.py`, `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py`, and `uv run python tools/run_validation_gates.py`; no deploy step: no `scripts/` or `config/` file changes (`REQ-004`, `REQ-005`; `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| three `workflow.md` files | Review and `rg` | `git diff` per file; `rg -F` for each removed phrase over `skills/`, `rules/`, `prompts/`, `routing.md`, and `tests/` | No meaning change; no dangling reference |
| three `workflow.md` files | Static | `uv run python tools/check_skills_references.py`, `uv run python tools/check_skills_heading_cycles.py` | Exit 0 |
| `tools/check_skill_size_baseline.txt` | Static | `uv run python tools/check_skill_size.py` | Exit 0, no stale ceiling |
| all target files | Gates | `uv run python tools/run_validation_gates.py` | Exit 0 |

## Risks
- **Risk**: A removal drops a rule a reader acts on and nothing else states it → **Mitigation**: REQ-003 requires the carrying rule section to be named per removal; the owner approves each item first; self-containment repeats default to `keep`.
- **Risk**: The workflows are edited by other Plans in the meantime, so the line numbers and ceiling rows move → **Mitigation**: the implementation re-reads the line and the baseline row before each edit; the list records the phrase, not only the line.
- **Risk**: The audit finds nothing worth removing and the Plan changes no file → **Mitigation**: that is a valid end (REQ-002); the list and decisions are the recorded result.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Restatement list over the three workflows | Completed | — | — |  |
| 2 | Owner decision per item | Completed | — | — |  |
| 3 | Approved removals | Completed | — | 20261218-151311 |  |
| 4 | Baseline rows and verification | Completed | — | 20261218-151311 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-144600_01_skills_issue-to-plan_workflow.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261218-144600_02_skills_plan-to-implementation-procedure_workflow.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261218-144600_03_skills_code-implementation_workflow.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261218-144600_04_tools_check_skill_size_baseline.txt.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195124_wfimp013_workflow-restatement-audit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-131544
- **Evidence revision**: 5363e7fda7dcbdabdbf3743b70284d43c0e66c6f
- **Related target files**: `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Implementation Intent, Required Changes (restatement list), Acceptance Criteria (locations and sizes); scan of the three workflows against the two rules | `skills/issue-to-plan/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes (owner decision per item), Constraints (edits only after the owner's review) | `skills/issue-to-plan/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-003 | Issue: Constraints (no removal that changes a rule's meaning) | `skills/issue-to-plan/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-004 | Issue: Acceptance Criteria (total size reduction recorded); `tools/check_skill_size_baseline.txt:20,27,37` | `skills/issue-to-plan/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue: Implementation Intent, Required Changes (restatement list), Acceptance Criteria (locations and sizes); scan of the three workflows against the two rules | `skills/plan-to-implementation-procedure/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes (owner decision per item), Constraints (edits only after the owner's review) | `skills/plan-to-implementation-procedure/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-003 | Issue: Constraints (no removal that changes a rule's meaning) | `skills/plan-to-implementation-procedure/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-004 | Issue: Acceptance Criteria (total size reduction recorded); `tools/check_skill_size_baseline.txt:20,27,37` | `skills/plan-to-implementation-procedure/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue: Implementation Intent, Required Changes (restatement list), Acceptance Criteria (locations and sizes); scan of the three workflows against the two rules | `skills/code-implementation/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Required Changes (owner decision per item), Constraints (edits only after the owner's review) | `skills/code-implementation/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-003 | Issue: Constraints (no removal that changes a rule's meaning) | `skills/code-implementation/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Explicit in issue |
| REQ-004 | Issue: Acceptance Criteria (total size reduction recorded); `tools/check_skill_size_baseline.txt:20,27,37` | `skills/code-implementation/workflow.md` | 1, 2, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Acceptance Criteria (total size reduction recorded); `tools/check_skill_size_baseline.txt:20,27,37` | `tools/check_skill_size_baseline.txt` | 4 | AC-4, AC-5 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue: Testing Expectations (run the validation gates after edits), Acceptance Criteria (doc and workflow gates pass) | `tools/check_skill_size_baseline.txt` | 4 | AC-4, AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-144600 -->
