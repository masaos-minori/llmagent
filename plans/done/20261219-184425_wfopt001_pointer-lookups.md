## Goal
- Replace the two pointer forms that can be read as "read a very large file in full" in the three pipeline workflows ("see `tools/TOOL_DESCRIPTIONS.md` for usage" and "load `workflow-edge.md` and follow its section") with a command that returns only the part the step needs.

## Priority
Medium

## Scope
- **In-Scope**: the four usage pointers (`skills/issue-to-plan/workflow.md` line 38, `skills/plan-to-implementation-procedure/workflow.md` line 41, `skills/code-implementation/workflow.md` lines 36 and 62); the `workflow-edge.md` trigger pointers of the three workflows; one sentence in each of the three `SKILL.md` files that names the section-read command for edge sections; the three workflow ceiling rows of `tools/check_skill_size_baseline.txt`
- **Out-of-Scope**: `tools/find_tool.py`, `tools/view_md_sections.py`, and `tools/TOOL_DESCRIPTIONS.md`; moving content between a workflow and its edge file; any Step 0 read list; the `workflow-edge.md` files themselves (no pointer was found there); the `quickref.md` cards
- **Dependencies**: sequencing only: the Plan `wfopt003` (ambiguous instructions) edits other lines of `skills/issue-to-plan/workflow.md` and `skills/code-implementation/workflow.md` and the same baseline file, so this Plan re-reads the current sizes and rows; the sibling issues `wfopt002` and `wfopt005` edit the same files later; the Plan `wfload001` is archived and landed
  - **Depends on**: plans/20261219-183938_wfopt003_ambiguous-instructions.md | phase all | both Plans edit `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, and the same ceiling rows of `tools/check_skill_size_baseline.txt`; this Plan records its rows from the sizes measured after that Plan's edits

## Background
`tools/TOOL_DESCRIPTIONS.md` is 224,188 B. Four lines tell the reader to use it for a tool's usage: `skills/issue-to-plan/workflow.md:38` and `skills/plan-to-implementation-procedure/workflow.md:41` ("see `tools/TOOL_DESCRIPTIONS.md` for usage") and `skills/code-implementation/workflow.md:36` and `:62` ("usage: `tools/TOOL_DESCRIPTIONS.md`") for `close-implementation` and `amend_plan.py`. `uv run python tools/<name>.py --help` answers for the cited tools (`close_procedures_batch`, `amend_plan`, `manage_workitem_stage`, `finalize_plan`), and `tools/find_tool.py KEYWORD` returns one line per match.

Each workflow points to its `workflow-edge.md` with "load `skills/<skill>/workflow-edge.md` and follow its '<section>' section" (issue-to-plan 7 lines, plan-to-implementation-procedure 8 lines including one non-trigger line, code-implementation 7 lines including a table row). The edge files are 9236 B, 11014 B, and 18101 B. The pointer names no command that reads one section. `skills/issue-to-plan/SKILL.md` line 53, `skills/plan-to-implementation-procedure/SKILL.md` line 39, and `skills/code-implementation/SKILL.md` line 36 already name `uv run python tools/view_md_sections.py ... --section "## Step N: {title}"` for `workflow.md` Steps only. `tools/view_md_sections.py` takes the full heading line (`--section "### Step 3: consumer scan"`); the edge headings are `###` except `## Rollback on Failure` and `## Final Report: full form` in the code-implementation edge file. `tools/view_md_sections.py skills/issue-to-plan/workflow-edge.md --section "### Step 3: consumer scan"` and `skills/code-implementation/workflow-edge.md --section "## Rollback on Failure"` both resolve.

Step 2 corrected the Issue on two points. `skills/issue-to-plan/workflow-edge.md` line 38 names `TOOL_DESCRIPTIONS.md` to say it must be updated (a tool-inventory instruction), so it is not a usage pointer and stays. The counts of 7, 8, and 7 include non-trigger lines. Whether an agent loads the whole file for either wording is an assumption, not an observation (`UNK-01`).

## Problem
Read literally, "see `TOOL_DESCRIPTIONS.md`" costs about 56,000 tokens (4 bytes per token) for one usage line, and "load the edge file" costs up to the whole edge file for one section. Both defeat the section-at-a-time loading that the cards were introduced for.

## Reason for Change
The cost is paid on every cycle that reaches a pointer, and the fix is wording only.

## Implementation Intent
Give each pointer the command that returns only the needed part: `--help` for a tool's usage, and one sentence per skill in `SKILL.md`, beside the existing Step-read command, that reads an edge section with the same tool and the full heading line. Change each workflow pointer from "load ... and follow its '<section>' section" to a form that names the section read, so the file is not loaded. Keep each pointer's trigger condition and target section.

