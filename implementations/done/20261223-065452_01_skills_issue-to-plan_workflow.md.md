## Goal
Trigger the consumer scan when a mocked class gains or changes a method (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `**Consumer scan**` line of Step 3.

## Assumptions
- The file has 149 B of headroom after wfflow002. This change does not use it; wfflow001 and wfflow004 may need it.

## Design decisions
- Shorten the wording of the existing trigger so that the added case costs no bytes.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Replace the line that starts with `- **Consumer scan**`.

### Method
Edit one Markdown line.

### Details
New line:

```markdown
- **Consumer scan** (a change to a persisted schema, public API, shared constant, or mocked class method, or removal or rename of a symbol other modules use): read the "Step 3: consumer scan" section of `skills/issue-to-plan/workflow-edge.md`.
```

## Compatibility considerations
All earlier trigger cases remain.

## Security considerations
N/A: instruction text only; no runtime input.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c skills/issue-to-plan/workflow.md` does not grow.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
The trigger names a mocked class method (AC-1).

## Out of Scope
Other lines of Step 3.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-070637 | 20261223-070637 | Files: skills/issue-to-plan/workflow.md |
| 3 | Run `uv run python tools/run_validation_gates.py` | Completed | 20261223-070637 | 20261223-070637 | Full suite 20417 passed, 1 skipped, 0 failed; gates pass (tree shared with a parallel session) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261223-070637 | 20261223-070637 | N/A: no docs/00_index.md task-scope mapping |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261222-225613_wfflow003_widen-test-impact-scan.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231229_wfflow003_widen-test-impact-scan.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-065452
- **Related target files**: `skills/issue-to-plan/workflow.md`
