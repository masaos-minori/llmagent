## Goal
Remove the `audit_log_path` / `server.audit_log_writable` row from the startup-validation table (`REQ-003`, `REQ-009`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 7; after row 19. The table row is hand-written (the file has no generated block).

## Design decisions
- Delete exactly one table row (line 59 at plan time); no other row changes.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`

### Procedure
1. Delete the row whose first cell is `` `audit_log_path` `` and whose check is `server.audit_log_writable`.

### Method
- Keep the table's header and separator rows intact.

### Details
- `rg -n "audit_log_writable|audit_log_path" docs` prints nothing afterwards (AC-3).

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_compat_shims.py`

## Completion criteria
- The row is gone and the table renders.

## Out of Scope
Other checks in the table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document as described in Implementation > Procedure/Method/Details | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (Validation plan) | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |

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
- **Requirement ID**: `REQ-003`, `REQ-009`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
