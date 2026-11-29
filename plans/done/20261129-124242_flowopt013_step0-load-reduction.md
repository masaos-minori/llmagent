## Goal
- Reduce the Step 0 load of `issue-to-plan` by moving the rarely used mechanics of standalone unknown and risk issue files from `skills/issue-to-plan/workflow.md` to its edge file verbatim, and lower the recorded ceiling to the new size.

## Priority
Low

## Scope
- **In-Scope**: two regions of `workflow.md` Step 6 (the file-writing and scaffolding bullet, and the timestamp, collision, and Traceability bullets) moved verbatim to a new `### Step 6: unknown and risk issue files` section of `workflow-edge.md`, one pointer bullet in Step 6, and the baseline ceiling of `workflow.md`.
- **Out-of-Scope**: sections whose trigger frequency cannot be established (owner decision 2026-11-29: plan only what can be measured); the other phases' workflow files; any rule or step change.
- **Dependencies**: Step 7 of `issue-to-plan` gains a sentence in the flowopt009 Plan; this Plan records the final size as the new ceiling, so it follows that Plan.
  - **Depends on**: plans/20261129-122749_flowopt009_traceability-table-generator.md | phase 3 | the Step 7 sentence lands first so the lowered ceiling records the final size

## Background
- Owner decision 2026-11-29 (asked with the measurement below): plan only the sections whose trigger frequency is measurable; no measurement tool is added.
- Measurement (Step 2), over the archived documents: standalone unknown or risk issue files exist for 34 of 3202 Plans (14 `_unknowns.md`, 20 `_risks.md`, about 1%); Plans with a declared release unit are 166 of 3202 (5%); gated procedures 56 of 10897 (0.5%); superseded procedures 41 of 10897 (0.4%); Path B Plans 467 of the 1106 that name a path (too frequent to move). Most other sections (existing-Plan check, stale abort, Question policy) leave no trace in the archive, so their frequency cannot be established and they are not moved.
- Selection (Step 2): the standalone-file mechanics of `skills/issue-to-plan/workflow.md` Step 6 are the one measurable, sizeable candidate: the first bullet (940 B: file language, naming exception, scaffolding, refusal, verification) and the last three bullets (820 B: shared timestamp, collision sequence, Traceability section) apply only when a standalone file is written (about 1% of cycles). The trigger rule itself ("Only create ... when at least one Unknown is `BLOCKING: True` ...") stays in Step 6.
- Sizes (checked in Step 3): `workflow.md` is 42466 B against a 42533 B ceiling (42351 B before the flowopt009 Step 7 sentence landed; the flowopt009 procedures are executed); the edge file is 6315 B, headroom 14165 B; the move removes 1760 B and adds a 260 B pointer, net 1500 B. The Issue's figure of 42111 B for 2026-11-27 is superseded.
- The moved first bullet says "the zero-padded sequence rule below"; the moved bullets keep their relative order in the edge section, so "below" still resolves.

## Problem
The base workflow keeps text that about 1% of cycles use.

## Reason for Change
Input tokens on every `issue-to-plan` cycle; no correctness risk.

## Implementation Intent
Move the two regions verbatim, in their original order, under one edge heading, leave one pointer in the original form, then lower the ceiling.

