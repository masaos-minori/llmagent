## Goal
- Keep the main working tree from falling behind `origin/master`, so that rules and work items read there are current.

## Priority
Medium

## Scope
- **In-Scope**: the requirements below
- **Out-of-Scope**: permission settings, tools, and every file not listed as a target
- **Dependencies**: N/A: none

## Background
Changes reach `master` only through pull requests merged on the remote. The claim release removes the worktree and updates nothing in the main tree.

## Problem
On 2026-12-26 the main tree was 6 commits behind and a session loaded outdated rule files from it.

## Reason for Change
Outdated rules or work item lists can lead to a wrong action.

## Implementation Intent
State one rule in the claim section: fast-forward only, after a release and before reading from the main tree; otherwise change nothing and report. The owner approved fast-forwarding on 2026-12-26.

## Requirements
- `REQ-001`: State the fast-forward of the main tree after a merged release, `--ff-only` only.
- `REQ-002`: State the refusal behavior: change nothing and report the behind count.
- `REQ-003`: Make a cycle that only reads work items learn that the main tree is behind.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct
**Verification class**: standard

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify the claim section with a main tree bullet and the release order | No step updates the main tree | REQ-001, REQ-002 / AC-1, AC-2 | `rg -n "ff-only" rules/workflow-lifecycle.md` has no match (checked in Step 3) | N/A: instruction text | Verified |
| `routing.md` | Modify the worktree load line so that a read-only cycle reaches the main tree bullet | A read-only cycle does not load the section | REQ-003 / AC-3 | `Session worktree and claim` line under Always load (checked in Step 3) | N/A: instruction text | Verified |

### Direct route details
- `rules/workflow-lifecycle.md`: location: the "Session worktree and claim" section; method: add a **Main tree** bullet and run it in **Release** before the branch deletion; validation: `uv run python tools/run_validation_gates.py`
- `routing.md`: location: the "Always load alongside the skill" section; method: add one sentence that points to the **Main tree** bullet; validation: `uv run python tools/run_validation_gates.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `skills/git-commit-and-sync/workflow-edge.md` | Its worktree section cites the release rule | `rules/workflow-lifecycle.md` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): After a release with a clean main tree, the rule leaves local `master` equal to `origin/master`.
- `AC-2` (`REQ-002`): A refused fast-forward leads to a report of the behind count and no change.
- `AC-3` (`REQ-003`): `routing.md` points a read-only cycle to the bullet without restating it.

## Tests
No test code: the targets are instruction text. The validation gates cover `REQ-001`, `REQ-002`, `REQ-003`.

## Documentation Impact
N/A: no `docs/` change; the changed rule text is the documentation.

## Assumptions
- The owner decisions of 2026-12-26 given in the conversation apply to this repository workflow.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |
| `routing.md` | Modify | Low | N/A | N/A | not applicable (not deployed) |

## Design
The fast-forward runs before `git branch -d`, which otherwise warns that the branch is not merged to HEAD. Git itself refuses `--ff-only` when local commits exist or when it would overwrite tracked changes or untracked files, so no extra precondition is needed.

## Implementation steps
1. **Phase 1: Edit**
   - [ ] Edit `rules/workflow-lifecycle.md` as its direct route detail states (REQ-001, REQ-002)
2. **Phase 2: Edit**
   - [ ] Edit `routing.md` as its direct route detail states (REQ-003)
3. **Phase 3: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` (REQ-001, REQ-002, REQ-003)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `rules/workflow-lifecycle.md` | Validation gates | `uv run python tools/run_validation_gates.py` | No Fail or Blocked row | Pass on the unchanged tree |
| `routing.md` | Validation gates | `uv run python tools/run_validation_gates.py` | No Fail or Blocked row | Pass on the unchanged tree |

## Risks
- **Risk**: Another session uses the main tree while it is fast-forwarded. → **Mitigation**: fast-forward only, which keeps uncommitted and untracked work or refuses; writing cycles work in their own worktrees.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit rules/workflow-lifecycle.md | Completed | — | — |  |
| 2 | Edit routing.md | Completed | — | — |  |
| 3 | Verification | Completed | — | — |  |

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
- **Source issue**: issues/20261226-160512_retro001_refresh-stale-main-tree.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-172614
- **Evidence revision**: 2c452914b62a0deb9e1816c7b7eac1d7bdba4f64
- **Related target files**: `rules/workflow-lifecycle.md`, `routing.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-2 | Validation gates | Explicit in issue |
| REQ-002 | Issue Required Changes | `rules/workflow-lifecycle.md` | 1 | AC-1, AC-2 | Validation gates | Explicit in issue |
| REQ-003 | Issue Required Changes | `routing.md` | 2 | AC-3 | Validation gates | Explicit in issue |
