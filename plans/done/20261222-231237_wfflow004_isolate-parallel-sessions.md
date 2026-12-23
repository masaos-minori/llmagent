## Goal
- One session's unfinished work item does not fail another session's unit tests or enter its commit.

## Priority
Medium

## Scope
- **In-Scope**: Per-session worktree route in the git sync skill; removal of the live work-item assertions from the unit test file.
- **Out-of-Scope**: Automatic session coordination; destructive worktree cleanup; changing `tools/run_validation_gates.py` or `.pre-commit-config.yaml`.
- **Dependencies**: N/A: none

## Background
A 2026-12-22 review found two sessions sharing one working tree and index, and an unfinished plan of one failing a full-suite test of the other.

## Problem
Tests in `tests/tools/test_check_workitem_structure.py` read the live `plans/`, `implementations/`, and `issues/` directories.

## Reason for Change
Parallel memo-driven sessions are now in use.

## Implementation Intent
Rely on the existing hook and gate for the live check, and document when and how a session uses its own worktree.

## Requirements
- `REQ-001`: The unit tests do not read live work items.
- `REQ-002`: The leftover, Status value, and missing-section checks still run on changed work items before a commit and on all of them in CI.
- `REQ-003`: The git sync skill states when a session uses its own worktree and how it syncs back without destructive commands.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_check_workitem_structure.py` | Modify by removing the three `test_the_live_*` and `test_live_repository_*` functions | They read live work items | `REQ-001`, `REQ-002` | `test_the_live_active_documents_hold_no_status_value_violation`, `test_the_live_active_documents_hold_no_template_leftover`, `test_live_repository_companion_documents_have_no_missing_section` (checked in Step 3) | itself | Verified |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify by adding a parallel session section | `workflow.md` has 0 B of headroom | `REQ-003` | `check_skill_size.py --headroom`: 1056 B of 20480 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/git-commit-and-sync/SKILL.md` | Modify by adding a pointer to the section | The section must be reachable | `REQ-003` | `skills/git-commit-and-sync/SKILL.md` phase table; 9214 B of 20480 B (checked in Step 3) | N/A: instruction text | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.pre-commit-config.yaml` | `workitem-structure` runs the checker with `--file` on changed work items. | `REQ-002` |
| `.github/workflows/ci.yml` | Runs `pre-commit run --all-files`. | `REQ-002` |
| `tools/_validation_gate_defs.py` | The `check_workitem_structure` gate runs on changed work items. | `REQ-002` |
| `tools/check_workitem_structure.py` | `collect_single_file_findings` holds the same rules as the removed tests. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): An unfinished plan does not fail the unit test suite.
- `AC-2` (`REQ-002`): A committed leftover is still reported by the gate and by the `workitem-structure` hook.
- `AC-3` (`REQ-003`): The route names the entry condition, the sync commands, the memo file access, and the non-forced removal.

## Tests
- `REQ-001`: `tests/tools/test_check_workitem_structure.py` passes with a leftover plan present.
- `REQ-002`: run the structure checker with `--file` on a leftover document.
- `REQ-003`: `run_validation_gates.py` passes.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- The pre-commit hook is not installed in this clone, so the local check before a commit is the gate run of `git-commit-and-sync` Phase 4.
- Building `.venv` in a new worktree is cheap with a warm `uv` cache (4.5 s measured on 2026-12-22).
- The overlap on the test file with wfflow001 is compatible: this plan removes live tests and wfflow001 adds fixture-based tests.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_check_workitem_structure.py` | Modify | Low | 9 | High | not applicable |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | 1 | High | not applicable |
| `skills/git-commit-and-sync/SKILL.md` | Modify | Low | 5 | High | not applicable |

## Design
- Remove the live assertions instead of narrowing them: the hook, the gate, and CI already run the same rules (`git-commit-and-sync` Phase 4 and `pre-commit run --all-files`).
- Route: use a worktree outside the repository when another session has uncommitted changes in the main tree. `git worktree add -b <branch> <dir> origin/master`; `uv sync --dev --system-certs`; commit there; `git pull --rebase`; `git push origin HEAD:master`; `git worktree remove <dir>` without `--force`. Read `memo*.md` by its absolute path in the main tree.
- Note in the route that `.testmondata` is absent in a new worktree, so targeted test selection is wider.

## Implementation steps
1. **Phase 1: Unit tests**
   - [ ] Remove the live work-item tests from `tests/tools/test_check_workitem_structure.py` (REQ-001, REQ-002).
2. **Phase 2: Worktree route**
   - [ ] Add the parallel session section to `skills/git-commit-and-sync/workflow-edge.md` (REQ-003).
   - [ ] Add the pointer to `skills/git-commit-and-sync/SKILL.md` (REQ-003).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| checker tests | Unit | `uv run pytest tests/tools/test_check_workitem_structure.py` | all pass |
| leftover | Integration | `uv run python tools/check_workitem_structure.py --file <leftover plan copy under plans/>`, then remove the copy | the leftover is reported |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail |

## Risks
- **Risk**: A rule change in the checker breaks an existing active document unnoticed by unit tests → **Mitigation**: CI runs the hook on all files.
- **Risk**: A worktree is left behind → **Mitigation**: The route ends with `git worktree list` and a non-forced removal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Unit tests | Completed | — | 20261223-093149 |  |
| 2 | Worktree route | Completed | — | 20261223-093149 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-093004_1_tests_tools_test_check_workitem_structure.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-093004_2_skills_git-commit-and-sync_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-093004_3_skills_git-commit-and-sync_SKILL.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261222-225614_wfflow004_isolate-parallel-sessions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-231237
- **Evidence revision**: f922e82e17321cb018b1a0f921ed91b116344c16
- **Related target files**: `tests/tools/test_check_workitem_structure.py`, `skills/git-commit-and-sync/workflow-edge.md`, `skills/git-commit-and-sync/SKILL.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria: unfinished plan | `tests/tools/test_check_workitem_structure.py` | 1 | AC-1 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-002 | Constraints: leftover check | `tests/tools/test_check_workitem_structure.py` | 1 | AC-2 | `tests/tools/test_check_workitem_structure.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: worktree route | `skills/git-commit-and-sync/workflow-edge.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Required Changes: worktree route | `skills/git-commit-and-sync/SKILL.md` | 2 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-093004 -->