## Requirements
- `REQ-001`: the first Step 6 bullet (from "Write any generated" through "(same as Step 5).") and the last three bullets (from "Reuse the base timestamp" through "Source plan = the Step 5 Plan file.") appear in `workflow-edge.md` under `### Step 6: unknown and risk issue files`, whitespace-normalized identical to the originals and in the original order.
- `REQ-002`: `workflow.md` Step 6 no longer contains those regions and gains one pointer bullet naming the edge section; no other Step 6 sentence changes.
- `REQ-003`: the measurement and its result are recorded in the change description.
- `REQ-004`: `tools/check_skill_size_baseline.txt` records the new size of `workflow.md` (lower than 42533 B) by editing that one entry by hand, with every other line and the header comments unchanged, and the three skill checkers pass.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow-edge.md` | Modify: add `### Step 6: unknown and risk issue files` after `### Step 5: design decisions (Path B only)` holding the two regions verbatim | The receiving edge file; headroom 14165 B | `REQ-001`; AC-1 | headings at `:8,19,43,53,79` (checked in Step 3); region sizes 940 B and 820 B (checked in Step 2) | `N/A: skills file, checked by the skill checkers` | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: remove the two regions from Step 6 and add the pointer bullet | The regions apply to about 1% of cycles | `REQ-002`; AC-2 | Step 6 at `:422-487`; 42466 B, ceiling 42533 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: lower the `skills/issue-to-plan/workflow.md` entry by hand to the new file size | The ceiling must follow the move | `REQ-004`; AC-4 | entry `skills/issue-to-plan/workflow.md	42533` (checked in Step 3) | `N/A: data file, checked by check_skill_size.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/move_markdown_section.py` | Its `normalize` rule is the equality definition used for the comparison | `REQ-001` |
| `skills/issue-to-plan/SKILL.md` | Cites Step 6 by number only; unaffected | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the whitespace-normalized text of each original region occurs in the edge section, the two regions in their original order.
- AC-2 (`REQ-002`): the originals are gone from `workflow.md`, one pointer bullet exists, and Step 6's other bullets are byte-identical.
- AC-3 (`REQ-003`): the measurement of the Background is recorded in the commit message.
- AC-4 (`REQ-004`): `tools/check_skill_size.py`, `tools/check_skills_references.py`, and `tools/check_skills_heading_cycles.py` pass; the new ceiling is lower than 42533 B and equals the file size; `git diff` of the baseline shows one changed line.

## Tests
- `REQ-001`: a whitespace-normalized comparison of each region taken from `git show HEAD:skills/issue-to-plan/workflow.md` against the edge section.
- `REQ-002`, `REQ-004`: the three skill checkers and a diff review.

## Documentation Impact
Yes. The two skill files (`REQ-001`, `REQ-002`); `docs/*.md` is not affected.

## Assumptions
- Sections whose frequency cannot be measured stay in place (owner decision); the saving is therefore about 1500 B, not a general reduction.
- The edge heading is added by hand between Step 5 and Step 8c (numeric order) and the regions are placed by Edit, one file per procedure; `tools/move_markdown_section.py` is not used because it writes two files in one call, against the one-file-per-procedure rule.
- Overlap (Step 8b): `skills/issue-to-plan/workflow.md` is also targeted by the flowopt009 Plan (one Step 7 sentence); the sections are disjoint, a sequencing dependency recorded above.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the trigger frequency of the other pipeline sections can ever be measured | Most conditional sections leave no archive trace | Out of this Plan by the owner's decision; a measurement tool would be a separate Issue | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/workflow-edge.md` | Modify | Low: loaded only when its trigger holds | 3 | High (100% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every `issue-to-plan` cycle reads it | 17 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: the size gate reads it | 6 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (3 target rows, no interface or schema change). Direct verification: the regions are the first and the last bullets of Step 6 and are contiguous in the original order; the "Only create ..." trigger bullet, "MUST NOT create either file with placeholder content", and the Requirement Reference Format bullet stay in Step 6.
- The pointer (260 B) reads: `- Standalone `issues/{timestamp}_unknowns.md` / `issues/{timestamp}_risks.md` files, only when a Blocking Unknown or an incomplete mitigation needs one: load `skills/issue-to-plan/workflow-edge.md` and follow its "Step 6: unknown and risk issue files" section.` and replaces the first region.
- Predictable fallout check: skill size: workflow.md shrinks by about 1500 B and the edge file grows by about 1770 B (limit 20480 B); the baseline entry follows; pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Receive the regions (`REQ-001`)**
   - [ ] Add the `### Step 6: unknown and risk issue files` section with the two regions verbatim to `skills/issue-to-plan/workflow-edge.md` (`REQ-001`).
