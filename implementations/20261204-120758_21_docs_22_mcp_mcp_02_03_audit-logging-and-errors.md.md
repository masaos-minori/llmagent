## Goal

Record the intent and completion flow, the vocabulary, and the no-auto-retry rule in the audit doc.

## Scope
**Release unit**: F documentation

Phase 7 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 21): Modify: record the intent and completion phases as one operation, the outcome vocabulary, and the no-auto-retry rule.

## Assumptions

- `docs/00_index.md` MCP server spec row maps the audit doc; lines 22-28 name the three layers and line 60 records a per-server decision that this Plan does not amend (Plan `auditsql003` records the supersession for a consumer).
- Shared row with Plan `auditsql003`, whose row 57 rewrites the three-layer table as the store model; the intent and completion phase wording, the vocabulary, and the no-auto-retry rule belong here.

## Design decisions

- The doc owns the audit record shape and the per-consumer failure policies, so the decided values are recorded here.

## Alternatives considered

N/A: the doc states the values the plan decided on 2026-12-04; leaving the hyphenated quote would document a superseded spelling.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
Record the intent and completion phases as one operation, the decided spelling, and the extended no-auto-retry rule.

### Method
Write the decided value as quoted text, "confirmed_not_applied"; keep the per-server decision note intact.

### Details
Lightweight docs row.



## Compatibility considerations

Other MCP docs reference this section; reference targets must stay valid.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the two phases, the decided vocabulary, and the no-auto-retry rule.

## Out of Scope

The three-layer table rewrite owned by Plan `auditsql003` row 57.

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
- **Requirement ID**: REQ-001, REQ-005, REQ-012; AC-8
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
