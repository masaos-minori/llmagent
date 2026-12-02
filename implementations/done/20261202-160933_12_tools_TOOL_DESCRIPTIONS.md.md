## Goal
Update the row of `check_skills_references.py` in `tools/TOOL_DESCRIPTIONS.md` so it describes the wrong-file-citation rule (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the single inventory row of `check_skills_references.py` (the file has no second row for this tool).
- Not in scope: other rows; the `rules/tool-gates.md` row, which stays accurate.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 28 unchanged, 0 changed), so Step 3a re-verification was skipped.
- `grep -n '^| `check_skills_references.py`' tools/TOOL_DESCRIPTIONS.md` returns one row; its text ends with `... themselves are checked |`.
- Overlap judgment carried from the Plan: compatible — the other Plans of this batch edit rows of other tools in `tools/TOOL_DESCRIPTIONS.md`; the file has high churn, so re-read the row immediately before the edit.
- The `rules/tool-gates.md` row says the tool verifies that every backticked reference resolves to an existing file; it stays true and the file has 4 B of headroom, so it is not edited.

## Design decisions
- Append one sentence to the row's description; keep the first sentence and the row's columns unchanged.

## Alternatives considered
N/A: a one-row wording change specified by the Plan.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Append to the description cell, before the closing ` |`: `. It also reports a section named after a reference that is a heading of another scanned file but not of the cited file (`wrong-file-citation`; `Step N` forms, same-file references, and headings under 12 characters are not checked)`.

### Method
- One `Edit` call on the exact row text; confirm the row occurs once.

### Details
- The sentence must match the behavior implemented in the tool document of this Plan (row 10): quoted and unquoted heading forms, minimum heading length 12, ERROR severity.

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
- The row describes both rules and the sync check passes.

## Out of Scope
- Other rows; the tool's behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-163750 | 20261202-163750 | Files: tools/TOOL_DESCRIPTIONS.md; stale check clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" | Completed | 20261202-163750 | 20261202-163750 | end-of-batch full suite 17393 passed, 4 skipped, 0 failed (-n logical, repo_scan deselected); diff-cover N/A (no scripts/ change) |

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
- **Requirement ID**: `REQ-006` (tool description row)
- **Source issue**: issues/20261202-153145_pipeaudit001_skill-citation-integrity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154136_pipeaudit001_skill-citation-integrity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160933
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
