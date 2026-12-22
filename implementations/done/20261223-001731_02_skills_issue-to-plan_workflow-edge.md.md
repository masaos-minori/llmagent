## Goal
Define the baseline step and the two wording rules of the plan stage (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new section in the edge file.

## Assumptions
- wfflow003 and wfflow001 also edit this file, in other sections: compatible.
- Lands before seq 03, which points to this section.

## Design decisions
- The section lives here because `workflow.md` has 0 B of headroom.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/issue-to-plan/workflow-edge.md`

### Procedure
Insert the section below before `### Step 5: design decisions (Path B only)`.

### Method
Edit Markdown text only. The heading text must be exactly `### Step 5: baseline the acceptance criteria`.

### Details
```markdown
### Step 5: baseline the acceptance criteria

- Before the freeze, run each command-based acceptance criterion once and record the result in
  the `Baseline` column of the Plan's `Validation plan`.
- A criterion the host cannot run is recorded as `Not run on host: {reason}; hand off to {who}`.
- Phrase a full-suite criterion as no new failure against
  `tools/known_test_failures_baseline.txt`, not as a fully passing run.
- A detector (stress loop, flake finder, new check) counts as evidence only if it fails before
  the fix.
```

## Compatibility considerations
N/A: added section only.

## Security considerations
N/A: instruction text only; no runtime input.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/view_md_sections.py skills/issue-to-plan/workflow-edge.md --section "### Step 5: baseline the acceptance criteria"` prints the section.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
The section states the baseline step and both wording rules (AC-1, AC-2).

## Out of Scope
Other sections of the edge file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-003304 | 20261223-003304 | Files: skills/issue-to-plan/workflow-edge.md |
| 3 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261223-003304 | 20261223-003304 | Full suite 20401 passed, 1 skipped, 0 failed (shared tree with a parallel session); the one gate Fail is on that session's procedure file |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-003304 | 20261223-003304 | N/A: no docs/00_index.md task-scope mapping |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261222-225612_wfflow002_baseline-acceptance-criteria.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231223_wfflow002_baseline-acceptance-criteria.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-001731
- **Related target files**: `skills/issue-to-plan/workflow-edge.md`
