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

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the pre-edit section `8e` stated no responsibility
  statement, restated the identity-stamp components at line 68 and the value `PRAGMA user_version = 2` at line 76,
  used the ad-hoc term "disposable ledger" for `mcp_dedup.sqlite` at line 87, and stated the six-store rule without
  naming its scope. Positions recorded at procedure generation are pre-change positions; they are replaced by this cycle.
- Reported, not edited, per the procedure's completion criteria: line 26 states that `create_schema()` initializes
  all four schemas (rag, session, workflow, eventbus), while `scripts/db/create_schema.py::create_schema()` creates
  the three DB-layer schemas only (its docstring names rag, session, and workflow) and
  `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` states that `eventbus.sqlite` is created by the
  EventBus service. Line 26 is outside this row's line set, so the correction remains an implementation-time
  decision that needs a target row (`rules/workflow-lifecycle.md` Plan Amendment Approval Classes); it is reported
  here for the user's decision.
- Identity stamp: the value now appears once, in `docs/41_db/db_08_active_databases.md`. This document reaches it by
  link in both places. Recorded: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` still states the value at its
  lines 56 and 302; those are that row's own change and are not edited by this procedure.
- Canonical role terms: `mcp_dedup.sqlite` is now called `disposable cache` (ADR-008's term, Plan decision D2) with
  the operational-state (owner leases) and reconciliation-evidence (`call_attempt_history`) qualification. `mdq.sqlite`
  already used the canonical term `derived store`, so its row was not changed. The four platform rows carry no
  classification term in these tables, so no term change was needed there; the tables keep their columns and their
  per-row recovery, data-loss, and rollback facts, which this document owns.
- Count statement: the six-store rule now names its scope — the four platform databases as `db_08` defines them plus
  the two stores outside that scope.
- Gate results as expected and reported, not passed silently: `check_docs_structure.py` passes at 17366 bytes within
  the default ceiling (no size exception recorded for this file), `check_docs_consistency.py --domain db`,
  `check_canonical_document_prose.py`, `check_metadata_field_policy.py`, `check_docs_quality.py`,
  `check_docs_japanese.py`, `check_workitem_structure.py --archived-status`, `run_validation_gates.py`, and
  `run_validation_gates.py drift` pass. `check_docs_content_policy.py --strict` reports one warning in
  `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, a file this procedure does not change, outside its scope.
  Coverage gate: N/A — documentation-only cycle, no test step.
  `tests/db/test_schema_validation_per_database.py` passes unchanged (33 passed); no test file was added.
- Term-search record for this row (`REQ-010`; line numbers are pre-edit positions):

  | Term | File | Line | Decision |
  |---|---|---|---|
  | identity-stamp restatement | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 68, 76 | Replaced by the link to `db_08` in both places |
  | `disposable ledger` | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 87 | Replaced by `disposable cache` with the status and evidence qualification |
  | `derived store` | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 62, 86 | Kept; already the canonical term |
  | count statement | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 68 | Qualified with the scoped term `platform database` as `db_08` defines it |
  | responsibility statement | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 68 (section 8e head) | Added at the start of section 8e, naming this document's own concern only |
  | `create_schema()` four-schema claim | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 26 | Out of scope; reported to the user, not edited |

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-093547 | 20261202-093547 | responsibility statement at the head of section 8e, the two identity-stamp restatements replaced by links to db_08, the ad-hoc disposable-ledger term replaced by the canonical role term with its status and evidence qualification, and the six-store count statement scoped; tables keep their columns |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-093547 | 20261202-093547 | named checkers pass at 17366 bytes within the default ceiling; the one content-policy warning is in a file outside this row's scope; line 26's four-schema contradiction is reported to the user, not edited; test_schema_validation_per_database.py passes unchanged (33 passed); coverage gate N/A |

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
