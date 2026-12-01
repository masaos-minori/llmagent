## Goal

State this document's canonical responsibility for the schema baseline, change policy, archive-and-recreate, data loss, and rollback; reduce the per-store identity-stamp restatement to a link; and use the canonical role terms in the two tables (`REQ-002` controlled vocabulary, `REQ-003` responsibility statement, `REQ-004` duplicates reduced to links, `REQ-005` scoped counts, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit section 8e: the baseline paragraph, the accepted-schema table, and the recreation-impact table.

## Assumptions

- Step 3a verification (2026-12-01): line 26 states that `create_schema()` initializes all four schemas (rag, session, workflow, eventbus), while `scripts/db/create_schema.py` lines 135-140 create the three DB-layer schemas only; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 32 states that `eventbus.sqlite` is created by the EventBus service. Line 26 is outside this row's line set, so the Plan records the correction as an implementation-time decision; this document does not add a modification instruction for it.
- The identity-stamp value is stated once, in `docs/41_db/db_08_active_databases.md`; line 76's `PRAGMA user_version = 2` and line 68's stamp description are reduced to a link.
- Canonical role terms (plan decision D3): authoritative system of record, derived store, operational state store, disposable cache. ADR-008 line 148 names `mcp_dedup.sqlite` a disposable cache, so the ad-hoc term "disposable ledger" at line 87 is replaced by the canonical term plus the status and evidence qualification.

## Design decisions

- The two tables keep their columns; only the classification wording in the rows changes to the canonical terms, so the per-row recovery and rollback facts stay in this document, which owns them.

## Alternatives considered

N/A: docs-only single-file change; keeping ad-hoc terms is the condition the Plan's Problem section reports.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for the schema baseline, change policy, archive-and-recreate, data loss, and rollback.
2. Replace the identity-stamp restatement at lines 68 and 76 with a link to `docs/41_db/db_08_active_databases.md`.
3. Replace the ad-hoc classification terms in the two tables (lines 70-76 and 78-87) with the canonical role terms, qualifying `mcp_dedup.sqlite` with its operational status and reconciliation evidence.
4. Qualify the store-count statement in the baseline paragraph with the scoped term `platform database` as defined by `docs/41_db/db_08_active_databases.md`.

### Method

- Documentation-only change; the shared-fingerprint and refusal behavior is unchanged, so `tests/db/test_schema_validation_per_database.py` must pass unchanged.

### Details

- The archive-and-recreate runbook reference to `docs/41_db/db_08_active_databases.md` already exists at line 68 as "the db_08 runbook"; make it a link in the document's link form.

## Compatibility considerations

N/A: no test asserts this document's wording; the runbook behavior it describes is unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run pytest tests/db/test_schema_validation_per_database.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- The document carries its responsibility statement and reaches the inventory by link (`AC-003`).
- The identity-stamp value appears in one place only (`AC-006`).
- The two tables use the canonical role terms and every count statement names its scope (`AC-004`, `AC-005`).
- The line-26 contradiction is reported to the user rather than edited here.

## Out of Scope

- Line 26 (implementation-time decision per the Plan); the Canonical Source Registry; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-002` (controlled vocabulary), `REQ-003` (responsibility statement), `REQ-004` (duplicate detail reduced to links), `REQ-005` (scoped counts), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
