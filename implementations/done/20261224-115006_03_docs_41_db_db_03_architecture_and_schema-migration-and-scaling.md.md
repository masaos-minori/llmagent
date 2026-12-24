## Goal
Remove the repeated store count from the schema-fingerprint rule sentence (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Line 72, the two sentences that scope the shared-fingerprint rule.

## Assumptions
- The scope is the platform databases plus `mdq.sqlite` and `mcp_dedup.sqlite` (read in db_07 line 170 and db_08); the audit store is outside it.

- The four-platform-database enumeration is a defined term and stays untouched; `db_07` line 85 counts attributes and stays untouched.

## Design decisions
- Keep the scope by name, drop the numerals.

## Alternatives considered
- Keeping the numerals and updating them: rejected in the Plan Design (the maintenance hazard remains).

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure
- Replace `The rule for the six stores, scoped as [db_08](db_08_active_databases.md) defines it — the four platform databases plus the two stores outside that scope — is ADR-008 Decision Detail #22.` by `The rule, scoped as [db_08](db_08_active_databases.md) defines it — the platform databases plus the stores outside that scope (`mdq.sqlite` and `mcp_dedup.sqlite`) — is ADR-008 Decision Detail #22.`
- Replace `The audit store is outside this six-store scope for the shared-fingerprint rule:` by `The audit store is outside this scope for the shared-fingerprint rule:`

### Method
- Use two Edits; read line 72 first and keep the rest of the line unchanged.

### Details
- Before editing, confirm with `rg -n "mdq.sqlite|mcp_dedup.sqlite" docs/41_db/db_08_active_databases.md` that these are the two stores outside the platform scope; if the names differ, stop and report.

## Compatibility considerations
- Documentation only. No tool or test reads these sentences; the defined term `platform database` and its enumerated list stay unchanged.

## Security considerations
N/A: documentation only; no approval text is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`
- `rg -n -i "six stores|six-store|seven stores" docs/41_db docs/01_overview docs/10_adr docs/23_agent docs/90_deployment` (expect hits only in Approval Record history)
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No store count remains in the sentences and the scope is named.

## Out of Scope
- The rest of line 72.

- The `platform database` definition, ADR text, and Approval Record history.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-115427 | 20261224-115427 | Documentation edits applied; ADR checkers and validation gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261224-115427 | 20261224-115427 | Documentation edits applied; ADR checkers and validation gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-113002_adrfu001_db-remove-store-counts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-113921_adrfu001_db-remove-store-counts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115006
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
