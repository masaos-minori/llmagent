## Goal
Set the three workflow ceiling rows to the post-edit measured sizes with dated comment lines, so each ceiling equals its accepted size and clears its `SHRUNK` advisory (`REQ-005` ceiling re-record).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Run this document only after the Step 1 edits of the seq 01, 02, and 03 procedure documents are applied: the values recorded here are those files' post-edit `wc -c` sizes (pre-edit 39630, 30943, 40591 B plus the measured replacements).
- Rows 21 (`skills/code-implementation/workflow.md` 41398), 29 (`skills/issue-to-plan/workflow.md` 39912), 40 (`skills/plan-to-implementation-procedure/workflow.md` 31150) each currently exceed its file's size and are `SHRUNK` advisory entries; the new values land below the old ceilings.
- `--update-baseline` MUST NOT be run: it would rewrite the file and tighten the unrelated `SHRUNK` entries the checker also reports (git-commit-and-sync and python-debug-root-cause rows), which the Plan keeps out of scope.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: commit `cb2300ff1` shrank the three pipeline workflow files to 39630, 30943, and 40591 B, so every byte figure cited in this document is the 2026-12-19 measurement, and the ceiling re-record lowers rows instead of raising them.
- No test asserts the wording this document changes; verification runs through the gates named in the Validation plan (`tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`).

## Design decisions
- Insert one new dated comment line directly above each row (below the existing 2026-12-18 wfimp013 comment) in the file's recorded form, so the comment history stays chronological.

- The loading rule is stated once, in `rules/skill-runtime.md` "Pipeline skill loading order", and only pointed at elsewhere; every citation this Plan writes names `quickref.md` before `workflow.md`, in the shortened form of the canonical `routing.md:18-20` phrasing "`SKILL.md` + `quickref.md` + `workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)".

## Alternatives considered

## Implementation
### Target file
`tools/check_skill_size_baseline.txt`

### Procedure
1. Measure `wc -c` of the three workflows after their Step 1 edits.
2. Set the tab-separated value of row 21, row 29, and row 40 to the measured sizes, editing only those three values.
3. Above each changed row, add one comment line in the file's existing form: `# Re-recorded at {measured} (2026-12-19, wfload001): Step 0 names the quickref card and the by-Step load rule; the ceiling equals the accepted size.`
4. Leave every other row, comment, and the header untouched.

### Method
Direct row edits in the baseline file (no `--update-baseline`); anchor each edit on the row's first token (the workflow path), not on line numbers, because inserting comment lines shifts later rows.

### Details
Each row is a path tab value line, e.g. the row whose first token is `skills/code-implementation/workflow.md`. The new comment for that row reads, with the measured value:
```
# After:
# Re-recorded at {measured} (2026-12-19, wfload001): Step 0 names the quickref card and the by-Step load rule; the ceiling equals the accepted size.
skills/code-implementation/workflow.md	{measured}
```

## Compatibility considerations

## Security considerations

## Rollback considerations

## Validation plan
- `wc -c` of each workflow equals the value on its row (AC-5).
- `uv run python tools/check_skill_size.py` exits 0 with no "grew from" regression line and with no `SHRUNK` advisory for the three target files; the two unrelated `SHRUNK` entries may remain (advisory is not a failure) (AC-5, AC-6).
- `git diff tools/check_skill_size_baseline.txt` shows exactly three changed values and three added comment lines (AC-5).

## Completion criteria
The three rows equal the measured post-edit sizes, each carries its dated wfload001 comment, the size gate passes with no target-file `SHRUNK` advisory, and no other row changed.

## Out of Scope

Every file except this document's Target file; the `## Step` bodies and headings of the three pipeline workflows; the content of the three `quickref.md` cards; `routing.md` and `rules/skill-runtime.md` (rule sources, read-only here); `tests/`; `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure post-edit sizes and re-record rows 21, 29, 40 with dated comments per Implementation > Details | Completed | 20261219-140922 | 20261219-140957 | `REQ-005`; run after seq 01-03 step 1 Files: tools/check_skill_size_baseline.txt Measured post-edit sizes 39741 / 31054 / 40719 B recorded on rows for issue-to-plan, plan-to-implementation-procedure, code-implementation; three dated wfload001 comments inserted, no other row touched. `--update-baseline` not run (out of scope): the two unrelated SHRUNK entries (git-commit-and-sync, python-debug-root-cause) remain |
| 2 | Run the Validation plan commands | Completed | 20261219-140958 | 20261219-141650 | Targeted run (escalated: tools/check_skill_size_baseline.txt change, filtered full suite --testmon) 20160 passed 1 skipped |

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
- **Requirement ID**: `REQ-005` (ceiling re-record)
- **Source issue**: issues/20261218-151609_wfload001_step0-load-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-082624_wfload001_step0-load-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-115355
- **Related target files**: `tools/check_skill_size_baseline.txt`
