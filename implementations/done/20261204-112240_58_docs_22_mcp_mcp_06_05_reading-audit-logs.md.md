## Goal

Retire the documented file paths and name the store as the source.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 58): Modify: the reading procedure becomes the store query; the file paths are retired.

## Assumptions

- Query implementation is out of scope: Plan `auditsql005` owns the canonical audit query interface, so the change is limited to naming the store as the source and removing the retired file paths.

## Design decisions

- The MCP known-issues row and the doc-level inventory row of `docs/00_index.md` map the governance link from this doc.

## Alternatives considered

N/A: leaving the file paths would document a retired reader path.

## Implementation
### Target file
`docs/22_mcp/mcp_06_05_reading-audit-logs.md`

### Procedure
Replace the `<log_dir>/*.log` reading commands (lines 15-49) with the store as the source.

### Method
Name `audit.sqlite` as the source without specifying a query interface, which `NC-004` leaves open.

### Details
Lightweight docs row; the delegated reference to `NC-004` stays until that entry resolves.



## Compatibility considerations

Operators use this reading procedure; the change must not claim a query interface that does not exist.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.

## Completion criteria

No retired audit log file path is presented as a current reading path.

## Out of Scope

The canonical audit query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/22_mcp/mcp_06_05_reading-audit-logs.md; rewritten for the single audit store reader path; the three-layer model wording is left to the follow-up issue |
| 2 | Update the documentation text per Procedure | Completed | 20261206-090121 | 20261206-090121 |  |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |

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
- **Requirement ID**: REQ-013 (audit-log file paths and readers migrated or retired), REQ-015 (documentation records the migrated emission model)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
