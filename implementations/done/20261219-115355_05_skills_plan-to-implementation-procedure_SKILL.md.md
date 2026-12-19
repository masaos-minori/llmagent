## Goal
Delete the reconciling sentence from the loading paragraph once Step 0 no longer instructs a full `workflow.md` read; keeping it would state an instruction that no longer exists (`REQ-004` sentence deletion).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is 5351 B against the 20480 B limit (headroom 15129 B); deleting the sentence removes 98 B.
- The sentence sits at line 39 of the loading paragraph; the surrounding paragraph, including the wins-over-clause, stays.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: commit `cb2300ff1` shrank the three pipeline workflow files to 39630, 30943, and 40591 B, so every byte figure cited in this document is the 2026-12-19 measurement, and the ceiling re-record lowers rows instead of raising them.
- No test asserts the wording this document changes; verification runs through the gates named in the Validation plan (`tools/check_skill_size.py`, `tools/check_skills_references.py`, `tools/check_skills_heading_cycles.py`).

## Design decisions
- Adopt the Plan's UNK-02 recommendation: remove the sentence (owner direction for this batch).

- The loading rule is stated once, in `rules/skill-runtime.md` "Pipeline skill loading order", and only pointed at elsewhere; every citation this Plan writes names `quickref.md` before `workflow.md`, in the shortened form of the canonical `routing.md:18-20` phrasing "`SKILL.md` + `quickref.md` + `workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order)".

## Alternatives considered

## Implementation
### Target file
`skills/plan-to-implementation-procedure/SKILL.md`

### Procedure
1. Delete the sentence "Loading the card and each Step as it is reached meets Step 0's instruction to read `workflow.md`." from the loading paragraph at line 39.
2. Keep every other sentence of the paragraph and the rest of the file unchanged.

### Method
One sentence deletion from a hand-maintained instruction file.

### Details
```
# After:
(the sentence is deleted; the surrounding paragraph keeps the card-first instruction and the wins-over-clause)
```

## Compatibility considerations

## Security considerations

## Rollback considerations

## Validation plan
- `rg -n "meets Step 0's instruction" skills/plan-to-implementation-procedure/SKILL.md` returns no line, and the paragraph still states that `workflow.md` wins over the card on any difference (AC-4).
- `uv run python tools/check_skills_references.py` exits 0 (AC-6).

## Completion criteria
The reconciling sentence is gone, the surrounding paragraph is intact including the wins-over-clause, and the references gate passes.

## Out of Scope

Every file except this document's Target file; the `## Step` bodies and headings of the three pipeline workflows; the content of the three `quickref.md` cards; `routing.md` and `rules/skill-runtime.md` (rule sources, read-only here); `tests/`; `docs/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the reconciling sentence per Implementation > Details | Completed | 20261219-131300 | 20261219-131328 | 5351 -> 5253 B (-98 B as planned). Details block Before half dropped after the change landed, per the detector hint (pre-edit text in commit 930a3a532) |
| 2 | Run the Validation plan commands | Completed | 20261219-131328 | 20261219-131931 | Targeted run (escalated: skills/*.md change, filtered full suite --testmon) 20160 passed 1 skipped |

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
- **Requirement ID**: `REQ-004` (reconciling-sentence deletion)
- **Source issue**: issues/20261218-151609_wfload001_step0-load-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-082624_wfload001_step0-load-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-115355
- **Related target files**: `skills/plan-to-implementation-procedure/SKILL.md`
