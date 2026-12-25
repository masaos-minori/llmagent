# Make a passing CI run a condition for changes to reach master

## Priority
High

## Summary
Changes reach `master` before the required status checks run, and no session confirms the result. Make the CI result part of finishing a cycle.

## Background
Found in a 2026-12-26 review of the session logs and work items of 2026-12-23 to 2026-12-26.

- `Operationally observed`: push output reported `Bypassed rule violations` with 2 of 2 required status checks expected, and the last four batch reports of one session left CI confirmation to the user.
- `Explicit in code`: `.github/workflows/ci.yml` runs on `push` and `pull_request` for `master` only, so a push to another branch without a pull request runs no CI.
- `Verified by command`: `timeout 25 gh auth status` ended with exit code 124 (no answer). `timeout 30 gh run list -b master -L 30` was also terminated.

## Problem
A cycle is reported as finished while the CI state of the pushed commit is unknown.

## Reason for Change
Several batches of security fixes reached `master` this way.

## Implementation Intent
First restore a working CI query from the session. Then choose one route: a pull request that merges after the required checks pass, or a mandatory post-push check that keeps the cycle open until CI succeeds.

## Target Files or Areas
- `skills/git-commit-and-sync/workflow.md`
- `.github/workflows/ci.yml`
- `AGENTS.md`

## Required Changes
- Find why `gh` does not answer on this host and record the cause.
- Choose and document the route to `master`.
- Report a cycle whose CI result is unknown as not finished.

## Constraints
- Never force push.
- The push approval rules of `AGENTS.md` still apply.

## Acceptance Criteria
- The skill states how the CI result of the pushed commit is obtained.
- A failed or unknown CI result is reported as such and does not count as finished.

## Testing Expectations
- `uv run python tools/run_validation_gates.py`.
- Manual: one trial change follows the chosen route.

## Documentation Impact
Skill and rule files only.

## Out of Scope
- Changing what the CI jobs check.

## Dependencies
N/A: none

## Unresolved Questions
- `Needs confirmation`: the branch protection settings of `master`.
- Owner decision: pull request route (recommended) or post-push check.

## AI Implementation Instruction
- Do not change repository settings without the owner's approval.
- Do not print authentication tokens.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-074449
- **Related target files**: `skills/git-commit-and-sync/workflow.md`, `.github/workflows/ci.yml`, `AGENTS.md`
