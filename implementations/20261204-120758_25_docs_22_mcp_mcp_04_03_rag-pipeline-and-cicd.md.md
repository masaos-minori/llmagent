## Goal

Restate the no-auto-retry rule against the decided set.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 25): Modify: restate the no-auto-retry rule for `outcome_unknown` against the extended set.

## Assumptions

- Line 78 states the rule today for two values only; the membership is unchanged by the recorded decision (UNK-02, closed 2026-12-04), so the restatement names the set as decided.

## Design decisions

- The per-server decision recorded on 2026-11-27 applies to the legacy JSON-lines path and is superseded once the consumer writes through the client; Plan `auditsql003` records that supersession in the audit doc.

## Alternatives considered

N/A: the rule as stated cannot name a set the decision changed.

## Implementation
### Target file
`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`

### Procedure
Restate the rule against `{outcome_unknown, applied_audit_failed}`.

### Method
Keep the per-server decision note; state the set through the shared definition.

### Details
Lightweight docs row.



## Compatibility considerations

Other MCP docs reference the audit doc for the rule.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the rule against the decided set.

## Out of Scope

The supersession record owned by Plan `auditsql003` row 57.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Update the documentation text per Procedure | Pending | — | — | |
| 3 | Run the docs gate (`uv run python tools/run_validation_gates.py`) | Pending | — | — | |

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
- **Requirement ID**: REQ-003, REQ-012; AC-4, AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`
