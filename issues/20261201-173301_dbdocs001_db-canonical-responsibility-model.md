# docs(db): establish the canonical database responsibility and classification model

## Priority
High

## Summary
Make `docs/41_db/db_08_active_databases.md` the single canonical source for the database inventory, Owner, Config source, Schema authority, Lifecycle, and Recovery classification. Define the classification vocabulary on separate axes, qualify every database-count statement with its scope, and reduce the copies of this information in `db_01`, `db_03`, `db_07`, and ADR-008 to links and to each document's own concern. Documentation only.

## Background
`docs/41_db/db_08_active_databases.md` (7.7 KB) already lists, for each of six SQLite stores (`rag`, `session`, `workflow`, `eventbus`, `mdq`, `mcp_dedup`), an Owner, Config source, Schema authority (or "Schema source" for `eventbus.sqlite`), and Lifecycle line. Other documents repeat parts of the same information:

- `db_01_architecture_and_schema-overview-and-config.md` (lines 34-36) states "Four platform databases exist", names each with its path keys and purpose, then states "Two derived or disposable stores live outside these platform databases" and describes the Owner, identity stamp, and recovery of `mcp_dedup.sqlite` and `mdq.sqlite`.
- `db_03_architecture_and_schema-migration-and-scaling.md` (lines 78-87) carries a per-database recreation table that classifies each store ("derived store", "disposable ledger").
- `db_07_api_and_operations-recovery-and-reference.md` (line 83 and its drill section) states recovery policy per data ownership and per "persistence domain".
- `db_09_mcp_dedup_and_execution_snapshot.md` (line 35) says `mcp_dedup.sqlite` is "one of the six SQLite stores: a store outside the four platform domains"; ADR-008's title says "Six SQLite Stores" and `db_08` cites its section "Derived Stores Outside the Four Domains".

Evidence of drift (Explicit in docs, 2026-12-01): `db_01` line 36 states `PRAGMA user_version = 1` for `mcp_dedup.sqlite`, while `db_08` (line 72), `db_09` (lines 56 and 302), and `db_03` (line 76) state `PRAGMA user_version = 2`. `db_08` labels the DDL line "Schema authority" for five stores and "Schema source" for `eventbus.sqlite`.

Terminology in use: `platform database`, `persistence domain`, `derived store`, `disposable cache`, `disposable ledger`, `disposable dedup-log cache`, and `active database`, without a stated classification axis. `mcp_dedup.sqlite` is called a "disposable cache" in `db_01`, `db_08` (line 86), and `db_09` (lines 192 and 308), while `db_08` (lines 77-85) and `db_09` record that it holds lease state, attempt history, a store identity generation, and reconciliation evidence, and that its evidence is "archive-only: it is never auto-rebuilt".

The memo this issue comes from (`memo-issue.md`) is documentation-only and says not to describe an `audit.sqlite` domain as implemented before its ADR is approved.

## Problem
- The inventory facts of a store (Owner, Config source, Schema authority, Lifecycle, Recovery classification) are maintained in more than one document, and the copies have already diverged (`user_version`).
- "Four" and "six" database counts appear without a stated scope (Agent-facing persistence domains, platform databases, or all active SQLite stores), so they read as contradictory.
- The classification vocabulary mixes persistence role (what the data is) with operational status (whether the store is active, configured, optional, or unavailable).
- The description of `mcp_dedup.sqlite` as a disposable cache understates its operational state and reconciliation evidence.
- A future approved persistence domain would have to be added to several independently maintained inventories and counts.

## Reason for Change
Each duplicate raises the cost of every later change to the database set and has already produced one factual drift. A single canonical inventory with a controlled vocabulary lets a later approved domain be added in one place and keeps counts checkable. The priority is High because Issue `dbdocs002` and any later persistence-domain change depend on this model.

## Implementation Intent
- State in `db_08_active_databases.md` that it is the canonical source for inventory, Owner, Config source, Schema authority, Lifecycle, and Recovery classification, and use one label ("Schema authority") for the DDL line of every store.
- Add a "Classification" section to `db_08` that defines, on separate axes:
  - persistence role: authoritative system of record, derived store, operational state store, disposable cache;
  - operational status: active database, configured database, optional database, unavailable database;
  - and, if `platform database` stays in use, its scope, distinguished from the system-wide active-store inventory.
  Each store section of `db_08` then carries its role and status.
- Give each affected document a short canonical-responsibility statement: `db_01` owns the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior; `db_03` owns the schema baseline, change policy, archive-and-recreate, data loss, and rollback; `db_07` owns recovery procedures, failure classification, and runbooks; ADR-008 owns the rationale, invariants, and approved decisions.
- Replace the inventory details that `db_01`, `db_03`, and `db_07` keep for themselves with links to `db_08`, and fix the `user_version` statement by removing the duplicate rather than editing it.
- Qualify each database-count statement with its scope, for example "four Agent-facing persistence domains" and "six active SQLite stores system-wide".
- Reclassify `mcp_dedup.sqlite` in the documents as an operational state store that carries reconciliation evidence, using the existing statements of `db_08` and `db_09` as the source; do not change what the code does.
- Keep the structure open for a future approved `audit.sqlite` domain: adding one store means one new section in `db_08` and no new inventory elsewhere.

