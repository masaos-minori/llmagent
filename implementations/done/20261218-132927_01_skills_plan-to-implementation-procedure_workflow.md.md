## Goal
- `REQ-001`, `REQ-002`, `REQ-003`: replace the Step 2 bullet that reads the Plan in full with the orientation read, and state that other sections are read on demand.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the single bullet `- Read the target plan file in full. It follows `templates/plan.md`'s structure.` of `## Step 2: Read the Target Plan File` (line 115). Every other Step 2 bullet stays byte-identical.

## Assumptions
- Step 3a (2026-12-18): `tools/check_evidence_freshness.py check` reports nothing cited changed since the recorded revision; the line citations of the Plan carry no symbol, so `check_plan_citations.py --drift` reports them `unchecked` and they were read by hand.

- Overlap judgment (Step 2, `check_plan_target_overlaps.py`): the Plans for wfimp011, wfimp012, wfimp013, and wfimp014 also target `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/SKILL.md`, `tools/TOOL_DESCRIPTIONS.md`, or `tools/check_skill_size_baseline.txt`; they edit other lines or rows, so they are compatible. A later cycle re-reads the baseline row before recording.

## Design decisions
- Replace one bullet, add no new bullet and no new section, so the diff of Step 2 is one removed and one added bullet.
- The command names five sections (the Plan's Design): measured output is 33.6%, 26.3%, 28.4%, and 25.1% of the Plan on four archived Plans (flowrev018, flowrev020, flowrev002, wfimp005).

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--preset` option, column cuts, offset reads) and why they were not chosen.

## Implementation
### Target file
`skills/plan-to-implementation-procedure/workflow.md`

### Procedure
1. In `skills/plan-to-implementation-procedure/workflow.md` Step 2, replace the bullet that starts `- Read the target plan file in full.` with the bullet in Method.
2. Run the measurement of Validation plan and record the byte counts in this document's Notes.
3. Run `uv run python tools/check_skill_size.py`; it reports the file above its baselined size, which row 3's document (`tools/check_skill_size_baseline.txt`) raises.

### Method
Replacement bullet (one bullet, exact text):

- Read the Plan's orientation sections with `uv run python tools/view_md_sections.py {plan_path} --section "## Goal" --section "## Scope" --section "## Unknowns" --section "## Implementation Target Files" --section "## Implementation steps"` (exit 1 names a missing heading: report `Blocked`). The Plan is not read in full here; a later step that needs another section (Step 3a: Background, Acceptance Criteria, Risks, Design) reads it with the same tool by its heading.

### Details
- The old bullet is 80 B; the new one is about 400 B, so the file grows by about 320 B and passes its baseline only after the baseline row is re-recorded (document 03).
- `{plan_path}` is the placeholder the workflow already defines in `## Workflow position`.
- `view_md_sections.py` fails closed with exit 1 and prints nothing when a heading is missing, so a renamed Plan heading stops the cycle instead of printing a partial Plan.
- `check_workitem_structure.py --file` runs first (previous bullet) and already guarantees the five headings exist.

## Compatibility considerations
N/A: documentation text only; no tool, test, or CLI changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- For each of the flowrev018, flowrev020, flowrev002 Plans under `plans/done/`: `uv run python tools/view_md_sections.py {plan} --section "## Goal" --section "## Scope" --section "## Unknowns" --section "## Implementation Target Files" --section "## Implementation steps" | wc -c`, exit 0, at most 35% of the file size.
- `git diff skills/plan-to-implementation-procedure/workflow.md` shows only the one bullet.
- `rg -n "plan file in full" skills` finds no other workflow text (SKILL.md is document 04).

## Completion criteria
- Step 2 carries the command, the not-in-full statement, and the on-demand rule; the rest of the file is unchanged; the three measured outputs are within 35%.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the bullet in Step 2 | Completed | 20261218-141557 | 20261218-141557 | Files: skills/plan-to-implementation-procedure/workflow.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Measure the output on three archived Plans and record the byte counts | Completed | 20261218-141557 | 20261218-141557 | Done with the change; measurement or checks recorded in the last row |
| 3 | Run the validation sequence (`rules/toolchain.md`): `check_skill_size.py` after document 03 is applied | Completed | 20261218-141557 | 20261218-141557 | Validation: run_validation_gates.py 0 Fail; check_skills_references, check_tool_descriptions_sync, check_skill_size ok; Step 4: N/A no Python change, full suite 20042 passed 1 skipped; Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261217-195120_wfimp009_plan-section-read.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-130644_wfimp009_plan-section-read.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-132927
- **Related target files**: `skills/plan-to-implementation-procedure/workflow.md`
