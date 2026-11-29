## Goal
- Add one sentence to Step 7 naming the generator for the mechanical columns (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/issue-to-plan/workflow.md` only.

## Assumptions
- Row 1 (the tool) is implemented first, so the sentence names a tool that exists.
- Size (checked in Step 3a): 42351 B, ceiling 42533 B, headroom 182 B; the sentence is 114 B.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 13 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- One sentence appended to the Step 7 bullet that adds the Requirement Traceability subsection; no other Step 7 text changes.

## Alternatives considered
N/A: one sentence.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Edit the Step 7 bullet (`## Step 7: Add Traceability`, `:488`).

### Method
Use Edit; the bullet ends `Status is the Step 2 evidence classification of the Requirement.`

### Details
After `item, Status); Status is the Step 2 evidence classification of the Requirement.` add a new line with two-space indent: `  The mechanical columns come from `uv run python tools/generate_requirement_traceability.py plans/{filename}.md`.` (114 B).

## Compatibility considerations
N/A: instruction text; the tool is advisory and the hand-written table stays valid.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow.md` (at most 42533 B), `check_skills_references.py`, `check_skills_heading_cycles.py`.

## Completion criteria
Step 7 names the tool, the file is at most 42533 B, and the checks pass.

## Out of Scope
- Any other Step of the workflow; the baseline ceiling (flowopt013 lowers it later).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Step 7 sentence | Completed | 20261129-130500 | 20261129-130500 | Added the Step 7 sentence to skills/issue-to-plan/workflow.md (114 B; file 42466 B, headroom 67 B) |
| 2 | Run the three skill checkers and confirm at most 42533 B | Completed | 20261129-130500 | 20261129-130500 | skill checkers pass; at most 42533 B |
| 3 | N/A: no test | Completed | 20261129-130500 | 20261129-130500 | N/A: no test |
| 4 | N/A: no documentation | Completed | 20261129-130500 | 20261129-130500 | N/A: no documentation |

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
- **Requirement ID**: `REQ-007` (Step 7 sentence)
- **Source issue**: issues/20261127-120107_flowopt009_traceability-table-generator.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-122749_flowopt009_traceability-table-generator.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-125046
- **Related target files**: `skills/issue-to-plan/workflow.md`
