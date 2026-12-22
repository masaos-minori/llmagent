## Goal
- Rewrite the "Database Domains (db/)" paragraph of `docs/01_overview/overview_02_files.md` to classify all seven SQLite stores and link to db_08, without recovery commands (`REQ-005`: seven-store classification; `REQ-007`: gates).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the first sentence of the "Database Domains (db/)" paragraph.
- Out of scope: see the Out of Scope section.

## Assumptions
- Overlap judgment (Step 2): the overview003 Plan also edits this file, in the process-topology wording elsewhere. This document runs first (Plan Scope Dependencies: store ownership wording first). Re-read the file before editing; sequencing dependency (to be re-checked when that Plan is read).
- The paragraph is at `:120` at generation time; the quoted text is authoritative.
- Classification source: ADR-008 (four platform-domain databases, the audit store as the fifth platform domain without a `DbConfig` path key, two non-domain stores).

## Design decisions
- The Overview only classifies and links (`skills/DESIGN.md` "Avoid implementation-reference duplication"); recovery commands stay in db_08 and db_09.
- Keep the existing WAL, separation-rationale, and `DbConfig` sentences unchanged; their accuracy is the overview004 Plan's concern.

## Alternatives considered
- N/A: one sentence changes.

## Implementation
### Target file
`docs/01_overview/overview_02_files.md`

### Procedure
1. Replace the sentence `Isolated SQLite databases: `rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`, plus the `mdq-mcp`-owned `mdq.sqlite` (see `db_08_active_databases.md`).` with:
   `Seven isolated SQLite stores (see [db_08_active_databases.md](../41_db/db_08_active_databases.md)): four platform databases with path keys in the DB-layer configuration (`rag.sqlite`, `session.sqlite`, `workflow.sqlite`, `eventbus.sqlite`), the audit store `audit.sqlite` owned by the Audit Writer process (ADR-018), and two stores outside the platform domains, `mcp_dedup.sqlite` (the shared MCP dispatcher's dedup ledger) and the `mdq-mcp`-owned `mdq.sqlite`.`

### Method
- Use `Edit` with the exact old text; keep the rest of the paragraph (WAL sentence, rationale, `DbConfig` sentence) unchanged.

### Details
- The relative link `../41_db/db_08_active_databases.md` follows the style of the existing `../90_deployment/` links in the same file.
- Do not edit the "DB Layer Package (scripts/db/)" section.

## Compatibility considerations
- `tools/check_docs_consistency.py` reads `overview_02_files.md` for the `conf.d/` section only; the validation gates confirm no new finding.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new finding (the link must resolve).
- Sentence check: all seven stores are named, and no recovery command appears.

## Completion criteria
- The paragraph names the seven stores by classification and links to db_08 (`REQ-005`).
- The gates report no new finding (`REQ-007`).

## Out of Scope
- Process topology, EventBus, and WAL wording (overview003 and overview004 Plans); ADR-008 and db_08.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the first sentence of the "Database Domains (db/)" paragraph | Completed | 20261222-145244 | 20261222-145253 | Files: docs/01_overview/overview_02_files.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (`tools/run_validation_gates.py`) | Completed | 20261222-145253 | 20261222-145253 | gates pass; link target exists; documentation-only |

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
- **Requirement ID**: `REQ-005` (seven-store classification), `REQ-007` (gates)
- **Source issue**: issues/20261222-113436_overview001_store-recovery-contract-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-124545_overview001_store-recovery-contract-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-143822
- **Related target files**: `docs/01_overview/overview_02_files.md`
