## Goal
Name `build_batch_close_records.py` and `set_step_status_batch.py` in the end-of-batch paragraph of Batch mode (plan batch), between the end-of-batch run and Step 7 (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the sentence `Once the run passes, run Step 7 for every completed member with `--stage-only`, then the Plan Execution Status update.` in "Batch mode (plan batch)".
- Not in scope: the "Batch mode (release unit)" paragraph, which has a similar sentence.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- A plan-batch member keeps its row 3 `In Progress` until the end-of-batch run passes, and `tools/close_procedures_batch.py` refuses a member with an `In Progress` row, so the rows must be completed first; the two tools do exactly that (rows 1 to 3 to `Completed`, the suite result into the gates row's Notes, a documentation row to `N/A` when unused), as read from their docstrings.
- The file has 4751 B of headroom; the addition is about 350 B.
- The release-unit paragraph is left unchanged by the Plan; it may refer to this paragraph in a later change.

## Design decisions
- State the order in one sentence with the two commands and the archive-gating tool, so the batch close is one documented sequence.

## Alternatives considered
Rejected: describing the manual per-row `set-step-status` loop (it is what the two tools replace) and putting the text in the base workflow (at its ceiling).

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`

### Procedure
1. Replace the two lines `passes, run Step 7 for every completed member with `--stage-only`, then the Plan Execution` / `Status update.` (the tail of the end-of-batch paragraph) with a sentence that, once the run passes, completes the members' rows with `uv run python tools/build_batch_close_records.py --out {records.json} --suite "{full-suite and coverage result}" {procedure paths}` followed by `uv run python tools/set_step_status_batch.py {records.json}`, then runs Step 7 for every completed member with `--stage-only` (`tools/close_procedures_batch.py` archives only members whose rows are `Completed`), then the Plan Execution Status update.

### Method
- One `Edit` call on the exact current text (the sentence starts at the end of the line `report `Blocked` for the batch without a rollback and ask (Question policy). Once the run`).
- Read the two tools' usage lines again immediately before writing the sentence so the arguments are exact.

### Details
- `build_batch_close_records.py` exits 1 when a procedure has no unfinished row and 2 on a usage error; the sentence does not restate exit codes (they are in the tool description rows).
- After the edit, `rg -n "build_batch_close_records|set_step_status_batch" skills/` must show both names in this file.

## Compatibility considerations
N/A: workflow wording; the batch behavior is unchanged, only the missing step is named.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skills_references.py`; `uv run python tools/check_skills_heading_cycles.py`.
- `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow-edge.md` (below the limit).

## Completion criteria
- The end-of-batch paragraph names the two tools in order before Step 7, and the checks pass.

## Out of Scope
- The base workflow file; the release-unit paragraph; the two tools' code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `skills/code-implementation/workflow-edge.md`; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-165447 | 20261202-165447 | shared end-of-run full suite 17419 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-002`, `REQ-004` (batch-close tools named)
- **Source issue**: issues/20261202-153147_pipeaudit003_tool-reference-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154928_pipeaudit003_tool-reference-drift.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161627
- **Related target files**: `skills/code-implementation/workflow-edge.md`
