## Goal
- Remove the two regions from Step 6 of `skills/issue-to-plan/workflow.md` and add the pointer bullet (`REQ-002`); record the measurement in the commit message (`REQ-003`).

## Scope
**Release unit**: step6-move

- In scope: `skills/issue-to-plan/workflow.md` only.

## Assumptions
- Row 1 is implemented first, so the pointer names a section that exists.
- Net saving about 1500 B (1760 B removed, a 260 B pointer added).
- Measurement for the commit message: standalone unknown or risk files 34 of 3202 Plans, release units 166 of 3202, gated procedures 56 of 10897, superseded 41 of 10897, Path B 467 of 1106.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 10 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- The pointer replaces the first region in place; the second region is removed; the bullets between them stay.

## Alternatives considered
N/A: the moved text is the mechanism, not a choice.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Edit `## Step 6: Analyze Unknowns and Risks` (`:422`) with a script that uses the same anchors as row 1.

### Method
One scripted edit of `skills/issue-to-plan/workflow.md`; compare before and after with `git diff`.

### Details
1. With the extraction of row 1, build the new text as t[:a] + the pointer + t[b:c] + t[d:] (the pointer replaces region A; t[b:c] is the unchanged middle bullets; region B is dropped).
2. The pointer is exactly: `- Standalone `issues/{timestamp}_unknowns.md` / `issues/{timestamp}_risks.md` files, only when a Blocking Unknown or an incomplete mitigation needs one: load `skills/issue-to-plan/workflow-edge.md` and follow its "Step 6: unknown and risk issue files" section.`
3. Write `skills/issue-to-plan/workflow.md`.

## Compatibility considerations
N/A: instruction text; `SKILL.md` cites Step 6 by number only.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `git diff skills/issue-to-plan/workflow.md` shows only the two removals and the one pointer line; the other Step 6 bullets are untouched.
- `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` (about 40966 B), `check_skills_references.py`, `check_skills_heading_cycles.py`.

## Completion criteria
The regions are gone, one pointer exists, the diff is limited to that, and the checks pass.

## Out of Scope
- The baseline (row 3); the edge file (row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the regions and add the pointer | Completed | 20261129-140500 | 20261129-140500 | Removed the two regions and added the pointer in skills/issue-to-plan/workflow.md (42466 -> 40965 B) |
| 2 | Verify the diff and run the skill checkers | Completed | 20261129-140500 | 20261129-140500 | git diff limited to the two removals and the pointer line; skill checkers pass |
| 3 | N/A: no test | Completed | 20261129-140500 | 20261129-140500 | N/A: no test |
| 4 | N/A: no documentation | Completed | 20261129-140500 | 20261129-140500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-002` (remove the regions, add the pointer), `REQ-003` (record the measurement)
- **Source issue**: issues/20261127-120111_flowopt013_step0-load-reduction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-124242_flowopt013_step0-load-reduction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134650
- **Related target files**: `skills/issue-to-plan/workflow.md`
