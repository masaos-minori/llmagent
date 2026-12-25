## Goal
Modify grep to locate source lines.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/mcp_servers/mdq/db_grep.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- Owner decision (recommended option): no schema change, so no archive-and-recreate; grep re-parses each matching, already authorized file, bounded by max_file_bytes.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/mcp_servers/mdq/db_grep.py`
### Procedure
Add the cached locator and use it for line_number.
### Method
Direct edit.
### Details
REQ-001: For an unchanged parsed file every reported line number equals the source line of the match.

### Companion test files
- `tests/mcp_servers/mdq/test_db_grep.py`
  - Procedure: Add parser-to-grep cases.
  - Validation: `uv run pytest tests/mcp_servers/mdq/test_db_grep.py -q`

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
Reads only authorized paths and returns only line numbers from them.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq -q -n logical`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Schema change, search ranking, indexing fenced content, regex flags.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-002422 | 20261226-002422 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-002422 | 20261226-002422 | Implemented and validated |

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
- **Source issue**: issues/20261226-000148_mdqline001_report-real-grep-line.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-002406_mdqline001_report-real-grep-line.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-002413
- **Related target files**: `scripts/mcp_servers/mdq/db_grep.py`, `tests/mcp_servers/mdq/test_db_grep.py`
