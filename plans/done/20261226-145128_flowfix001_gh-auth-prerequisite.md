## Goal
- The pull request route checks authentication with a call that returns on the development host, and creates the pull request after its own branch push.

## Priority
High

## Scope
- **In-Scope**: Steps 1 and 3 of the section "Phase 8: pull request route".
- **Out-of-Scope**: Branch protection settings; the merge conditions of the route; any direct push fallback; the token's permissions.
- **Dependencies**: N/A: none

## Background
Step 1 of the route requires `gh auth status` to exit 0, and step 3 creates the pull request with `--fill`.

## Problem
On 2026-12-26 `gh auth status` exited 124 under a 30 s timeout while authenticated `gh` calls succeeded, and `gh pr create --fill` could not compute a title because no local branch had the pushed name.

## Reason for Change
A run that stops in the route leads to direct pushes that skip the required checks.

## Implementation Intent
Check authentication with one API read using the same token, and pass the title and body explicitly from the commits being published.

## Requirements
- `REQ-001`: Step 1 runs `timeout 30 gh api user --silent`; a non-zero exit stops the run, and the token is never printed.
- `REQ-002`: Step 3 passes `--title` and `--body` built from the commits in `@{u}..HEAD`, so it needs no local branch named `{branch}`.
- `REQ-003`: A refused `gh pr create` ends the run as not finished, with the message of `gh` and, for `Resource not accessible by personal access token`, the note that the token needs pull request write permission.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow-edge.md` | Modify steps 1 and 3 of "Phase 8: pull request route". | Both steps failed on the development host. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `skills/git-commit-and-sync/workflow-edge.md` step 1 `gh auth status`, step 3 `gh pr create --base master --head {branch} --fill` (checked in Step 3) | N/A: instruction file | Verified |

### Direct route details
- `skills/git-commit-and-sync/workflow-edge.md`: location: "Phase 8: pull request route" steps 1 and 3; method: replace the step 1 command with `timeout 30 gh api user --silent`; in step 3 replace `--fill` with `--title "$(git log -1 --format=%s)" --body "$(git log --format='- %s' @{u}..HEAD)"`, state that the body ends with the session's pull request attribution line when one exists, and add the refusal report of REQ-003; validation: `uv run python tools/check_skill_size.py` and `uv run python tools/check_skills_references.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/git-commit-and-sync/SKILL.md` | States that a failed or unknown result means the run is not finished; the wording must stay consistent. | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `timeout 30 gh api user --silent` exits 0 with the host's token and non-zero with `GH_TOKEN=invalid`, and the section no longer names `gh auth status`.
- `AC-2` (`REQ-002`): Step 3 contains `--title` and `--body` and no `--fill`; with a token that may create pull requests, it creates one after the step 2 push.
- `AC-3` (`REQ-003`): Step 3 states the not-finished report for a refused `gh pr create`.

## Tests
Manual: the step 1 command with a valid and an invalid token; one real run of the route once the token has the permission.

## Documentation Impact
N/A: the change is confined to the skill file in the target table; no `docs/` file describes these commands.

## Assumptions
- The session's worktree branch tracks `origin/master`, so `@{u}..HEAD` lists the published commits.
- `gh api user` proves that the token authenticates; it does not prove pull request write permission, which only the create call shows.
- Overlap with Plan planclose001 on the skill file is compatible: it adds a commit trailer rule and does not edit steps 1 or 3 of the route.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Why `gh auth status` does not return on the host. | No trace of the hanging call. | Not needed for this change. | False |
| UNK-02 | Whether step 3 succeeds end to end. | `gh pr create` is refused for the current token. | The owner grants pull request write permission, then one run of the route. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
`gh api user` is chosen over `gh pr list` because it needs no repository argument and prints nothing with `--silent`.

`--title` and `--body` are chosen over creating a local branch, so the route leaves no extra branch to delete.

Fallout check: the skill file is 5872 B of 20480 B (`uv run python tools/check_skill_size.py --headroom`). `rg -n "gh auth|gh pr create"` outside `done/` finds no other copy of these two commands.

## Implementation steps
1. **Phase 1: Route commands**
   - [ ] Replace the step 1 command and the step 3 `--fill` option (REQ-001, REQ-002; `skills/git-commit-and-sync/workflow-edge.md`)
   - [ ] State the report for a refused pull request creation (REQ-003; `skills/git-commit-and-sync/workflow-edge.md`)
   - [ ] Run the step 1 command with both tokens and the two checkers (AC-1, AC-3; `skills/git-commit-and-sync/workflow-edge.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| step 1 command | Manual | `timeout 30 gh api user --silent`, then with `GH_TOKEN=invalid` | exit 0, then non-zero | exit 0 and exit 1; the present `gh auth status` exits 124 |
| step 3 command | Integration | one run of the route | pull request created | Not run on host: the token lacks the permission; hand off to the owner |
| skill file | Static | `uv run python tools/check_skill_size.py` | no new violation | no new violation |

## Risks
- **Risk**: A later `gh` change makes `gh api user` pass for a token that cannot push → **Mitigation**: the push and the create call keep their own stop conditions.
- **Risk**: The owner does not grant the permission, so the route still cannot finish → **Mitigation**: REQ-003 reports the cause by name.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the step 1 and step 3 commands and report a refused creation | Completed | — | — | Files: skills/git-commit-and-sync/workflow-edge.md. AC-2 end-to-end run not performed yet. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-113127_flowfix001_gh-auth-prerequisite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-145128
- **Evidence revision**: ed6c18a1c61742882b41be78f035f5c839692b1b
- **Related target files**: `skills/git-commit-and-sync/workflow-edge.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: replace the step 1 command | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | Step 1 command with both tokens | Derived from confirmed evidence |
| REQ-002 | Problem: step 3 failure | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | One run of the route | Confirmed by repository evidence |
| REQ-003 | Required Changes: report a missing write permission | `skills/git-commit-and-sync/workflow-edge.md` | 1 | AC-1, AC-2, AC-3 | Review of step 3 | Explicit in issue |
