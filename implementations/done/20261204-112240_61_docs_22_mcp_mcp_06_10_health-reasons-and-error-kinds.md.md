## Goal

Record the READ-tool availability rule and the health wording the doc defers.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 61): Modify: state the READ-tool availability rule and the health wording (server `degraded`, side-effecting capabilities `unavailable`) that the document defers; also the audit boundary section that still names the JSON-lines carrier.

## Assumptions

- `UNK-05` is open for the field name; the decision is recorded by the health-contract owner here, so this row states the rule and marks the field name as the owner's decision.

## Design decisions

- The health-reason catalog is cited by other MCP docs, so the wording must match the contract field added by Plan row 4.

## Alternatives considered

N/A: the deferral is the state the Plan resolves.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

### Procedure
State the rule (server `degraded`, side-effecting capabilities `unavailable`) and replace the JSON-lines carrier in the audit boundary section (lines 222-233).

### Method
Use the health wording of the recorded decision (option C, 2026-12-04); keep the query delegation reference.

### Details
Lightweight docs row.



## Compatibility considerations

The health manifest check reads this catalog; the generator source has no audit entry today.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run python tools/generate_reference_table.py --type health && uv run python tools/check_docs_quality.py`: no drift.

## Completion criteria

The doc states the READ-tool rule and no longer names the JSON-lines carrier.

## Out of Scope

The canonical audit query interface owned by Plan `auditsql005`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md; health reason and error-kind wording aligned with the option C health rule (server `degraded`, side-effecting capabilities `unavailable`); the `--type health` manifest check is not available for this doc |
| 2 | Update the documentation text per Procedure | Completed | 20261206-090121 | 20261206-090121 |  |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) and the health manifest check | Completed | 20261206-091113 | 20261206-091113 | gates pass; full suite 17941 passed, 4 skipped; diff-cover 94% of 400 changed lines, above the 90 gate |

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
- **Requirement ID**: REQ-010 (audit-availability coupling), REQ-013 (audit-log file paths retired), REQ-016 (READ tools are not audit-required)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
