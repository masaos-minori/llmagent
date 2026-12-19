## Goal
Replace the final clause of Step 0's read list so it names the quickref card and points at the Pipeline skill loading order instead of instructing a full read of this workflow (`REQ-001` Step 0 wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Current size 39630 B against the 39912 B ceiling row (row 29); the accepted replacement measures +111 B, so the post-edit size stays under the ceiling; the row itself is re-recorded by `implementations/{pass}_{13}_tools_check_skill_size_baseline.txt.md` (seq 13), not by this document.
- Line 78 holds the tail "`SKILL.md` (this skill), and this file." of the read-list sentence.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: commit `cb2300ff1` shrank the three pipeline workflow files to 39630, 30943, and 40591 B, so every byte figure cited in this document is the 2026-12-19 measurement, and the ceiling re-record lowers rows instead of raising them.
- No test asserts the wording this document changes; verification runs through the gates named in the Validation plan (`tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`).

## Design decisions
- Reuse the Plan's accepted canonical clause verbatim (measured at +111 B in the Plan's Step 3); the comment above the regex-free Step 0 text keeps no separate rule copy.

- The loading rule is stated once, in `rules/skill-runtime.md` "Pipeline skill loading order", and only pointed at elsewhere; every citation this Plan writes names `quickref.md` before `workflow.md`, in the shortened form of the canonical `routing.md:18-20` phrasing "`SKILL.md` + `quickref.md` + `workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)".

## Alternatives considered

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
1. Measure `wc -c skills/issue-to-plan/workflow.md`.
2. In the Step 0 read-list sentence (lines 76-78), replace the tail "`SKILL.md` (this skill), and this file." with the canonical clause; keep every other word of the read list, the following paragraph, and every Step heading and body unchanged.
3. Re-measure `wc -c` and confirm the increase is about 111 B and the total is at most 39912 B (the ceiling is re-recorded later by seq 13).

### Method
One clause replacement inside the Step 0 paragraph of a hand-maintained instruction file; no other line of the file changes.

### Details
```
# After:
`SKILL.md` and `quickref.md` (this skill); load `workflow.md` by Step as reached (`rules/skill-runtime.md` Pipeline skill loading order), not in full.
```
The replacement may re-wrap the sentence across lines; stay inside the same Step 0 paragraph.

## Compatibility considerations

## Security considerations

## Rollback considerations

## Validation plan
- `rg -n "and this file" skills/issue-to-plan/workflow.md` returns no line (AC-1).
- `wc -c skills/issue-to-plan/workflow.md` at most 39912 B; `uv run python tools/check_skill_size.py` exits 0 with no "grew from" regression line (AC-5, AC-6).
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` exit 0 (AC-6).
- `git diff skills/issue-to-plan/workflow.md` touches only the Step 0 read-list lines (AC-6).

## Completion criteria
Step 0 names `quickref.md` and the `rules/skill-runtime.md` Pipeline skill loading order pointer, no "and this file" tail remains in this file, the size stays under the recorded ceiling, and the three gates pass.

## Out of Scope

Every file except this document's Target file; the `## Step` bodies and headings of the three pipeline workflows; the content of the three `quickref.md` cards; `routing.md` and `rules/skill-runtime.md` (rule sources, read-only here); `tests/`; `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the Step 0 clause replacement in Implementation > Details | Completed | 20261219-124119 | 20261219-124141 | `REQ-001` Files: skills/issue-to-plan/workflow.md |
| 2 | Run the Validation plan commands | Completed | 20261219-124450 | 20261219-153145 | gates only; no test changes Step 3e: check_skill_size (39741 vs 39912 ceiling, no regression), check_skills_references, check_skills_heading_cycles Pass. Details block: the Before half was dropped after the change landed, per the detector hint; the pre-edit procedure text is in commit 930a3a532 Step 5-6: N/A no docs/00_index.md task-scope mapping for the changed skill file Batch end-of-run validation: 10 consecutive filtered full parallel runs each 20160 passed 1 skipped; check_skill_size exits 0 with 0 B headroom at the re-recorded 39741 B ceiling; order sweep shows SKILL then quickref then workflow in the three prompts and three commands |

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
- **Requirement ID**: `REQ-001` (Step 0 read-list wording)
- **Source issue**: issues/20261218-151609_wfload001_step0-load-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-082624_wfload001_step0-load-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-115355
- **Related target files**: `skills/issue-to-plan/workflow.md`
