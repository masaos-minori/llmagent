## Goal
- REQ-001 and REQ-002: one root-relative include rule.

## Scope
**Release unit**: N/A: not part of a release unit

- The one target file below and its companion test.

## Assumptions
- The Plan's assumptions apply.

## Design decisions
- Single-segment patterns need no extra scan, so the shipped `*.md` costs nothing.

## Alternatives considered
N/A: see the Plan Design section.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_scan.py`
### Procedure
1. Add the failing tests.
2. Add `is_included` (new).
3. Extend `iter_indexable_files`.
### Method
`PurePosixPath.full_match` with a `**/` prefix, matching at any depth like `rglob`.
### Details
`is_included(service, path)` matches the resolved path relative to each allowed root. For a pattern containing `/` with a non-empty last segment, also `rglob` that segment and keep files whose root-relative path matches that pattern. Exclusion and deduplication apply as before.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_include_rule.py`
  - Procedure: cover explicit unmatched and matched files, dry run, force, and a subdirectory scan.
  - Validation: fails before the change.

## Compatibility considerations
N/A: no contract, persistence, or security boundary is widened.

## Security considerations
N/A: no contract, persistence, or security boundary is widened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq` passes.

## Completion criteria
- A scan below a pattern's directory prefix finds the matching files.

## Out of Scope
- Everything outside the target file and its companion.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 2 | Add or update tests per Validation plan | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-075218 | 20261226-075218 | implemented; affected tests and gates pass |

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
- **Source issue**: issues/20261226-074111_mdqincl001_stop-refresh-index-deleting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-074255_mdqincl001_stop-refresh-index-deleting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-074640
- **Related target files**: `scripts/mcp_servers/mdq/index_scan.py`, `tests/mcp_servers/mdq/test_mdq_include_rule.py`
