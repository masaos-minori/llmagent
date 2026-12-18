## Goal
Update the two `tools/TOOL_DESCRIPTIONS.md` rows of `generate_procedures_from_spec.py` so they say that `Related target files` lists the block's target and then each companion (`REQ-004`: the described output matches the change of `REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The two rows to edit are the ones that start with `| \`generate_procedures_from_spec.py\` |`: the "Work item generation" row (line 205 at the time of the Plan) and the "one Markdown spec file and a Plan" row (line 404). Locate them by that prefix, not by line number, because the file may have shifted.
- The seq 01 procedure of the same Plan changes the tool's behavior; this row text must describe that behavior, so it lands in the same commit or after it.

## Design decisions
- Add one clause to each row and keep the rest of the text unchanged, so the diff shows only the new statement.

## Alternatives considered
N/A: one clause per row, no design choice.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`
### Procedure
1. In the "Work item generation" row, after the clause that lists the rewritten `Source plan`, `Source issue`, `Generated at`, and `Related target files` Traceability bullets, add: `Related target files` lists the block's target and then each path of its `### Companion test files` section, in section order.
2. In the "one Markdown spec file and a Plan" row, after the clause that says the four Traceability bullets are the only fields the tool sets and the body stays verbatim, add the same statement, and that a document with companions therefore passes the target-file check of `check_workitem_traceability.py`.
3. Run `uv run python tools/check_tool_descriptions_sync.py`.
### Method
- Edit each row in place with a unique anchor string (the existing clause), so only that row changes.
- Keep each row on a single line: the table is parsed line by line.
### Details
- Written text stays English and keeps identifiers in backticks.
- The tool inventory is unchanged (no tool added or removed), so no other row or count changes.

## Compatibility considerations
N/A: documentation text only.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0.
- `uv run python tools/run_validation_gates.py` reports no `Fail` for the changed file.
- `git diff -- tools/TOOL_DESCRIPTIONS.md` shows exactly two changed lines.

## Completion criteria
- Both rows state that `Related target files` is the target followed by the companions in section order.
- No other line of `tools/TOOL_DESCRIPTIONS.md` changed, and the sync check passes.

## Out of Scope
- The behavior change itself (seq 01 procedure) and any other row of the file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the two rows (Implementation > Procedure steps 1-2) | Completed | 20261218-095448 | 20261218-095508 | Files: tools/TOOL_DESCRIPTIONS.md; Step 2 stale check clean two rows edited (2 lines changed) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` "When to run which tool" (Validation plan) | Completed | 20261218-095821 | 20261218-095821 | sync check and gates passed; awaiting end-of-batch full-suite run; full suite 19923 passed, 1 skipped (-n logical, repo_scan deselected); coverage and diff-cover N/A: no scripts/ change |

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
- **Requirement ID**: `REQ-004` (tool description matches the new output)
- **Source issue**: issues/20261217-195112_wfimp001_companion-related-targets.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-093203_wfimp001_companion-related-targets.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-093718
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
