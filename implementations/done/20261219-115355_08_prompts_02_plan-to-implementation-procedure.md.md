## Goal
Name the skill's `quickref.md` before its `workflow.md` in the loader citation, so an agent launched from this prompt has a reason to load the card (`REQ-002` loader citation).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is 397 B with headroom above 20000 B under the 20480 B limit; the accepted replacement adds 40-60 B.
- Line 3 carries the citation sentence naming the `SKILL.md` and `workflow.md` paths and "Steps 0 to 4 in order, one Plan at a time".

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: commit `cb2300ff1` shrank the three pipeline workflow files to 39630, 30943, and 40591 B, so every byte figure cited in this document is the 2026-12-19 measurement, and the ceiling re-record lowers rows instead of raising them.
- No test asserts the wording this document changes; verification runs through the gates named in the Validation plan (`tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`).

## Design decisions
- Insert the quickref path as a third item in card-first order, keeping the trailing clause verbatim.

- The loading rule is stated once, in `rules/skill-runtime.md` "Pipeline skill loading order", and only pointed at elsewhere; every citation this Plan writes names `quickref.md` before `workflow.md`, in the shortened form of the canonical `routing.md:18-20` phrasing "`SKILL.md` + `quickref.md` + `workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)".

## Alternatives considered

## Implementation
### Target file
`prompts/02_plan-to-implementation-procedure.md`

### Procedure
1. In the citation at line 3, insert `skills/plan-to-implementation-procedure/quickref.md` between the `SKILL.md` path and the `workflow.md` path.
2. Keep the rest of the prompt unchanged.

### Method
One citation-sentence edit in a prompt loader file.

### Details
```
# After:
by following `skills/plan-to-implementation-procedure/SKILL.md`, `skills/plan-to-implementation-procedure/quickref.md`, and `skills/plan-to-implementation-procedure/workflow.md`, Steps 0 to 4 in order, one Plan at a time.
```

## Compatibility considerations

## Security considerations

## Rollback considerations

## Validation plan
- `rg -n "quickref\.md|workflow\.md" prompts/02_plan-to-implementation-procedure.md`: the `quickref.md` path appears before its `workflow.md` path (AC-2).
- `uv run python tools/check_skills_references.py` and `uv run python tools/run_validation_gates.py` exit 0 (AC-6).

## Completion criteria
The prompt names SKILL, quickref, workflow in that order with the trailing clause intact, and the gates pass.

## Out of Scope

Every file except this document's Target file; the `## Step` bodies and headings of the three pipeline workflows; the content of the three `quickref.md` cards; `routing.md` and `rules/skill-runtime.md` (rule sources, read-only here); `tests/`; `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the citation edit in Implementation > Details | Completed | 20261219-133355 | 20261219-133415 | `REQ-002` Files: prompts/02_plan-to-implementation-procedure.md 397 -> 453 B (+56 B). Details block Before half dropped after the change landed, per the detector hint (pre-edit text in commit 930a3a532) |
| 2 | Run the Validation plan commands | Completed | 20261219-133415 | 20261219-134119 | Targeted run (escalated: prompt .md change, filtered full suite --testmon) 20160 passed 1 skipped |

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
- **Requirement ID**: `REQ-002` (prompt loader citation order)
- **Source issue**: issues/20261218-151609_wfload001_step0-load-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-082624_wfload001_step0-load-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-115355
- **Related target files**: `prompts/02_plan-to-implementation-procedure.md`