## Requirements
- `REQ-001`: no sentence in the three workflows tells the reader to read `tools/TOOL_DESCRIPTIONS.md` for a tool's usage; each of the four pointers names `--help` of the tool (or `tools/find_tool.py` for discovery) instead.
- `REQ-002`: each `SKILL.md` names the command that reads one `workflow-edge.md` section (`uv run python tools/view_md_sections.py skills/<skill>/workflow-edge.md --section "<full heading line>"`), and states that the heading level is the one in the edge file.
- `REQ-003`: every `workflow-edge.md` trigger pointer in the three workflows tells the reader to read the named section with that command and not to load the file; trigger conditions and section names are unchanged.
- `REQ-004`: the three workflow rows of `tools/check_skill_size_baseline.txt` record the measured post-edit sizes with dated comment lines; no other row changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Modify: add the edge-section read sentence beside the Step-read command | The command exists for `workflow.md` Steps only | `REQ-002`; AC-2 | line 53 holds the Step-read command; `wc -c` reports 8302 B against the 20480 B limit (headroom 12178 B, no baseline row) (checked in Step 3) | no test names this file; gate `tools/check_skills_references.py` | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify: same sentence | Same gap at line 39 | `REQ-002`; AC-2 | line 39 holds the Step-read command; 5253 B, headroom 15227 B (checked in Step 3) | no test names this file; gate as above | Verified |
| `skills/code-implementation/SKILL.md` | Modify: same sentence | Same gap at line 36 | `REQ-002`; AC-2 | line 36 holds the Step-read command; 4350 B, headroom 16130 B (checked in Step 3) | no test names this file; gate as above | Verified |
| `skills/issue-to-plan/workflow.md` | Modify: the usage pointer at line 38 and the seven edge pointers (lines 239, 241, 307, 429, 555, 568, 588) | A usage pointer to a 224 KB file and "load ... edge file" pointers | `REQ-001`, `REQ-003`; AC-1, AC-3 | the lines above hold the pointers; `wc -c` reports 39741 B, ceiling 39741 B, headroom 0 B (checked in Step 3) | no test names this wording; gates `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py` | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: the usage pointer at line 41 and the edge pointers (lines 160, 238, 312, 314, 321, 322, 333, and the line 403 mention) | Same | `REQ-001`, `REQ-003`; AC-1, AC-3 | the lines above hold the pointers; `wc -c` reports 31054 B, ceiling 31054 B, headroom 0 B (checked in Step 3) | no test names this wording; gates as above | Verified |
| `skills/code-implementation/workflow.md` | Modify: the usage pointers at lines 36 and 62 and the edge pointers (lines 95, 99, 196, 552, 556, 574-575, and the table row at line 25) | Same | `REQ-001`, `REQ-003`; AC-1, AC-3 | the lines above hold the pointers; `wc -c` reports 40719 B, ceiling 40719 B, headroom 0 B (checked in Step 3) | no test names this wording; gates as above | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: the three workflow rows and their comment lines | The edits move the sizes of three 0 B-headroom files | `REQ-004`; AC-4 | the rows read `skills/code-implementation/workflow.md 40719`, `skills/issue-to-plan/workflow.md 39741`, `skills/plan-to-implementation-procedure/workflow.md 31054` (checked in Step 3) | no test names this file; gate `tools/check_skill_size.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/view_md_sections.py` | Defines `--section` (full heading line) and the exit code 1 for a missing heading | `REQ-002`, `REQ-003` |
| `tools/find_tool.py` | The discovery command named in `REQ-001` | `REQ-001` |
| `skills/code-implementation/workflow-edge.md` | Holds the edge headings the pointers name, including the two `##` headings | `REQ-003` |
| `skills/issue-to-plan/workflow-edge.md` | Holds the edge headings the pointers name | `REQ-003` |
| `skills/plan-to-implementation-procedure/workflow-edge.md` | Holds the edge headings the pointers name | `REQ-003` |
| `tools/check_skills_references.py` | The `dangling-reference` and `wrong-file-citation` checks the new wording must keep passing | `REQ-001`, `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n "TOOL_DESCRIPTIONS.md" skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` returns no usage pointer, and each of the four former pointers names `--help` or `tools/find_tool.py`.
- AC-2 (`REQ-002`): each `SKILL.md` names the edge-section read command, and running it with one heading of that skill's edge file exits 0 and prints that section.
- AC-3 (`REQ-003`): every trigger pointer names the section read command form and no longer says "load `.../workflow-edge.md`"; for each, `view_md_sections.py` with the pointer's section name (full heading line) exits 0.
- AC-4 (`REQ-004`): the three rows equal the measured `wc -c` sizes, each carries a dated comment, and `git diff` of the file touches only those rows and comments.
- AC-5 (all): `uv run python tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, and `tools/run_validation_gates.py` exit 0, and `git diff --name-only` lists exactly the seven target rows.

## Tests
- No test is added or changed: instruction text only, as the Issue's Testing Expectations state.
- `uv run python tools/view_md_sections.py <edge file> --section "<heading>"` once per changed pointer (`REQ-002`, `REQ-003`, AC-2, AC-3): proves each named section resolves.
- `tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py` (AC-4, AC-5): keep size, citations, and headings intact.

## Documentation Impact
N/A: no `docs/*.md` describes these pointers (`rg -ln "TOOL_DESCRIPTIONS|workflow-edge" docs/` returns no file). The change is limited to the files listed.

## Assumptions
- Overlap judgment (Step 8b): the cross-plan overlap on `skills/issue-to-plan/workflow.md`, `skills/code-implementation/workflow.md`, and `tools/check_skill_size_baseline.txt` with the Plan `wfopt003` is a sequencing dependency, not a conflict: the two designs edit different lines (the pointer lines here, Step 6 line 435 and Step 6 line 467 there) and the ceiling rows are re-recorded once by whichever Plan lands second, from measured sizes.
- A `--help` line is enough for the four cited tools: each answers `--help` (checked in Step 3); where an option table in `TOOL_DESCRIPTIONS.md` carries a fact `--help` lacks, `UNK-02` applies.
- The ceiling rows may be re-recorded in either direction following the file's precedent (a clarity change re-recorded with a dated comment).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an agent loads the whole file for either wording today | No observation of an agent's reads | Treated as a risk, not a fact; the change is wording-only and costs a few bytes | False |
| UNK-02 | Whether `--help` carries every fact the four usage pointers need | A per-tool comparison of `--help` with the `TOOL_DESCRIPTIONS.md` row | The procedure compares the two for the four tools; where `--help` lacks a fact the pointer keeps a one-line description of it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/issue-to-plan/SKILL.md` | Modify | Low: one sentence of a loading paragraph | 6 | High (96% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Low: one sentence of a loading paragraph | 5 | High (95% single author) | not applicable (not rsynced) |
| `skills/code-implementation/SKILL.md` | Modify | Low: one sentence of a loading paragraph | 6 | High (95% single author) | not applicable (not rsynced) |
| `skills/issue-to-plan/workflow.md` | Modify | Medium: every issue-to-plan cycle that reaches a pointer reads the new wording | 25 | High (99% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: every plan-to-procedure cycle that reaches a pointer reads the new wording | 24 | High (98% single author) | not applicable (not rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: every implementation cycle that reaches a pointer reads the new wording | 23 | High (99% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Medium: the skill-size gate reads these rows | 18 | High (100% single author) | not applicable (not rsynced) |

## Design
- Where the command lives: one sentence per `SKILL.md`, beside the existing Step-read command, because that file is not baselined and every cycle already reads it; the workflow pointers then name the section read. This avoids adding a repeated command string to three 0 B-headroom workflows. Rejected alternative: repeat the full command in each pointer, which adds about 150 B per pointer to files with no headroom.
- Proposed pointer form: `read the "<heading>" section of `skills/<skill>/workflow-edge.md` (command in `SKILL.md`)`. Proposed sentence for `SKILL.md`: "Read a `workflow-edge.md` section the same way, with `--section` set to the full heading line (`### ...`, or `## ...` where the edge file uses it)."
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: the change list is the seven rows. Historical analysis: `tools/fill_affected_areas.py` reports the churn in the `Affected areas` table. Operational dependency inspection: `N/A`. Consumer scan: `not affected`. Predictable fallout (checked in Step 3): skill size, the three workflows have 0 B headroom so the ceiling rows are targets; pinned counts, `tests/tools/test_find_tool.py` builds its own `TOOL_DESCRIPTIONS.md` in a temporary directory and `tests/tools/test_generate_workitem.py` names a workflow only in docstrings, so no test asserts the pointer wording; tool inventory, no tool added or removed; generated blocks, none.

## Implementation steps
1. **Phase 1: Name the edge-section read command in the three SKILL.md files**
   - [ ] Add the one sentence beside the Step-read command in `skills/issue-to-plan/SKILL.md` (`REQ-002`; `skills/issue-to-plan/SKILL.md`)
   - [ ] Add it in `skills/plan-to-implementation-procedure/SKILL.md` (`REQ-002`; `skills/plan-to-implementation-procedure/SKILL.md`)
   - [ ] Add it in `skills/code-implementation/SKILL.md` (`REQ-002`; `skills/code-implementation/SKILL.md`)
2. **Phase 2: Rewrite the pointers in the three workflows**
   - [ ] In `skills/issue-to-plan/workflow.md`, replace the usage pointer at line 38 and rewrite the seven edge pointers (`REQ-001`, `REQ-003`; `skills/issue-to-plan/workflow.md`)
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md`, the same for line 41 and the edge pointers (`REQ-001`, `REQ-003`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] In `skills/code-implementation/workflow.md`, the same for lines 36 and 62 and the edge pointers (`REQ-001`, `REQ-003`; `skills/code-implementation/workflow.md`)
3. **Phase 3: Ceiling rows**
   - [ ] After the workflow edits are final, set the three rows of `tools/check_skill_size_baseline.txt` to the measured sizes with dated comments; do not run `--update-baseline` (`REQ-004`; `tools/check_skill_size_baseline.txt`)
4. **Phase 4: Verification**
   - [ ] Run every Validation plan command and one `view_md_sections.py` call per changed pointer; confirm the diff scope. No deploy step: no `scripts/` or `config/` file changes (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| the three workflows | Wording sweep | `rg -n "TOOL_DESCRIPTIONS.md" skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | no usage pointer (AC-1) |
| the three workflows | Wording sweep | `rg -n "load .skills/[a-z-]+/workflow-edge.md" skills/issue-to-plan/workflow.md skills/plan-to-implementation-procedure/workflow.md skills/code-implementation/workflow.md` | no line (AC-3) |
| the three edge files | Resolution check | `uv run python tools/view_md_sections.py skills/<skill>/workflow-edge.md --section "<heading>"` once per pointer | exit 0 and the section text (AC-2, AC-3) |
| the three workflows and the baseline | Gate (skill size) | `uv run python tools/check_skill_size.py` | exit 0, rows equal the measured sizes (AC-4) |
| all seven target files | Gate (references, headings, whole diff) | `uv run python tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`, `tools/run_validation_gates.py` | exit 0 (AC-5) |
| all seven target files | Diff scope | `git diff --name-only` | exactly the seven rows (AC-5) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: a rewritten pointer loses the trigger condition → **Mitigation**: only the "load ... and follow" verb phrase changes, AC-3 checks each pointer against its section, and the procedures diff each line.
- **Risk**: the command in `SKILL.md` is missed because the pointer no longer shows it → **Mitigation**: every pointer names the `SKILL.md` command location, and `SKILL.md` is read at Step 0 of every cycle.
- **Risk**: a section name does not resolve (`view_md_sections.py` exits 1) → **Mitigation**: AC-3 runs the command for every pointer, and a missing heading stops the procedure for a report instead of renaming a heading.
- **Risk**: the three workflows grow past 0 B headroom → **Mitigation**: the edits are net-neutral wording swaps, and `REQ-004` re-records the rows with dated comments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Name the edge-section read command in the three `SKILL.md` files | Completed | — | 20261219-191720 |  |
| 2 | Rewrite the usage and edge pointers in the three workflows | Completed | — | 20261219-191720 |  |
| 3 | Re-record the three workflow ceiling rows | Completed | — | 20261219-191720 |  |
| 4 | Run the validation plan commands and confirm the diff scope | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-190205_01_skills_issue-to-plan_SKILL.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_02_skills_plan-to-implementation-procedure_SKILL.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_03_skills_code-implementation_SKILL.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_04_skills_issue-to-plan_workflow.md.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_05_skills_plan-to-implementation-procedure_workflow.md.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_06_skills_code-implementation_workflow.md.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261219-190205_07_tools_check_skill_size_baseline.txt.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-180134_wfopt001_pointer-lookups.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-184425
- **Evidence revision**: 7b1d53eb1c0f1871156d20708600ff46d2afbfd0
- **Related target files**: `skills/issue-to-plan/SKILL.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `skills/code-implementation/SKILL.md`, `skills/issue-to-plan/workflow.md`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/code-implementation/workflow.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 |  | `skills/issue-to-plan/SKILL.md` | 1, 4 | AC-2 | N/A |  |
| REQ-002 |  | `skills/plan-to-implementation-procedure/SKILL.md` | 1, 4 | AC-2 | N/A |  |
| REQ-002 |  | `skills/code-implementation/SKILL.md` | 1, 4 | AC-2 | N/A |  |
| REQ-001 |  | `skills/issue-to-plan/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-003 |  | `skills/issue-to-plan/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-001 |  | `skills/plan-to-implementation-procedure/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-003 |  | `skills/plan-to-implementation-procedure/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-001 |  | `skills/code-implementation/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-003 |  | `skills/code-implementation/workflow.md` | 2, 4 | AC-1, AC-3 | N/A |  |
| REQ-004 |  | `tools/check_skill_size_baseline.txt` | 3, 4 | AC-4 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-190205 -->
