## Goal
Add the row of `view_md_sections.py` to `tools/TOOL_DESCRIPTIONS.md` so `check_tool_descriptions_sync.py` passes (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new row in the Index table.
- Not in scope: other rows.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- Overlap judgment carried from the Plan: compatible — the other Plans of this batch edit rows of other tools in this file; the file has the highest churn (115 commits in 30 days), so re-read the Index table immediately before the edit.
- The nearest existing tool, `find_tool.py`, has only an Index row (category `Tool index`), and `check_tool_descriptions_sync.py` requires only the listing, so a second reference-table row is added only if a section table fits; none is required.

## Design decisions
- Use the Index table's column shape (File | Category | Description) and place the row next to similar read-only lookup tools in the table's existing order.

## Alternatives considered
N/A: a one-row addition required by the sync checker.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Add `| `view_md_sections.py` | Tool index | Read-only: prints the named sections of one Markdown file under the repository (`view_md_sections.py FILE --section "<heading line>" [--section ...]`): each section is its heading line and body up to the next heading of the same or a higher level, verbatim and in request order; heading-like lines inside fenced blocks do not end a section; a missing heading prints nothing to standard output, names the heading on standard error, and exits 1; a usage error, a missing file, a non-Markdown path, or a path outside the repository exits 2 |` to the Index table.

### Method
- One `Edit` call inserting the row after a neighbouring row (for example the `find_tool.py` row) so the table keeps its shape.

### Details
- The description must match the tool as implemented in the tool document of this Plan (row 1): fail-closed behavior and exit codes 0, 1, 2.
- Run the sync check after the tool file exists (the checker compares the table with `tools/*.py`).

## Compatibility considerations
N/A: description text.

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` (passes: the file is listed and the verb `view` is allowed).
- `uv run python tools/run_validation_gates.py` (no `Fail`).

## Completion criteria
- The Index table lists the tool and the sync check passes.

## Out of Scope
- Other rows; the tool's code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tools/TOOL_DESCRIPTIONS.md`; stale check clean |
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
- **Requirement ID**: `REQ-003` (tool description row)
- **Source issue**: issues/20261202-153148_pipeaudit004_step0-section-scoped-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-155243_pipeaudit004_step0-section-scoped-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161730
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
