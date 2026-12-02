## Goal
Update the rows of the batch generator, the structure checker, and the leftover-rules module so they describe the new behavior (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the inventory row and the reference row of `generate_issue_batch.py`, the two rows of `check_workitem_structure.py`, and the row of `_workitem_leftover_rules.py` if its text changes.
- Not in scope: other rows.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Overlap judgment carried from the Plan: compatible — the other Plans of this batch edit rows of other tools in this file; the file has the highest churn (115 commits in 30 days), so re-read each row immediately before editing it.
- Row locations were found with `grep -n` in Step 3 of the Plan; re-locate them by the first cell, not by line number.

## Design decisions
- Keep every row's first sentence and append or substitute the single clause that changed.

## Alternatives considered
N/A: description wording specified by the Plan.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Row `generate_issue_batch.py` (inventory table): add `sets each file's Traceability `Generated at` value to its timestamp` before "then runs the structure checker".
2. Row `generate_issue_batch.py` (reference table): replace `` `Generated at` is the only field the tool sets `` with `` the Traceability `Generated at` value (and a leading `Generated at:` line when the block has one) is the only field the tool sets, overwritten whatever text it held, and a block with neither is rejected ``.
3. Rows `check_workitem_structure.py` (both tables): add that a non-archived issue is also checked for `first-line-not-heading` and `generated-at-invalid`.
4. Row `_workitem_leftover_rules.py`: add the issue header rule to its list of rules, if the row enumerates them.

### Method
- One `Edit` call per row on its exact current text; confirm each row occurs once.

### Details
- The wording must match the implemented behavior (rows 1, 3, and 4): overwrite semantics, rejection of a block without the field, active issues only.

## Compatibility considerations
N/A: description text.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` (passes).
- `uv run python tools/run_validation_gates.py` (no `Fail`).

## Completion criteria
- The rows describe the new behavior and the sync check passes.

## Out of Scope
- Other rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: tools/TOOL_DESCRIPTIONS.md; stale check clean |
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
- **Requirement ID**: `REQ-005` (tool description rows)
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154626_pipeaudit002_issue-batch-generated-at.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161351
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
