## Goal
- Make `plan-to-implementation-procedure` Step 2 read the target Plan's orientation sections with one section-limited command instead of reading the whole file, so a cycle starts on about a quarter to a third of the Plan's bytes (measured 25.1% to 33.6%), and the full text is read only where a later step needs it.

## Priority
Medium

## Scope
- **In-Scope**: the Step 2 bullet "Read the target plan file in full" of `skills/plan-to-implementation-procedure/workflow.md` replaced by a named `tools/view_md_sections.py` command that prints the orientation sections (Goal, Scope, Unknowns, Implementation Target Files, Implementation steps with its release units); the rule for which later step reads which further section; the measured output sizes on archived Plans recorded in the Plan; the `tools/TOOL_DESCRIPTIONS.md` rows of `view_md_sections.py` gaining the pipeline use; the ceiling row of `tools/check_skill_size_baseline.txt` if the workflow file's size moves.
- **Out-of-Scope**: changing `templates/plan.md`; changing `tools/view_md_sections.py` (it already prints named sections and fails closed; no change is needed); skipping Step 3a or the Step 2 start conditions; the per-step quick-reference cards (wfimp011); removal of restated rules from the workflow files (wfimp013).
- **Dependencies**: N/A: none. The Plans for wfimp011 (quick-reference cards) and wfimp013 (restatement audit) also edit `skills/plan-to-implementation-procedure/workflow.md`; their edits are in other steps, so the designs are compatible and the later Plan rebases on the earlier (judged in Step 8b).

