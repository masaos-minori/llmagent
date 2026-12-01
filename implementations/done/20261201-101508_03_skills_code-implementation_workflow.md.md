## Goal
Make the Question policy pre-flight bullet of `skills/code-implementation/workflow.md` name the viewer instead of the removed stage commands (`REQ-002`: no instruction to run the removed commands remains).

## Scope
**Release unit**: gate-rule-pair

- In scope: the one clause "`uv run python tools/manage_workitem_stage.py list` or `show` for work-item stage," in the Pre-flight bullet.
- Not part of the drift pair itself; it carries the unit name because its Plan step (Phase 1) is the unit's phase.

## Assumptions
- The other mentions of the stage tool in this file name only `close-implementation` and `set-step-status` (checked in Step 3a), so they stay.
- The file has 1384 B of headroom against its baseline ceiling (`check_skill_size.py --headroom`); the replacement is about the same length.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Name `uv run python tools/view_workitem.py list` and `show <path> --section "Execution Status"`, the two commands that answer "what stage is this work item in".

## Alternatives considered
N/A: a one-clause replacement specified by the Plan.

## Implementation
### Target file
`skills/code-implementation/workflow.md`

### Procedure
1. In the Question policy Pre-flight bullet replace the clause with: `uv run python tools/view_workitem.py list` or `show <path> --section "Execution Status"` for work-item stage,
2. Keep the rest of the bullet and its line wrapping unchanged.

### Method
- Edit the one clause only; this is a procedure-text revision, so it does not route through `python-documentation` (`routing.md` Documentation row exception).

### Details
- Check that the new clause names commands that exist: `view_workitem.py list` and `show --section` are implemented in `tools/view_workitem.py`.

## Compatibility considerations
N/A: workflow wording only.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md`.
- `uv run python tools/check_skills_heading_cycles.py`.
- Run the two commands of the new clause once on the live tree and confirm exit 0.

## Completion criteria
- The bullet names only viewer commands and no instruction to run `manage_workitem_stage.py list` or `show` remains in the file.
- The size and heading-cycle checks pass.

## Out of Scope
- Any other section of the file; the `close-implementation` and `set-step-status` references.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-102949 | 20261201-110427 | Files: skills/code-implementation/workflow.md Edit applied; stale check was clean before |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261201-110427 | 20261201-110427 | check_skill_size, check_skills_heading_cycles, drift check pass; documentation-only member. Unit full suite: attempt 1 17096 passed, 2 failed (mdq); attempt 2 17095 passed, 3 failed (mdq 1, eventbus 2); different tests each run, all pass in isolation and per module (81 passed), none import a file this unit changed; classified unrelated load-dependent failures (runs took 744-772 s vs 373 s earlier), recorded and continued; diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-002` (no instruction to run the removed commands)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `skills/code-implementation/workflow.md`
