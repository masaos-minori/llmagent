## Goal
- Two large workflows load their clearly conditional parts only when needed.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Rewording, the pre-push recheck, the pipeline skills, the other four workflows.
- **Dependencies**: ordering only, listed in `Depends on`.
- **Depends on**: plans/20261223-194645_wfimp009_skill-text-duplication.md | phase all | shared-text pointers in the Python skills come first
- **Depends on**: plans/20261223-194602_wfimp002_post-sync-pytest-filter.md | phase all | both edit the git skill Phase 7
- **Depends on**: plans/20261223-194651_wfimp010_redundant-validation-runs.md | phase all | both edit the git skill

## Background
Six `workflow.md` files exceed 400 lines; verification found clear minority branches only in two of them.

## Problem
Every run loads the rare branches.

## Reason for Change
The pipeline skills already use the on-demand pattern.

## Implementation Intent
Move verbatim the full-mode Phases 3, 6, 7 of `python-documentation` and the Rebase subsection of `git-commit-and-sync`, leaving a trigger at each place.

## Requirements
- `REQ-001`: `python-documentation` Phases 3, 6, and 7 move to its `workflow-edge.md`, with a trigger naming full mode and the scoped exceptions.
- `REQ-002`: The Rebase subsection moves to `git-commit-and-sync/workflow-edge.md`, triggered by diverged histories; the pre-push recheck stays.
- `REQ-003`: Moved text is unchanged, references resolve, and the size baseline is lowered.
- `REQ-004`: The commit message records why the other four files are not split.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `skills/python-documentation/workflow.md` | Modify by replacing Phases 3, 6, 7 with triggers. | Scoped mode skips them. | REQ-001, REQ-003; AC-1, AC-3 | `skills/python-documentation/workflow.md` Mode: scoped or full (checked in Step 2) | N/A: documentation | Verified |
| `skills/python-documentation/workflow-edge.md` | Create the file that holds the moved Phases. | The skill has no edge file. | REQ-001; AC-1 | `ls skills/python-documentation/` (checked in Step 2) | N/A: documentation | Verified |
| `skills/git-commit-and-sync/workflow.md` | Modify by replacing the Rebase subsection with a trigger. | It applies only when histories diverged. | REQ-002, REQ-003; AC-2, AC-3 | `skills/git-commit-and-sync/workflow.md` Rebase subsection and Pre-push recheck (checked in Step 2) | N/A: documentation | Verified |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify by receiving the Rebase subsection. | It holds the conditional detail. | REQ-002; AC-2 | `skills/git-commit-and-sync/workflow-edge.md` (checked in Step 2) | N/A: documentation | Verified |
| `tools/check_skill_size_baseline.txt` | Modify the two entries with `--update-baseline`. | Ceilings must follow the smaller files. | REQ-003; AC-3 | `tools/check_skill_size_baseline.txt` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-192408_wfimp014_split-large-workflows.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The three Phase headings are reachable by the trigger command.
- `AC-2` (`REQ-002`): The trigger sits where the subsection was, and the recheck text is unchanged.
- `AC-3` (`REQ-003`): `check_skill_size.py` and `check_skills_references.py` report no finding.
- `AC-4` (`REQ-004`): Bytes before and after and the four skipped files with reasons are recorded.

## Tests
- `REQ-001` to `REQ-003`: `view_md_sections.py` on each moved heading, and both checkers.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Byte counts and timings are from this host on 2026-12-23 and serve as comparison values.
- Shared with Plan wfimp002 (`skills/git-commit-and-sync/workflow.md`): sequencing: this Plan comes after it.
- Shared with Plan wfimp010 (`skills/git-commit-and-sync/workflow.md`): sequencing: this Plan comes after it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `skills/python-documentation/workflow.md` | Modify | Low | 1 | High (93% single author) | not applicable (not rsynced) |
| `skills/python-documentation/workflow-edge.md` | Create | Low | N/A (new) | N/A (new) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow.md` | Modify | Low | 6 | High (97% single author) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow-edge.md` | Modify | Low | 2 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low | 28 | High (100% single author) | not applicable (not rsynced) |

## Design
Skipped: `python-implementation` (only the Fast path skips its Phases), `python-test-and-fix` (Steps 3 and 4 run on most Paths), `issue-creator` (all phases run), `python-debug-root-cause` (phases are sequential). Trigger form follows `code-implementation`. If a `docs/00_index.md` or `routing.md` entry lists skill files, add the new file there.

## Implementation steps
1. **Phase 1: Move the documentation Phases**
   - [ ] Move the documentation Phases (REQ-001, REQ-003; `skills/python-documentation/workflow.md`, `skills/python-documentation/workflow-edge.md`)
2. **Phase 2: Move the Rebase subsection**
   - [ ] Move the Rebase subsection (REQ-002, REQ-003; `skills/git-commit-and-sync/workflow.md`, `skills/git-commit-and-sync/workflow-edge.md`)
3. **Phase 3: Lower the baseline and record the skipped files**
   - [ ] Lower the baseline and record the skipped files (REQ-003, REQ-004; `tools/check_skill_size_baseline.txt`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `skills/python-documentation/workflow.md` | Unit | `uv run python tools/check_skills_references.py` | pass | Not run on host: recorded at implementation |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: The Rebase instructions are not loaded at the moment of a divergence. → **Mitigation**: the trigger is the classification line that selects rebase.
- **Risk**: A heading cross-reference breaks. → **Mitigation**: run both reference checkers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the documentation Phases | Completed | — | 20261223-214052 |  |
| 2 | Move the Rebase subsection | Completed | — | 20261223-214052 |  |
| 3 | Lower the baseline and record the skipped files | Completed | — | 20261223-214052 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-214038_01_skills_python-documentation_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-214038_02_skills_python-documentation_workflow-edge.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-214038_03_skills_git-commit-and-sync_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-214038_04_skills_git-commit-and-sync_workflow-edge.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-214038_05_tools_check_skill_size_baseline.txt.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-192408_wfimp014_split-large-workflows.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-194717
- **Evidence revision**: aa0a1742a0dedcfdeb4d606b32050354eae92932
- **Related target files**: `skills/python-documentation/workflow.md`, `skills/python-documentation/workflow-edge.md`, `skills/git-commit-and-sync/workflow.md`, `skills/git-commit-and-sync/workflow-edge.md`, `tools/check_skill_size_baseline.txt`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `skills/python-documentation/workflow.md` | 1 | AC-1, AC-3 | size report | Confirmed by repository evidence |
| REQ-003 | Constraints | `skills/python-documentation/workflow.md` | 1 | AC-1, AC-3 | checkers | Explicit in issue |
| REQ-001 | Required Changes | `skills/python-documentation/workflow-edge.md` | 1 | AC-1 | size report | Confirmed by repository evidence |
| REQ-002 | Required Changes | `skills/git-commit-and-sync/workflow.md` | 2 | AC-2, AC-3 | size report | Confirmed by repository evidence |
| REQ-003 | Constraints | `skills/git-commit-and-sync/workflow.md` | 2 | AC-2, AC-3 | checkers | Explicit in issue |
| REQ-002 | Required Changes | `skills/git-commit-and-sync/workflow-edge.md` | 2 | AC-2 | size report | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/check_skill_size_baseline.txt` | 3 | AC-3 | checkers | Explicit in issue |
| REQ-004 | Required Changes | N/A: verification only, no file row | — | AC-4 | commit message | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-214038 -->