2. **Phase 2: Remove them from the base (`REQ-002`)**
   - [ ] Remove the regions and add the pointer in `skills/issue-to-plan/workflow.md` (`REQ-002`).
3. **Phase 3: Lower the ceiling (`REQ-004`)**
   - [ ] Edit the `skills/issue-to-plan/workflow.md` line of `tools/check_skill_size_baseline.txt` to the new file size and confirm with `git diff` that no other line changed (`REQ-004`). Do not run `--update-baseline`: it rewrites every entry to its current size and drops the header comments (verified in Step 3 on a copy), which would remove the headroom that the flowopt011 and flowopt010 sentences need.
4. **Phase 4: Validation (`REQ-001` to `REQ-004`)**
   - [ ] Compare each original region with the edge section (whitespace-normalized), run the three skill checkers, and record the measurement in the commit message; no deploy step, since no `scripts/` or `config/` file changes (`REQ-001` to `REQ-004`).

### Release units
**Unit**: step6-move | **Phases**: 1, 2 | **Reason**: between Phase 1 and Phase 2 the text exists twice, and after Phase 2 alone the pointer would name a section that has to exist first, so the two edits cannot be validated alone

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/issue-to-plan/workflow.md`, `skills/issue-to-plan/workflow-edge.md` | Verbatim comparison | normalize both regions from `git show HEAD:skills/issue-to-plan/workflow.md` and look each up in the edge section | both found, original order |
| the two files and the baseline | Checkers | `uv run python tools/check_skill_size.py`; `check_skills_references.py`; `check_skills_heading_cycles.py` | exit 0; ceiling lowered |

## Risks
- **Risk**: `check_skill_size.py --update-baseline` (the Issue's instruction) lowers every ceiling to the current size and rewrites the file without its comments → **Mitigation**: the entry is edited by hand; the Step 3 check on a copy showed `skills/code-implementation/workflow.md` 42112 to 40181 and `skills/git-commit-and-sync/workflow.md` 22947 to 22914.
- **Risk**: a moved sentence keeps a relative reference that no longer resolves ("the sequence rule below") → **Mitigation**: both regions move in order under one heading, so "below" and "Step 5" keep their meaning.
- **Risk**: the lowered ceiling blocks the flowopt009 sentence → **Mitigation**: the `Depends on` makes this Plan run after it.
- **Risk**: the pointer weakens the trigger rule → **Mitigation**: the trigger bullet stays in Step 6 and the pointer repeats its condition.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Receive the regions | Completed | — | 20261129-135627 |  |
| 2 | Remove them from the base | Completed | — | 20261129-135627 |  |
| 3 | Lower the ceiling | Completed | — | 20261129-135627 |  |
| 4 | Validation | Completed | — | 20261129-140600 | regions compared (True True), skill checkers pass, measurement recorded for the commit message |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-134650_01_skills_issue-to-plan_workflow-edge.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261129-134650_02_skills_issue-to-plan_workflow.md.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261129-134650_03_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120111_flowopt013_step0-load-reduction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-124242
- **Evidence revision**: e0acbdd3e57b10a35192dd157797df0b324bc594
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`, `skills/issue-to-plan/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 2 (move verbatim with a pointer); Constraints | `skills/issue-to-plan/workflow-edge.md` | 1 | AC-1 | normalized comparison | Explicit in issue |
| REQ-002 | Required Changes 2 | `skills/issue-to-plan/workflow.md` | 2 | AC-2 | diff review; skill checkers | Explicit in issue |
| REQ-003 | Required Changes 1; Acceptance Criteria 1 | `skills/issue-to-plan/workflow.md` | 4 | AC-3 | commit message | Confirmed by repository evidence |
| REQ-004 | Required Changes 3; Acceptance Criteria 3 | `tools/check_skill_size_baseline.txt` | 3 | AC-4 | `check_skill_size.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-134650 -->