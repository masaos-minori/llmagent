## Goal
- State in Phase 6 of `skills/git-commit-and-sync/workflow.md` that `git commit` runs in the foreground with the longest command timeout the environment allows, so a long hook run needs no wait-and-poll turns.

## Priority
Low

## Scope
- **In-Scope**: one sentence in Phase 6 of `skills/git-commit-and-sync/workflow.md`.
- **Out-of-Scope**: hook contents or duration; a shared rule in `rules/ai-execution.md`; the hook-failure handling.
- **Dependencies**: N/A: none.

## Background
- Verified (Step 2): Phase 6 (`skills/git-commit-and-sync/workflow.md:200-340`) shows the `git commit` command and the hook-failure recovery, and says nothing about the command timeout; no skill or rule mentions a command timeout for commits (`rg timeout skills/git-commit-and-sync rules/ai-execution.md` finds none).
- Measured (Step 2): `uv run pre-commit run --files` on a commit-sized change (one new tool, its test, and `tools/TOOL_DESCRIPTIONS.md`) took 55 s with all 15 hooks passing. The Issue's "two to three minutes" is therefore not reproduced for this size; a commit that touches `docs/10_adr/` or many files runs more hooks, and chained gates and commits in one call exceeded 120 s in this session, so the default 120 s timeout is still too short for some commits.
- The Issue's `不明` (commit skill or shared rule) is decided here: the commit skill, because the Issue's target is Phase 6 and `rules/ai-execution.md` Tool Usage has no timeout rule; the sentence says the limit is what the environment allows, so it stays correct if the environment changes.
- Size (checked in Step 3): the file is 22706 B against a 22947 B ceiling, headroom 241 B; the sentence is 206 B.

## Problem
Without the rule, a commit that outlasts the default timeout moves to the background and needs extra turns.

## Reason for Change
Turns and tokens per commit; no correctness risk.

## Implementation Intent
One sentence in Phase 6, after the paragraph that explains the `-m` parts and the trailer, that does not touch the hook-failure handling.

## Requirements
- `REQ-001`: Phase 6 states: run `git commit` in the foreground with the longest command timeout the environment allows (600000 ms in Claude Code) and use a background run only when that limit is exceeded.
- `REQ-002`: the file stays at or below 22947 B and the hook-failure handling text is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify: add one sentence to Phase 6 | Phase 6 does not say how to run a long commit | `REQ-001`, `REQ-002`; AC-1, AC-2 | `## Phase 6: Commit` at `:200`; 22706 B, ceiling 22947 B, headroom 241 B (checked in Step 3) | `N/A: skills file, checked by the skill checkers` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/ai-execution.md` | Tool Usage has no timeout rule, so the sentence belongs in the skill | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): Phase 6 contains the sentence and it names the environment-dependent limit.
- AC-2 (`REQ-002`): `tools/check_skill_size.py`, `tools/check_skills_references.py`, and `tools/check_skills_heading_cycles.py` pass and the file is at most 22947 B; the lines of the hook-failure recovery are unchanged in the diff.

## Tests
- `REQ-001`, `REQ-002`: the three skill checkers and a diff review.

## Documentation Impact
Yes. One sentence in the workflow (`REQ-001`); `docs/*.md` is not affected.

## Assumptions
- Placing the sentence in the commit skill is sufficient; a shared rule is a separate decision (Out-of-Scope).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The typical hook duration of a large commit | Only a 55 s sample was measured | None needed: the sentence states the rule, not a duration | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify | Medium: every commit cycle reads it | 5 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path A (1 target row, no interface or schema change). Direct verification: the sentence goes in Phase 6 after the paragraph "Omit the `-m` parts ... blank line." (`:206-207`), before "Then verify:".
- Predictable fallout check: skill size: 206 B against 241 B headroom, recorded above; module size, pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Add the sentence (`REQ-001`, `REQ-002`)**
   - [ ] Insert the sentence in Phase 6 of `skills/git-commit-and-sync/workflow.md` (`REQ-001`, `REQ-002`).
2. **Phase 2: Validation (`REQ-002`)**
   - [ ] Run the three skill checkers and review the diff; no deploy step, since no `scripts/` or `config/` file changes (`REQ-002`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Checkers | `uv run python tools/check_skill_size.py`; `check_skills_references.py`; `check_skills_heading_cycles.py` | exit 0; at most 22947 B |

## Risks
- **Risk**: the 600000 ms value is environment-specific → **Mitigation**: the sentence says "the longest command timeout the environment allows" and gives 600000 ms only as the Claude Code value.
- **Risk**: a foreground commit blocks on a hook that hangs → **Mitigation**: the sentence leaves the Attempt Limit and the hook-failure recovery unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the sentence | Completed | — | 20261129-130256 |  |
| 2 | Validation | Completed | — | 20261129-130600 | skill checkers pass; diff review: one paragraph added; full suite passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-125047_01_skills_git-commit-and-sync_workflow.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120108_flowopt010_foreground-commit-timeout.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-122951
- **Evidence revision**: afb0a5a7f28b6cd6883028ba333e97a5d155aa26
- **Related target files**: `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 1 | `skills/git-commit-and-sync/workflow.md` | 1 | AC-1 | skill checkers | Explicit in issue |
| REQ-002 | Required Changes 2; Constraints | `skills/git-commit-and-sync/workflow.md` | 1, 2 | AC-2 | skill checkers; diff review | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-125047 -->