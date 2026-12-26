# Replace the gh auth status prerequisite of the pull request route

## Priority
High

## Summary
The pull request route stops when `gh auth status` fails, although authenticated `gh` calls succeed. Check authentication in a way that matches what the route needs.

## Background
`skills/git-commit-and-sync/workflow-edge.md` section "Phase 8: pull request route", step 1, requires `timeout 30 gh auth status` to exit 0.

## Problem
`Operationally observed` on 2026-12-26 on the development host, with `GH_TOKEN` set and no D-Bus session: `timeout 30 gh auth status` exited 124, while `gh api user`, `gh pr list`, and `gh pr view` succeeded.

Step 3 also failed on the same day: `gh pr create --base master --head {branch} --fill` reported that it could not compute title or body defaults, because step 2 pushes `HEAD:refs/heads/{branch}` and creates no local branch of that name (`Operationally observed`).

## Reason for Change
A run that stops at step 1 cannot publish through a pull request. On 2026-12-26 `master` received direct pushes that skipped the two required checks, and its CI failed for several hours.

## Implementation Intent
Verify authentication with a call that uses the same token and API as the route. Keep the stop on a real authentication failure and the rule that the token is never printed.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow-edge.md`

## Required Changes
- Replace the step 1 command.
- Make step 3 work when no local branch has the pushed name.
- State how a missing pull request write permission is reported, since a read call does not prove it.

## Constraints
Never print the token. No interactive login inside the route.

## Acceptance Criteria
- Step 1 succeeds on the host above.
- Step 1 fails with an invalid token.
- Step 3 creates the pull request after the step 2 push.
- A failure of `gh pr create` still ends the run as not finished.

## Testing Expectations
Manual run of the new command with a valid and with an invalid `GH_TOKEN`. `uv run python tools/check_skill_size.py`.

## Documentation Impact
Only the skill file above.

## Out of Scope
Branch protection settings; the merge conditions of the route.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: why `gh auth status` does not return on this host.
- `Operationally observed` on 2026-12-26: `gh pr create` answered `Resource not accessible by personal access token (createPullRequest)`. The owner has to grant the token pull request write permission; the route cannot work before that.

## AI Implementation Instruction
Change steps 1 and 3 only. Do not add a fallback that pushes directly to `master`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-113127
- **Related target files**: skills/git-commit-and-sync/workflow-edge.md
