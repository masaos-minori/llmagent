## Goal
Hold the pull request route (REQ-001, REQ-002, REQ-003: push, gated merge, `gh` prerequisite).

## Scope
**Release unit**: N/A: not part of a release unit
- This document changes `skills/git-commit-and-sync/workflow-edge.md` only.

## Assumptions

- The other Frozen Plans that target `skills/git-commit-and-sync/` change different sections (compatible); the session worktree Plan is implemented after this one.
- The owner must approve the permission change in `AGENTS.md` before implementation starts.
- Rebase merging is allowed by the repository (Needs confirmation; the route stops if it is not).

## Design decisions
- One bounded route in the edge file, used by both the main tree and worktrees.
- `--match-head-commit` keeps a later push from being merged unchecked.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/git-commit-and-sync/workflow-edge.md`
### Procedure
1. Add the section `### Phase 8: pull request route` before `### Rebase (only when histories have diverged)`.
2. Change step 4 of `### Parallel session worktree`: replace the direct push to master with a reference to the new section.
3. Change step 5 of that section: remove the worktree only after the route ended (merged, or reported as not finished).
4. Add to the intro line that the file also holds the push route.
### Method
Write the steps below as a numbered list with the commands in inline code.
### Details
1. Prerequisite: `timeout 30 gh auth status` exits 0. Otherwise stop and report the run as not finished; the commit stays local. The token comes from the GH_TOKEN environment variable or from `gh auth login --insecure-storage` (plain file); a desktop keyring read hangs without a session bus. Never print the token.
2. Branch: `work/{id}-{short SHA}` with the id of the work item, else `work/{short SHA}`; a new name per push, because a rebase merge leaves the old remote branch behind with different commits. Push with `git push origin HEAD:refs/heads/{branch}`. A rejection stops the run; never force.
3. Pull request: reuse an open one for the branch (`timeout 60 gh pr view {branch} --json state,url`), else `timeout 60 gh pr create --base master --head {branch} --fill`. It publishes every commit in `@{u}..HEAD`; list the ones this run did not create.
4. Checks: `timeout 540 gh pr checks {branch} --watch --fail-fast` (tool timeout 600000 ms). Exit 0: passed. A "no checks reported" answer or exit 8 or 124: run again, at most 3 runs, waiting 30 s after "no checks reported". Any other non-zero exit: failed. After 3 runs without exit 0 or a failure: unknown.
5. Merge only after exit 0: `timeout 60 gh pr merge {branch} --rebase --match-head-commit {pushed SHA}`. Never `--admin`, `--auto`, or `--delete-branch`. If rebase merging is refused, stop and report; do not choose another method.
6. Confirm `gh pr view {branch} --json state` reports the merged state, then `git fetch`.
7. Report: the run is finished only when merged. Otherwise report not finished, with the pull request URL and the failed or unknown checks. A direct push to master happens only on a live instruction of the user for this run, and is reported as bypassing the checks.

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
- The section exists and step 4 of the worktree section names it.
- No command in the file pushes to master.
- The merge command follows the passed condition.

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261226-074449_cigate001_require-ci-before-master.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-075324_cigate001_require-ci-before-master.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-080215
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`