## Target Files or Areas
- `docs/41_db/db_08_active_databases.md`
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (wording and cross-references only)
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` and `docs/41_db/db_02_architecture_and_schema-schema-reference.md` only where an inspected occurrence of a count or a classification term needs the same scope or term

## Required Changes
- Assign canonical ownership: add the canonical statement to `db_08` and a responsibility statement to each affected document; replace independently maintained inventory details elsewhere with links to `db_08`.
- Define the persistence-role and operational-status vocabulary once, in `db_08`, and use it in the other documents.
- Remove or reduce duplicated Owner, Config source, Schema authority, and Lifecycle descriptions from `db_01`, `db_03`, and `db_07`; keep each document's own concern as listed above.
- Qualify every database-count statement with its scope, including the title-level wording in links to ADR-008 where it is the document's own claim.
- Reassess the classification wording for `mcp_dedup.sqlite` as above.
- Search the repository's `docs/` for the terms `platform database`, `active database`, `four database`, `six database`, `persistence domain`, `authoritative store`, `derived store`, `operational store`, `disposable cache`, `Owner`, `Schema authority`, and `Config source`, and inspect every occurrence that states current specification.

## Constraints
- Documentation only: no change to runtime code, database schemas, configuration behavior, tests, CI behavior, or approved architecture decisions.
- Preserve front matter, heading levels, invariant identifiers, links, tables, and generated guard blocks (`<!-- AUTO-GENERATED ... -->`); do not edit a generated section by hand.
- Keep every ADR decision and invariant unchanged; the ADR edit is limited to wording and cross-references, and must pass `tools/check_adr_preservation.py` and `tools/check_adr_invariant_matrix.py`.
- Do not describe `audit.sqlite` as implemented current state; no occurrence of the name exists under `docs/` or `plans/` today. The issues `auditsql001` to `auditsql006` (filed 2026-12-01) name it only as a proposed future domain whose ADR is not yet approved.
- `skills/DESIGN.md` "Avoid implementation-reference duplication" and "Docs content policy": the new text states responsibilities and definitions, not restated code detail.
- Documents are English.

## Acceptance Criteria
- `db_08_active_databases.md` states that it is the canonical inventory and is the only document that independently maintains Owner, Config source, Schema authority, Lifecycle, and Recovery classification for each store.
- No other `docs/41_db/` document restates those five items for a store except through a link to `db_08`.
- The vocabulary of persistence roles and operational statuses is defined once and used consistently in `db_01`, `db_03`, `db_07`, `db_08`, `db_09`, and ADR-008.
- Every database-count statement in the inspected occurrences names its scope.
- `mcp_dedup.sqlite` is described consistently as an operational state store with reconciliation evidence, and no document still says only "disposable cache" for it without that qualification.
- The `user_version` of `mcp_dedup.sqlite` is stated in one place.
- No normative database-separation or recovery decision changes (diff review limited to wording, structure, and links).
- The documentation checks listed under Testing Expectations pass.

## Testing Expectations
- Run `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift`.
- Run the documentation checks by name: `tools/check_docs_structure.py`, `tools/check_docs_consistency.py` (all domains), `tools/check_docs_content_policy.py`, `tools/check_docs_quality.py`, `tools/check_adr_structure.py`, `tools/check_adr_reference.py`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py`, `tools/check_metadata_field_policy.py`, and the internal-link check; `tools/generate_reference_table.py` in check mode if a generated block lies in a touched file.
- Record the term search results (term, file, line, decision) in the implementing change.

## Documentation Impact
This issue is the documentation change. Whether the canonical-source registry (`docs/00_governance/governance_01_documentation-policy.md` "Canonical Source Registry", `config/documentation_canonical_sources.toml`) needs an entry for the database inventory is an open question below.

## Out of Scope
- Implementing `audit.sqlite` and approving its ADR.
- Changing database schemas, recovery code, or `mcp_dedup.sqlite` runtime behavior.
- Refocusing `docs/23_agent/` documents (Issue `dbdocs002`).
- Hand-editing generated blocks.

## Dependencies
- Blocks: issues/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md, which refocuses the Agent persistence documentation on the model defined here.
- Blocks: issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md, which adds `audit.sqlite` as one new store section in `db_08` using the vocabulary and scope-qualified counts defined here (coordination decision, 2026-12-01). This issue must not add audit text itself.

## Unresolved Questions
- Resolved 2026-12-01: no ADR for an `audit.sqlite` domain exists; the design issue `issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md` proposes it and depends on this issue. The name does not occur in `docs/` or `plans/`. Assumption stands: it is only a future domain, so this issue adds no audit text.
- 不明: whether the canonical-source registry should gain a claim type or row for "database inventory" (the `database-schema` claim type exists and points to `scripts/db/schema_sql.py` and two other DDL sources, not to `db_08`). Decision needed before or during the implementation; if yes, `config/documentation_canonical_sources.toml` and `governance_01` change in the same unit.
- 不明: the exact set of terms in the memo's list that appear in `db_02`, `db_04`, `db_05`, `db_06`, and `db_09`; the term search in Required Changes settles it.
- Assumption: no formatting defect in the source Markdown is in scope here; the memo's formatting items belong to `dbdocs002`.

## AI Implementation Instruction
- Edit only the listed documents; do not change code, config, or tests.
- Edit sources, never generated blocks, and run the checks of Testing Expectations before reporting done.
- When two documents disagree on a fact (for example `user_version`), take the value from the code or the schema authority named in `db_08`, not from the document you are editing, and say which source you used.
- Stop and report when a change would alter a normative ADR statement or when the `audit.sqlite` question above blocks a sentence.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-173301
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
