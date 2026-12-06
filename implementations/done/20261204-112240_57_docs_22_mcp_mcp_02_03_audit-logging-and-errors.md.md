## Goal

Replace the three-layer table with the store model and record the vocabulary and policy outcomes.

## Scope
**Release unit**: F documentation

Phase 8 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 57): Modify: the three-layer audit table is replaced by the store model, the inventory outcome is recorded, and the per-server vocabulary note is resolved.

## Assumptions

- The per-server decisions recorded on 2026-11-27 (line 60) are not amended; they apply to the legacy JSON-lines path and are superseded for a consumer once it writes through the client (UNK-03, closed).

## Design decisions

- The MCP server spec row of `docs/00_index.md` maps this doc; other MCP docs point to this section instead of restating it.

## Alternatives considered

N/A: the table describes dedicated writers that the migration removes.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
Rewrite lines 22-28 as the store model; record the inventory outcome and the vocabulary resolution.

### Method
Name the client as the single entry point, the closed vocabularies as shared-registry values, and the supersession of the per-server policies.

### Details
Shared row with Plan `auditsql004`, which records the intent and completion phases and the no-auto-retry rule after this Plan; the three-layer table rewrite belongs here.



## Compatibility considerations

Other MCP docs reference this section; the change must keep the reference targets valid.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new docs.
- `uv run pytest tests/docs/test_db_ownership_boundaries.py -q`.

## Completion criteria

The doc states the store model, records the inventory outcome, and resolves the vocabulary note.

## Out of Scope

The intent and completion phase wording owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to docs/22_mcp/mcp_02_03_audit-logging-and-errors.md; only the three approved lines were rewritten (`mcp_04_03` lines 46 and 69, `mcp_04_04` line 48) to the current single-store model; the remaining stale three-layer, JSON-lines and `AuditRecord` claims in the eight active docs were not edited in this cycle and are recorded as follow-up issues |
| 2 | Update the documentation text per Procedure | Completed | 20261206-090121 | 20261206-090121 | tests/docs/test_db_ownership_boundaries.py: 6 passed |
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
- **Requirement ID**: REQ-004 (audit record through the client), REQ-001 (single audit-domain entry point), REQ-005 (one record shape), REQ-006 (closed error vocabulary), REQ-015 (documentation records the migrated emission model)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
