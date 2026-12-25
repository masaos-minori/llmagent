## Goal
State the pull request route in the skill overview and rules (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- This document changes `skills/git-commit-and-sync/SKILL.md` only.

## Assumptions

- The other Frozen Plans that target `skills/git-commit-and-sync/` change different sections (compatible); the session worktree Plan is implemented after this one.
- The owner must approve the permission change in `AGENTS.md` before implementation starts.
- Rebase merging is allowed by the repository (Needs confirmation; the route stops if it is not).

## Design decisions
- The rules cite the edge section instead of repeating its commands.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/git-commit-and-sync/SKILL.md`
### Procedure
1. Front matter and `## When to use`: replace the automatic push wording with: open a pull request and merge it once its checks pass.
2. Phase overview row 8: name the route and its finish condition.
3. `## Fast path`: say that Phase 8 runs the route and that the run is not finished until the merge.
4. `## Core rules`, bullet starting "Push automatically (Phase 8)": rewrite for the branch push, pull request, and merge after passed checks.
5. In its sub-bullets, keep the no-force, recheck, and live-instruction rules; apply the rejection rule to the branch push.
### Method
Edit in place; keep `## Core rules` command bans unchanged.
### Details
- Add one rule: a failed or unknown check result means not finished, and no `--admin` merge.
- State that no approval prompt is needed for the session's own pull request, matching `AGENTS.md` Execution policy.

## Compatibility considerations
N/A: instruction text only.

## Security considerations
N/A: no new secret handling in this file.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_skill_size.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Overview, fast path, and core rules describe the same route.
- No text describes a direct push to master as the default.

## Out of Scope

- CI job contents and repository settings.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in Implementation | Completed | — | — |  |
| 2 | Run the validation plan | Completed | — | — |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-074449_cigate001_require-ci-before-master.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075324_cigate001_require-ci-before-master.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-080215
- **Related target files**: `skills/git-commit-and-sync/SKILL.md`