## Background
- Step 2 (`skills/plan-to-implementation-procedure/workflow.md` line 115) says "Read the target plan file in full". Measured on `plans/done/` (Step 2 of this Plan): a Plan is 27 KB to 64 KB (`20261216-211257_flowrev018_*` 64473 B, `20261216-211934_flowrev020_*` 53427 B, `20261216-202745_flowrev002_*` 43353 B, `20261218-114701_wfimp005_*` 27552 B).
- `tools/view_md_sections.py` prints named sections of one Markdown file verbatim (heading line plus body up to the next heading of the same or a higher level, fenced code not ending a section), in request order, and fails closed with exit 1 when a heading is absent. Used today by `skills/issue-creator/SKILL.md` only.
- Measured output of `view_md_sections.py PLAN --section "## Goal" --section "## Scope" --section "## Implementation Target Files" --section "## Implementation steps"` (without `## Unknowns`; `### Release units` is inside `## Implementation steps`): flowrev018 20693 B of 64473 B (32.1%), flowrev020 13080 of 53427 (24.5%), flowrev002 11724 of 43353 (27.0%), wfimp005 6100 of 27552 (22.1%). Adding `## Unknowns` (Step 2's start condition reads its `Blocking?` column) costs 600 to 970 B more: 21675 B (33.6%), 14040 B (26.3%), 12332 B (28.4%), 6909 B (25.1%). The target table is the largest part of that output; it is the canonical scope and cannot be dropped.

## Problem
- Every cycle loads the whole Plan although Steps 2 to 4 first need the goal, scope, rows, and steps; the remaining sections (Background, Acceptance Criteria, Tests, Design, Risks, Requirement Traceability) are read when Step 3a verifies a claim that cites them.

## Reason for Change
- Fewer tokens per cycle and less context pressure on long batches of Plans.

## Implementation Intent
- Replace the Step 2 read-in-full bullet with an orientation read by one command, name the sections, and state that a later step reads another section with the same tool by its heading; keep every Step 2 check (structure check, Freeze status, start conditions, Revalidation) unchanged. The tool stays as is.

## Requirements
- `REQ-001`: Step 2 of `skills/plan-to-implementation-procedure/workflow.md` names the exact `uv run python tools/view_md_sections.py {plan_path} --section ...` command that prints the orientation sections (the five sections of the Design) and no longer says to read the Plan in full.
- `REQ-002`: The sections are chosen so the printed output is at most 35% of the Plan's size on three archived Plans (measured with the five sections: 33.6%, 26.3%, 28.4%), and the workflow states that any other section is read on demand by the same tool.
- `REQ-003`: Every Step 2 check keeps its text and meaning (structure check first, `Frozen` confirmation, start conditions, short-circuit, Revalidation, Source issue extraction), and Step 3a still states that it verifies each claim against the repository.
- `REQ-004`: The `view_md_sections.py` index row of `tools/TOOL_DESCRIPTIONS.md` (line 160; the tool has no detail row) names the pipeline use and the command; `uv run python tools/check_tool_descriptions_sync.py` passes.
- `REQ-005`: The size of the workflow file does not exceed its recorded ceiling; when the file shrinks, the `tools/check_skill_size_baseline.txt` row is tightened in the same change; when it grows, the ceiling is raised with a note in the same change.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-18 (fallout): added skills/plan-to-implementation-procedure/SKILL.md — The Step 2 row at line 38 says 'then read the Plan in full', which contradicts the new Step 2 text

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify: replace the read-in-full bullet of Step 2 with the orientation command and the on-demand rule | Step 2 line 115 says "Read the target plan file in full" | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`; AC-1, AC-2, AC-3, AC-5 | `## Step 2: Read the Target Plan File` at line 106 and the bullet at line 115; the output sizes measured in Background with `tools/view_md_sections.py` on four archived Plans (checked in Step 3) | `tools/check_skill_size.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: add the orientation-read use and command to the index row of `view_md_sections.py` (the tool has no detail row) | The index row (line 160) describes the generic tool only | `REQ-004`; AC-4 | Index row at line 160 (`view_md_sections.py`, Tool index); `tools/check_tool_descriptions_sync.py` guards the file (checked in Step 3) | `tools/check_tool_descriptions_sync.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Modify: re-record the ceiling row of the workflow file in the direction the file moved | The row `skills/plan-to-implementation-procedure/workflow.md	30824` (line 37) is the current size, so any byte added or removed moves it | `REQ-005`; AC-5 | Row at line 37 equals the measured 30824 B of the file (checked in Step 3); the Plan template requires a baseline row when a change moves a baselined size | `tools/check_skill_size.py` | Verified |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify: change the Step 2 row of the Phase overview from reading the Plan in full to the orientation read | The Step 2 row at line 38 says 'then read the Plan in full', which contradicts the new Step 2 text | REQ-001 / AC-1 | `skills/plan-to-implementation-procedure/SKILL.md` line 38 (Phase overview row 2) and line 42; no test pins the text (checked in Step 3a of plan-to-implementation-procedure) | `tools/check_skills_references.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/view_md_sections.py` | The reader whose behavior (verbatim sections, fail closed, request order) the command relies on; not modified | `REQ-001`, `REQ-002` |
| `tools/_workitem_markdown.py` | `section_bounds` decides where a section ends, so `## Implementation steps` includes `### Release units`; not modified | `REQ-002` |
| `templates/plan.md` | The headings the command names must exist in every Plan (22 `##` headings stay in every Plan); not modified | `REQ-001` |
| `tools/check_skill_size.py` | The gate that compares the file size with the baseline; not modified | `REQ-005` |

## Acceptance Criteria
- AC-1 (`REQ-001`): Step 2 contains the command `uv run python tools/view_md_sections.py {plan_path} --section "## Goal" --section "## Scope" --section "## Unknowns" --section "## Implementation Target Files" --section "## Implementation steps"` and the phrase "in full" no longer applies to the Plan.
- AC-2 (`REQ-002`): Running that command on the flowrev018, flowrev020, and flowrev002 Plans prints at most 35% of each Plan's bytes (33.6%, 26.3%, 28.4% measured) and exits 0; the text states that other sections are read on demand.
- AC-3 (`REQ-003`): A diff of Step 2 shows only the replaced bullet and its on-demand rule; the structure check, Freeze, start conditions, short-circuit, Revalidation, and Source issue bullets are byte-identical.
- AC-4 (`REQ-004`): The `view_md_sections.py` index row names the command and `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- AC-5 (`REQ-005`): `uv run python tools/check_skill_size.py` exits 0 and reports no stale ceiling for the workflow file.

## Tests
- `REQ-001`, `REQ-002`: run the named command on three archived Plans, record the byte counts, compare with the plan sizes (a measurement, not a unit test).
- `REQ-003`: `git diff` of Step 2 reviewed line by line.
- `REQ-004`, `REQ-005`: the two checkers named in the acceptance criteria.
- No Python file changes, so no new unit test; the tool's behavior is already pinned by `tests/tools/test_view_md_sections.py` (not modified).

## Documentation Impact
- `N/A: no docs/*.md describes the pipeline Step 2 or this tool`; the documentation changes are the workflow text and the `tools/TOOL_DESCRIPTIONS.md` rows (`REQ-004`).

## Assumptions
- The Issue's "about a quarter of the plan size" is read as "at most 35%": the five chosen sections measure 33.6% (flowrev018), 26.3%, 28.4%, and 25.1% (wfimp005), so a quarter is reached on one of four Plans and the largest Plan is a third. A strict quarter would require dropping part of the target table, which is the canonical scope, or splitting a section, which changes the template (out of scope). The owner may tighten the criterion later (UNK-01).
- The orientation set includes `## Unknowns` because Step 2's start conditions need the `Blocking?` column, so the Unknowns check is made in the same read.
- Later steps that need another section (Step 3a: Background, Acceptance Criteria, Risks, Design for a claim; Step 3: Requirement Traceability) read it with the same tool; Step 3a text is not changed.
- Step 3a finding (plan-to-implementation-procedure, 2026-12-18): `skills/plan-to-implementation-procedure/SKILL.md` line 38 (Phase overview, Step 2 row) also says "then read the Plan in full"; it was added as target row 4 by a fallout amendment. The Plan for wfimp011 edits the same file at the pointer line 42 ("See `workflow.md`"); different lines, compatible.
- Overlap judgment (Step 8b): the Plans for wfimp011 and wfimp013 also edit `skills/plan-to-implementation-procedure/workflow.md` and `tools/check_skill_size_baseline.txt`; they edit other steps, so they are compatible, and a later Plan re-reads the baseline row it records. The Plans for wfimp011 and wfimp012 also edit `tools/TOOL_DESCRIPTIONS.md`, in the rows of other tools (`check_skills_references.py`, `run_validation_gates.py`, `check_plan_target_rows.py`, `_validation_gate_report.py`), while this Plan edits the `view_md_sections.py` rows: compatible, no ordering needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner wants the strict quarter | Measured 33.6% on the largest Plan with the five sections | Record the measured numbers in the Plan; the owner may open a follow-up that reorders the template | False |
| UNK-02 | Whether the later steps re-read the whole Plan anyway, so the saving is lost | Step 3a reads the cited sections per row; not measured in a real cycle | The comparative dry run is left to the next real cycle; the Plan states the on-demand rule so a step reads a section, not the file | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Medium: every `plan-to-implementation-procedure` cycle reads it | 30 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: two table rows | 140 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low: one ceiling row | 20 | High (100% single author) | not applicable (not rsynced) |
| `skills/plan-to-implementation-procedure/SKILL.md` | Modify | Medium: entry point of every cycle of the skill | N/A | N/A | not applicable (not rsynced) |

## Design
- Path A: 3 target rows, no public interface change, no schema change; documentation-only edits.
- Chosen approach: one command in Step 2 with five `--section` arguments (`## Goal`, `## Scope`, `## Unknowns`, `## Implementation Target Files`, `## Implementation steps`) in the order a reader needs them; the tool is read-only and fails closed, so a renamed heading stops the cycle instead of printing a partial Plan. A one-sentence rule says later steps read another section by heading.
- Alternatives not chosen: (a) a `--preset plan-orientation` option in the tool: more code and a second place that lists the headings; the command line is already short; (b) cutting columns of the target table: changes the canonical scope view (the column question is the wfimp010 investigation); (c) reading the file with offsets: line-based and brittle.
- Predictable fallout check (checked in Step 3): the workflow file is baselined at its current size, so the change moves the ceiling row (target row 3); no module-size gate applies (no Python); no tool is added, so the tool inventory needs the two existing rows (target row 2); no test pins the Step 2 text (`rg` over `tests/` for "Read the target plan file in full" finds nothing); consumer scan: not applicable, no symbol changes.
- Validation baseline: `N/A: no Python target`.

## Implementation steps
1. **Phase 1: Workflow text**
   - [ ] In `skills/plan-to-implementation-procedure/workflow.md` Step 2, replace the read-in-full bullet with the orientation command and the on-demand rule, and measure the output on three archived Plans (`REQ-001`, `REQ-002`, `REQ-003`; `skills/plan-to-implementation-procedure/workflow.md`)
   - [ ] Modify: change the Step 2 row of the Phase overview from reading the Plan in full to the orientation read (REQ-001; `skills/plan-to-implementation-procedure/SKILL.md`) — amendment 2026-12-18
2. **Phase 2: Tool documentation**
   - [ ] Add the pipeline use and the command to the index row of `view_md_sections.py` (the tool has no detail row) (`REQ-004`; `tools/TOOL_DESCRIPTIONS.md`)
3. **Phase 3: Size baseline and verification**
   - [ ] Re-record the workflow file's ceiling row, then run `uv run python tools/check_skill_size.py`, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py`; no deploy step: no `scripts/` or `config/` file changes (`REQ-005`; `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/plan-to-implementation-procedure/workflow.md` | Measurement | `uv run python tools/view_md_sections.py {plan} --section "## Goal" --section "## Scope" --section "## Unknowns" --section "## Implementation Target Files" --section "## Implementation steps" \| wc -c` on three archived Plans | Exit 0; at most 35% of each Plan's bytes |
| `tools/check_skill_size_baseline.txt` | Static | `uv run python tools/check_skill_size.py` | Exit 0, no stale ceiling |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file) | Exit 0 |

## Risks
- **Risk**: A cycle skips a section a later step needs, so a claim is verified on partial context → **Mitigation**: the on-demand rule names the sections Step 3a reads, and the tool fails closed on a heading typo; Step 3a text is unchanged.
- **Risk**: The ceiling row and the file drift apart → **Mitigation**: the baseline row is its own target row and `check_skill_size.py` is a validation command.
- **Risk**: The wfimp011 and wfimp013 Plans edit the same file and baseline → **Mitigation**: different steps; the later Plan reads the baseline row again before recording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Orientation read in Step 2 of `skills/plan-to-implementation-procedure/workflow.md` | Completed | — | 20261218-141618 |  |
| 2 | `view_md_sections.py` rows in `tools/TOOL_DESCRIPTIONS.md` | Completed | — | 20261218-141618 |  |
| 3 | Baseline row and verification | Completed | — | 20261218-141618 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-132927_01_skills_plan-to-implementation-procedure_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-132927_02_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-132927_03_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-132927_04_skills_plan-to-implementation-procedure_SKILL.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195120_wfimp009_plan-section-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-130644
- **Evidence revision**: 5363e7fda7dcbdabdbf3743b70284d43c0e66c6f
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`, `tools/check_skill_size_baseline.txt`, `skills/plan-to-implementation-procedure/SKILL.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes, Acceptance Criteria (Step 2 names the command); `skills/plan-to-implementation-procedure/workflow.md:115` | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue: Acceptance Criteria (about a quarter), Unknowns; measured on four archived Plans with `tools/view_md_sections.py` | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue: Out of scope (skipping Step 3a), Constraints; `skills/plan-to-implementation-procedure/workflow.md:106-162` | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3, AC-5 | N/A | Derived from confirmed evidence |
| REQ-005 | Issue: Constraints; `tools/check_skill_size_baseline.txt:37` | `skills/plan-to-implementation-procedure/workflow.md` | 1 | AC-1, AC-2, AC-3, AC-5 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue: Documentation Impact; `tools/TOOL_DESCRIPTIONS.md:160` | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue: Constraints; `tools/check_skill_size_baseline.txt:37` | `tools/check_skill_size_baseline.txt` | 3 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-18: The Step 2 row at line 38 says 'then read the Plan in full', which contradicts the new Step 2 text | skills/plan-to-implementation-procedure/SKILL.md | Phase 1 | AC-1 | `tools/check_skills_references.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-132927 -->
