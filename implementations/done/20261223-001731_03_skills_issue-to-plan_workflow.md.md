## Goal
Reach the baseline section from Step 5 without growing `workflow.md` (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two paragraphs under `#### Validation quality analysis` in Step 5.

## Assumptions
- wfflow003 edits another line of this file: compatible.
- The file is at its ceiling of 39583 B.

## Design decisions
- Compress the two paragraphs and use the freed bytes for the pointer. Measured on 2026-12-23: 548 B become 399 B.

## Alternatives considered
N/A: decided in the Plan.

## Implementation
### Target file
`skills/issue-to-plan/workflow.md`

### Procedure
Replace the text between the heading `#### Validation quality analysis (baseline — run regardless of Path A/B)` and `#### Generate the Plan`.

### Method
Edit Markdown text only; keep both headings.

### Details
New text:

```markdown
Record it when a row changes a `scripts/` Python file; otherwise record `N/A: no scripts/
Python target`. Commands: `rules/toolchain.md` section 7, without `--fail-under`. The Plan
MUST include raising coverage to that section's threshold.

Before the freeze, baseline the acceptance criteria: read the "Step 5: baseline the
acceptance criteria" section of `skills/issue-to-plan/workflow-edge.md`.
```

The old text also said that coverage is measured only for `scripts/`; `rules/toolchain.md` section 7 holds that fact.

## Compatibility considerations
The condition, the `N/A` wording, and the coverage requirement keep their meaning.

## Security considerations
N/A: instruction text only; no runtime input.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `wc -c skills/issue-to-plan/workflow.md` is at most 39583.
- `uv run python tools/run_validation_gates.py`.
- Compare the diff sentence by sentence: no rule is lost.

## Completion criteria
Step 5 points to the new section and the file has not grown (AC-1).

## Out of Scope
The consumer scan line (wfflow003).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-003304 | 20261223-003304 | Files: skills/issue-to-plan/workflow.md |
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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261222-225612_wfflow002_baseline-acceptance-criteria.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231223_wfflow002_baseline-acceptance-criteria.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-001731
- **Related target files**: `skills/issue-to-plan/workflow.md`
