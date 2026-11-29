## Goal
- Add one sentence to Phase 6 stating that `git commit` runs in the foreground with the longest command timeout the environment allows (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `skills/git-commit-and-sync/workflow.md` only.

## Assumptions
- Size (checked in Step 3a): 22706 B, ceiling 22947 B, headroom 241 B; the sentence is 206 B.
- Measured in Step 2: a commit-sized `pre-commit` run took 55 s; larger commits and chained gates exceeded the 120 s default.
- Verified at the Plan's evidence revision (`tools/check_evidence_freshness.py check`: 6 unchanged, 0 changed); the cited lines were re-read in Step 3a and hold.
- Overlap judgment (Step 2): `tools/TOOL_DESCRIPTIONS.md` is also targeted by the adrr009 and adrr011 Plans; this Plan only adds two rows, a compatible overlap.

## Design decisions
- The sentence names the limit as environment-dependent (600000 ms in Claude Code) and leaves the hook-failure recovery text untouched.

## Alternatives considered
Put the rule in `rules/ai-execution.md` Tool Usage, rejected: that is a separate decision and the Issue targets Phase 6.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow.md`

### Procedure
Edit Phase 6 (`## Phase 6: Commit`, `:200`) after the paragraph at `:206-207`.

### Method
Use Edit; insert a new paragraph between `...blank line.` (the end of the paragraph that starts `Omit the -m parts`) and `Then verify:`.

### Details
After the paragraph that ends `so it stays separated from the body by a blank line.` add: `Run `git commit` in the foreground with the longest command timeout the environment allows (600000 ms in Claude Code): hooks can take over two minutes. Use a background run only when that limit is exceeded.` (206 B).

## Compatibility considerations
N/A: instruction text; the hook-failure recovery below it is unchanged.

## Security considerations
N/A: instruction text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` (at most 22947 B), `check_skills_references.py`, `check_skills_heading_cycles.py`; review the diff: only the one paragraph is added.

## Completion criteria
Phase 6 contains the sentence, the file is at most 22947 B, the checks pass, and the hook-failure lines are unchanged.

## Out of Scope
- Hook contents or durations; `rules/ai-execution.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sentence to Phase 6 | Completed | 20261129-130500 | 20261129-130500 | Added the foreground-commit sentence to Phase 6 of skills/git-commit-and-sync/workflow.md (file 22914 B, headroom 33 B) |
| 2 | Run the three skill checkers and review the diff | Completed | 20261129-130500 | 20261129-130500 | skill checkers pass; at most 22947 B; diff adds only the one paragraph |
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
- **Requirement ID**: `REQ-001` (the foreground rule), `REQ-002` (size and unchanged recovery text)
- **Source issue**: issues/20261127-120108_flowopt010_foreground-commit-timeout.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-122951_flowopt010_foreground-commit-timeout.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-125047
- **Related target files**: `skills/git-commit-and-sync/workflow.md`
