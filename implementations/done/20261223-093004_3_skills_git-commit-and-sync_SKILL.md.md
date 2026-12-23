## Goal
- `skills/git-commit-and-sync/SKILL.md` points to the parallel session worktree section so it is reachable (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one pointer line in `SKILL.md`.
- Out of scope: the section text (row 2), `workflow.md`.

## Assumptions
- `SKILL.md` is 9214 B of 20480 B (Plan Step 3 check).
- The section `### Parallel session worktree` exists in `workflow-edge.md` once row 2 is implemented; implement row 2 first (`seq` order).

## Design decisions
- Put the pointer under `## Fast path`, after its closing "Stop immediately" paragraph, as it concerns the choice of working tree before Phase 1.

## Alternatives considered
N/A: a new Phase row would change the phase numbering used across the skill.

## Implementation
### Target file
`skills/git-commit-and-sync/SKILL.md`

### Procedure
Add one paragraph after the paragraph that starts `Stop immediately if any command fails`.

### Method
`Edit` anchored on `Phase 8's push is rejected.` (unique).

### Details
Text to add:

```text
When another session has uncommitted changes in the main tree, use your own worktree: `uv run python tools/view_md_sections.py skills/git-commit-and-sync/workflow-edge.md --section "### Parallel session worktree"`.
```

## Compatibility considerations
N/A: additive instruction text.

## Security considerations
N/A: instruction text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py` and `uv run python tools/check_skill_size.py`: no Fail.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3` (`REQ-003`): the pointer names the section and the file.
- Gates pass.

## Out of Scope
- The section text and `workflow.md`.
## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation gates (`tools/run_validation_gates.py`) | Completed | — | — | Docs-only row: no test step |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261222-225614_wfflow004_isolate-parallel-sessions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231237_wfflow004_isolate-parallel-sessions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093004
- **Related target files**: `skills/git-commit-and-sync/SKILL.md`
