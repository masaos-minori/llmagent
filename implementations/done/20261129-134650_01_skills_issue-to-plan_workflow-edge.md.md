## Goal
- Add `### Step 6: unknown and risk issue files` to `skills/issue-to-plan/workflow-edge.md` holding the two Step 6 regions verbatim, in their original order (`REQ-001`).

## Scope
**Release unit**: step6-move

- In scope: `skills/issue-to-plan/workflow-edge.md` only.

## Assumptions
- Row 2 removes the regions from `workflow.md` afterwards; between the two rows the text exists twice.
- Size (checked in Step 3a): the edge file is 6315 B, headroom 14165 B; the section adds about 1770 B.
- Region sizes (checked in Step 3a): 940 B and 820 B.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 10 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- Verbatim copy, no edit of the moved text; the two regions keep their original order, so "the zero-padded sequence rule below" still resolves.

## Alternatives considered
Use `tools/move_markdown_section.py`, rejected: it writes two files in one call, against the one-file-per-procedure rule.

## Implementation
### Target file
`skills/issue-to-plan/workflow-edge.md`

### Procedure
Add the heading by Edit between the `### Step 5: design decisions (Path B only)` section and `### Step 8c: re-entry after a failed Step 8`, then add the two regions under it.

### Method
Create the section with a one-off script that reads the regions from `skills/issue-to-plan/workflow.md` (read-only) and writes only the edge file.

### Details
1. Compute the two regions with this extraction (read-only):
```
import re
t = open("skills/issue-to-plan/workflow.md", encoding="utf-8").read()
a = t.index("- Write any generated `issues/{timestamp}_unknowns.md`")
b = t.index("(same as Step 5).", a) + len("(same as Step 5).")
c = t.index("- Reuse the base timestamp from Step 5")
d = t.index("
---", c)
region_a, region_b = t[a:b], t[c:d].rstrip("
")
```
2. Insert directly before the line `### Step 8c: re-entry after a failed Step 8` the heading line `### Step 6: unknown and risk issue files`, a blank line, region A, a newline, region B, and a blank line (the bullets between the two regions in `workflow.md` are not moved).
3. Write the edge file only.

## Compatibility considerations
N/A: adds a section; the edge file's other sections are unchanged, and `workflow.md` does not cite the section until row 2.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Compare: for each of region A and region B, the whitespace-collapsed text of the region occurs in the whitespace-collapsed edge text, and region A comes before region B in the edge section.
- `uv run python tools/check_skill_size.py --headroom skills/issue-to-plan/workflow-edge.md` (below 20480 B), `check_skills_references.py`, `check_skills_heading_cycles.py`.

## Completion criteria
The section exists between Step 5 and Step 8c, both regions are present whitespace-normalized and in order, and the checks pass.

## Out of Scope
- `workflow.md` (row 2); the baseline (row 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the heading and the two regions | Completed | 20261129-140500 | 20261129-140500 | Added ### Step 6: unknown and risk issue files to skills/issue-to-plan/workflow-edge.md (file 8120 B); both regions present whitespace-normalized and in order |
| 2 | Compare each region with the original | Completed | 20261129-140500 | 20261129-140500 | compared against git show HEAD:skills/issue-to-plan/workflow.md: True True; skill checkers pass |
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
- **Requirement ID**: `REQ-001` (receive the regions verbatim)
- **Source issue**: issues/20261127-120111_flowopt013_step0-load-reduction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-124242_flowopt013_step0-load-reduction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134650
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`
