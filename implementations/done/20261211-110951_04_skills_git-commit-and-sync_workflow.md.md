## Goal
Name `git worktree`, not `git stash`, for baseline checks, without growing the file (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is exactly at its ceiling: `check_skill_size.py --headroom` reports 22914 B against 22914 B (headroom 0 B, checked in Step 3a).
- Phase 6 already says "Do not recreate, revert, or `git stash pop` anything" (around line 221).

## Design decisions
- Add one clause to that Phase 6 sentence and remove at least as many bytes from a wordy sentence of the same file (a candidate is the explanation of the hook stash in the same paragraph); measure before and after.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow.md`

### Procedure
1. Measure `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`.
2. Edit the Phase 6 sentence to add: check a baseline in a `git worktree`, never with `git stash`.
3. Shorten words elsewhere in the file until the measured size is at most 22914 bytes.
4. Re-measure and run the reference checkers.

### Method
- Net size zero or smaller; do not remove a rule or a stop condition, only wording.

### Details
- No symbols. Keep the forbidden-command list in `SKILL.md` consistent; do not edit `SKILL.md`.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The workflow names `git worktree` for baseline checks and the file is at most 22914 bytes (`REQ-003`).

## Out of Scope
- Other skill files; `SKILL.md` Core rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the clause and offset the bytes | Completed | 20261211-141005 | 20261211-141005 | Files: skills/git-commit-and-sync/workflow.md. Phase 6 clause added: never check a baseline with `git stash`: use a `git worktree`; offset by shortening two wordy sentences of the same paragraph (the hook-stash restore clause and the split-staging parenthetical); no rule or stop condition removed; SKILL.md untouched and stays consistent |
| 2 | Measure the size and run the validation gates | Completed | 20261211-141005 | 20261211-141005 | check_skill_size --headroom: 22891 B against the 22914 B ceiling (headroom 23 B, net -23 B, no regression); run_validation_gates.py: all 10 reported gates Pass (check_skill_size, check_skills_references, check_skills_heading_cycles included); plan-batch: row maps to the validation-sequence row and stayed In Progress until the end-of-batch full suite: 19251 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261211-104222_gitrename001_detect-split-archival-renames.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105400_gitrename001_detect-split-archival-renames.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110951
- **Related target files**: `skills/git-commit-and-sync/workflow.md`
