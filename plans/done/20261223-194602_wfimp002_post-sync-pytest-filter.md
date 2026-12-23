## Goal
- The post-sync test run of `git-commit-and-sync` uses the documented marker filter.

## Priority
High

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Phase 4, the pre-commit step, the isolation mechanism, other phases.
- **Dependencies**: N/A: none.

## Background
Phase 7 shows `uv run pytest tests/ -x -q` as the whole-suite fallback; it is the only unfiltered command under `skills/`.

## Problem
It runs `integration` and guard-exempt tests serially.

## Reason for Change
An AI following the skill runs tests outside the safe selection on this host.

## Implementation Intent
Replace the literal command with the filtered parallel command of `rules/toolchain.md` section 6 and name that section.

## Requirements
- `REQ-001`: Phase 7 runs no `pytest tests/` without the marker filter.
- `REQ-002`: The whole suite still runs only when no matching test exists or the user asks, and an unrelated failure stays non-blocking.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify the Phase 7 fallback command and its sentence. | The command is unfiltered. | REQ-001, REQ-002; AC-1, AC-2 | `skills/git-commit-and-sync/workflow.md` Post-Sync Validation; `rules/toolchain.md` section 6 (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192356_wfimp002_post-sync-pytest-filter.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'pytest tests/' skills/git-commit-and-sync/` shows only filtered commands.
- `AC-2` (`REQ-002`): The surrounding sentences keep the two conditions.

## Tests
- `REQ-001`: the `rg` command above.
- `REQ-002`: diff review.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp010 (`skills/git-commit-and-sync/workflow.md`): compatible: the two edit different rows, sections, or sentences.
- Shared with Plan wfimp014 (`skills/git-commit-and-sync/workflow.md`): sequencing: it comes after this Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Modify | Low | 6 | High (97% single author) | not applicable (not rsynced) |

## Design
Keep a literal command so it can be run as written: `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan"`, followed by a pointer to section 6.

## Implementation steps
1. **Phase 1: Replace the command and point to section 6**
   - [ ] Replace the command and point to section 6 (REQ-001, REQ-002; `skills/git-commit-and-sync/workflow.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/git-commit-and-sync/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The literal drifts from section 6. → **Mitigation**: the sentence names section 6 as the source.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the command and point to section 6 | Completed | — | 20261223-212555 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-212538_01_skills_git-commit-and-sync_workflow.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192356_wfimp002_post-sync-pytest-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194602
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria | `skills/git-commit-and-sync/workflow.md` | 1 | AC-1, AC-2 | rg check | Confirmed by repository evidence |
| REQ-002 | Constraints | `skills/git-commit-and-sync/workflow.md` | 1 | AC-1, AC-2 | diff review | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-212538 -->
