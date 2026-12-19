## Goal
Replace the final item of Step 0's read list with a card item and a `rules/skill-runtime.md` item stating the by-Step load, so this workflow names both the card and the rule its Step 0 previously could not reach (`REQ-001` Step 0 wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Current size 40591 B against the 41398 B ceiling row (row 21); the accepted replacement measures +115 B, so the post-edit size stays under the ceiling; the row itself is re-recorded by the seq 13 baseline document.
- Line 170 holds the list item "- `SKILL.md` (this skill), and this file."; `rg -n "skill-runtime" skills/code-implementation/workflow.md` currently returns no line, which the replacement fixes.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: commit `cb2300ff1` shrank the three pipeline workflow files to 39630, 30943, and 40591 B, so every byte figure cited in this document is the 2026-12-19 measurement, and the ceiling re-record lowers rows instead of raising them.
- No test asserts the wording this document changes; verification runs through the gates named in the Validation plan (`tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`).

## Design decisions
- This workflow's Step 0 list uses two list items instead of a sentence clause, because its read list is item-form: the first item adds `rules/skill-runtime.md` to this skill's Step 0 loads, the second states the by-Step load of `workflow.md`.

- The loading rule is stated once, in `rules/skill-runtime.md` "Pipeline skill loading order", and only pointed at elsewhere; every citation this Plan writes names `quickref.md` before `workflow.md`, in the shortened form of the canonical `routing.md:18-20` phrasing "`SKILL.md` + `quickref.md` + `workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)".

## Alternatives considered

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
1. Measure `wc -c skills/code-implementation/workflow.md`.
2. Replace the Step 0 item at line 170 with the two items in Details; keep the surrounding items ("Code-change skills" paragraph and the items above) unchanged.
3. Re-measure `wc -c` and confirm the increase is about 115 B and the total is at most 41398 B.

### Method
One list-item replacement expanded to two items inside the Step 0 list; no other line of the file changes.

### Details
```
# After:
- `SKILL.md`, `quickref.md` (this skill), and `rules/skill-runtime.md` (Pipeline skill loading order).
- `workflow.md`: load a Step only when it is reached, not in full.
```

## Compatibility considerations

## Security considerations

## Rollback considerations

## Validation plan
- `rg -n "and this file" skills/code-implementation/workflow.md` returns no line (AC-1).
- `rg -n "skill-runtime" skills/code-implementation/workflow.md` names Step 0 (the rule is reachable from this workflow now) (AC-1).
- `wc -c skills/code-implementation/workflow.md` at most 41398 B; `uv run python tools/check_skill_size.py` exits 0 with no "grew from" regression line (AC-5, AC-6).
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skills_heading_cycles.py` exit 0 (AC-6).
- `git diff skills/code-implementation/workflow.md` touches only the Step 0 read-list lines (AC-6).

## Completion criteria
Step 0 names `quickref.md` and `rules/skill-runtime.md` Pipeline skill loading order, no "and this file" item remains in this file, the size stays under the recorded ceiling, and the three gates pass.

## Out of Scope

Every file except this document's Target file; the `## Step` bodies and headings of the three pipeline workflows; the content of the three `quickref.md` cards; `routing.md` and `rules/skill-runtime.md` (rule sources, read-only here); `tests/`; `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the Step 0 item replacement in Implementation > Details | Completed | 20261219-125951 | 20261219-130007 | Measured 40591 before, 40719 after (+128 B, plan estimate was +115 B), ceiling row 21 = 41398 B |
| 2 | Run the Validation plan commands | Completed | 20261219-130017 | 20261219-130633 | Targeted run (escalated: skills/*.md change, filtered full suite --testmon) 20160 passed 1 skipped |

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
- **Related target files**: `skills/code-implementation/workflow.md`
