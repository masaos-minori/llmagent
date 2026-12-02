## Goal
- Make `docs/41_db/db_08_active_databases.md` the single maintained source of the SQLite-store inventory and its per-store attributes, define the classification vocabulary once, and reduce every other document's copy of that information to a link plus that document's own concern.

## Priority
High

## Scope
- **In-Scope**: canonical inventory statement and controlled vocabulary in `docs/41_db/db_08_active_databases.md`; a per-document canonical-responsibility statement in each inspected document; replacement of duplicated Owner, Config source, Schema authority, Lifecycle, and Recovery-classification detail with links; scope qualification of every database-count statement in the inspected documents; label unification (`Schema source` → `Schema authority`); correction of the stale ADR-008 heading-name citation; the factual correction of `rotate_all_dbs()` coverage found during inspection.
- **Out-of-Scope**: `audit.sqlite` implementation or its ADR; runtime code, schema, configuration behavior, tests, CI behavior; changes to approved architecture decisions; hand-editing generated guard blocks; the Agent persistence refocus (plan `dbdocs002`); new consistency tests (the user's decision: verification uses the existing gates).
- **Dependencies**: `N/A: none` — this Plan is not waiting on another Plan or Issue. It is the prerequisite of `dbdocs002`, which applies this Plan's vocabulary and scoped counts, so `dbdocs002` runs after this Plan is implemented.

## Background
`docs/41_db/db_08_active_databases.md` already carries, for each of the six stores, an Owner, Config source, Schema authority (or `Schema source` for `eventbus.sqlite`), and Lifecycle line. `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, and `docs/90_deployment/deployment_01_deployment.md` each restate part of the same facts. Adversarial verification against current source confirmed the drift the Issue reports (`user_version`) and found two further items: a stale ADR-008 heading-name citation, and an inaccurate `rotate_all_dbs()` coverage statement in `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`.

## Problem
- The five inventory attributes of a store are maintained in more than one document, and the copies have already diverged.
- Database counts (`four`, `six`) appear without a stated scope, so they read as contradictory.
- The classification vocabulary mixes persistence role with operational status.
- `mcp_dedup.sqlite` is described only as a disposable cache in some documents while other documents record the lease state, attempt history, store identity generation, and reconciliation evidence it carries.
- A future approved persistence domain would have to be added to several independently maintained inventories.

## Reason for Change
Each duplicate raises the cost of every later change to the database set, and one factual drift has already occurred. A single maintained inventory with a controlled vocabulary lets a later domain be added in one place and keeps counts checkable. The priority is High because `dbdocs002` and any later persistence-domain change depend on this model.

## Implementation Intent
- State the inventory ownership in `docs/41_db/db_08_active_databases.md` in wording that does not assert canonical-source status for a claim type (per the user's decision that no Canonical Source Registry row is added), and use one label, `Schema authority`, for the DDL line of every store.
- Define the classification vocabulary once, on two axes (persistence role; operational status), plus the scope of `platform database`, in a new `Classification` section of `docs/41_db/db_08_active_databases.md`; each store section carries its role and status.
- Give each affected document a one-sentence canonical-responsibility statement for its own concern, and replace its inventory detail with a link.
- Qualify every count statement with its scope.
- Keep `mcp_dedup.sqlite` under ADR-008's role term and qualify it with the operational-status and evidence attributes instead of reclassifying the role.
- Record the term search results (term, file, line, decision) in the implementing change.

## Requirements
- `REQ-001`: `docs/41_db/db_08_active_databases.md` is the single document that maintains the inventory and the five attributes for each store, and uses one label (`Schema authority`) for every store's DDL line.
- `REQ-002`: the persistence-role axis, the operational-status axis, and the scope of `platform database` are defined once, in `docs/41_db/db_08_active_databases.md`, and used consistently in the other inspected documents.
- `REQ-003`: each affected document carries a canonical-responsibility statement for its own concern and reaches the shared facts through a link.
- `REQ-004`: the duplicated attribute detail in the other documents is reduced to links, and the `mcp_dedup.sqlite` identity-stamp value is stated in one place only.
- `REQ-005`: every database-count statement in the documents this Plan edits names its scope.
- `REQ-006`: `mcp_dedup.sqlite` keeps ADR-008's role term and is qualified in every inspected document with the operational-state and reconciliation-evidence attributes that `docs/41_db/db_08_active_databases.md` and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` already record.
- `REQ-007`: the structure stays open for a future approved domain: adding one store means one new section in `docs/41_db/db_08_active_databases.md` and no new inventory elsewhere.
- `REQ-008`: the `rotate_all_dbs()` coverage statement in `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` matches `scripts/db/rotation.py`.
- `REQ-009`: every cross-document citation of the ADR-008 section name matches that ADR's actual heading.
- `REQ-010`: verification uses the existing documentation gates only; no new test file is added, and the term-search results are recorded with the change.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Modify: inventory-ownership statement, new `Classification` section, role and status line per store, single `Schema authority` label, corrected ADR-008 heading-name citation, future-store rule | Canonical source of the model; two citations name a heading that does not exist in ADR-008; `eventbus.sqlite` uses `Schema source` | `REQ-001`, `REQ-002`, `REQ-006`, `REQ-007`, `REQ-009`, AC-001, AC-002, AC-007, `REQ-010` | Lines 20-24 and 26-95 confirm the per-store lines exist; lines 63 and 88 cite "Derived Stores Outside the Four Domains" while ADR-008's heading is "Stores Outside the Four Platform Domains"; line 72 states `PRAGMA user_version = 2`, matching `scripts/shared/mcp_dedup_schema.py` (checked in Step 2) | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: canonical-responsibility statement for the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior; remove the duplicated per-store inventory detail and the duplicated identity-stamp value; qualify the count statement | The copy at line 36 restates inventory facts and states `PRAGMA user_version = 1`, which contradicts the code and every other document | `REQ-001`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, AC-003, AC-005, AC-006, `REQ-010` | Line 34 and line 36 confirmed by read; `scripts/shared/mcp_dedup_schema.py` defines `_USER_VERSION = 2`; `scripts/db/create_schema.py` validates by fingerprint only and reads no `user_version` (checked in Step 2) | `tests/db/test_schema_validation_per_database.py` | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify: align the one inspected classification-term occurrence (`Schema source`, `persistence domain`) to the canonical vocabulary and link to the canonical inventory | The Issue restricts this document to inspected occurrences that need the same term; line 58 is such an occurrence | `REQ-002`, `REQ-003`, `REQ-006`, AC-004, `REQ-010` | Line 58 states "Independent persistence domain per ADR-008 INV-04" and "Schema source: `scripts/eventbus/schema.sql`" (checked in Step 2) | `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify: canonical-responsibility statement for the schema baseline, change policy, archive-and-recreate, data loss, and rollback; reduce the per-store identity-stamp restatement to a link; use the canonical role terms in the two tables | The tables classify stores with ad-hoc terms ("derived store", "disposable ledger") and restate the identity stamp | `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, AC-004, AC-005, `REQ-010` | Lines 68, 70-76, and 78-87 confirmed by read; line 76 states `PRAGMA user_version = 2` (checked in Step 2); line 26 claims `create_schema()` initializes all four schemas, which contradicts `scripts/db/create_schema.py` lines 135-140 (three schemas) — outside this row's line set, so no edit is planned for it (found in Step 3a, 2026-12-01) | `tests/db/test_schema_validation_per_database.py` | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: canonical-responsibility statement for maintenance and rotation; scope-qualify the count statement; correct the `rotate_all_dbs()` coverage wording | Line 38 says `rotate_all_dbs()` covers "all four databases", while `scripts/db/rotation.py::rotate_all_dbs()` archives rag, session, and workflow and `eventbus.sqlite` is archived by `python -m eventbus.db_tools rotate` | `REQ-003`, `REQ-005`, `REQ-008`, AC-005, AC-008, `REQ-010` | Line 38 read; the same line also attributes per-database rotation to eventbus, which `scripts/db/rotation.py` does not perform, so the correction covers the whole line rather than only the "all four databases" clause (checked in Step 3a, 2026-12-01); `scripts/db/rotation.py` docstring and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 11 step 1 agree (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify: canonical-responsibility statement for recovery procedures, failure classification, and runbooks; reach the inventory through a link; scope-qualify the count wording | Line 83 states per-domain recovery policy and cites ADR-008; the drill section states the drilled domains without naming the two stores outside the domains | `REQ-003`, `REQ-005`, AC-004, AC-005, `REQ-010` | Line 83 read; section 12 confirms drills cover rag, session, and workflow and that `eventbus.sqlite` is verified by `python -m eventbus.db_tools verify` (checked in Step 2) | `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` | Verified |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify: scope-qualify the store-count statement; reduce the two identity-stamp restatements to a link; qualify the two `disposable cache` statements with the operational-status and evidence attributes | Lines 192 and 308 state only "disposable cache" while lines 56-65 record lease state, attempt history, generation, and reconciliation evidence | `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, AC-004, AC-005, AC-006, `REQ-010` | Lines 35, 56, 65, 192, 302, and 308 read; line 35 already names "six SQLite stores" and "four platform domains" (checked in Step 2) | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Modify: correct the ADR-008 section-name citation; keep the deployment-domain statement about `mdq.sqlite` with its link to the canonical inventory | Line 294 cites the heading name that no longer exists in ADR-008; the count wording needs the scoped term defined by `REQ-002` | `REQ-002`, `REQ-003`, `REQ-005`, `REQ-009`, AC-004, AC-005, AC-007, `REQ-010` | Line 294 read; ADR-008 heading list confirms the current heading (checked in Step 2). Added by user decision on the Inspected-finding scope | `tests/deploy/test_init_db_schema_gate.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Normative source for the role term of `mcp_dedup.sqlite` (line 148), the four-domain boundary (line 40, DD-25, INV-19), and the heading name the citations must match; already scope-qualified, so it is not edited | `REQ-006`, `REQ-009`; the Plan's design decision D2 |
| `docs/40_shared/shared_01_overview.md` | Inspected count usages at lines 129 and 131; judged consistent once the scope of `platform database` is defined, so no edit | `REQ-002`, `REQ-005` |
| `docs/40_shared/shared_02_03_types_and_protocols-reference.md` | Inspected count usage at line 19 (`DbConfig` holds the four platform database paths); contradicts `scripts/db/config.py`, which has three path fields; not a target row, so this Plan makes no edit there and the wording is an implementation-time decision | `REQ-002`, `REQ-005` |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Largest remaining copy of the model; edited by `dbdocs002`, not by this Plan | `REQ-002`; `dbdocs002` |
| `scripts/shared/mcp_dedup_schema.py` | Authoritative value of `_USER_VERSION` (line 45) used to decide which document's statement is stale | `REQ-004` |
| `scripts/db/rotation.py` | Authoritative coverage of `rotate_all_dbs()` used to correct the maintenance statement | `REQ-008` |
| `tests/deploy/test_init_db_schema_gate.py` | Pins the literal path of `docs/41_db/db_08_active_databases.md` in `deploy/init_db.sh` stderr; the file name and its inventory role must stay valid | `REQ-001`, `REQ-010` |
| `docs/00_governance/governance_01_documentation-policy.md` | Single-normative-source rule and the Canonical Source Registry vocabulary that constrain the wording of `REQ-001` | `REQ-001`, `REQ-010`; decision D1 |
| `config/documentation_canonical_sources.toml` | Read to confirm that no registry row is added for the inventory (user decision) and that the existing `database-schema` entries point to DDL sources | `REQ-001`; decision D1 |

## Acceptance Criteria
- `AC-001` (`REQ-001`): `docs/41_db/db_08_active_databases.md` states that it maintains the inventory and the five attributes, and uses `Schema authority` for every store.
- `AC-002` (`REQ-002`): the role axis, the status axis, and the scope of `platform database` are defined once in that document.
- `AC-003` (`REQ-003`): every document this Plan edits carries its own responsibility statement and reaches shared facts by link.
- `AC-004` (`REQ-002`, `REQ-003`, `REQ-004`, `REQ-009`): no other `docs/` document edited by this Plan restates the five attributes, and every citation of the ADR-008 section name matches the actual heading.
- `AC-005` (`REQ-005`): every count statement in the edited documents names its scope.
- `AC-006` (`REQ-004`, `REQ-006`): the identity-stamp value appears in one place, and `mcp_dedup.sqlite` is qualified with its operational-state and evidence attributes wherever it is described only as a disposable cache.
- `AC-007` (`REQ-007`): the documented rule for a future store is one new section in `docs/41_db/db_08_active_databases.md` and no new inventory elsewhere.
- `AC-008` (`REQ-008`): the maintenance statement matches `scripts/db/rotation.py`.
- `AC-009` (`REQ-010`): the documentation gates named in the Validation plan pass, the term-search record is attached to the change, and no test file is added.

## Tests
- No new test file (user decision). `REQ-010` is satisfied by running the existing gates listed in the Validation plan; the test files listed under `Related Tests` are run unchanged to prove that no assertion depends on the removed wording.
- `REQ-001` / `REQ-004`: `tests/deploy/test_init_db_schema_gate.py` and `tests/db/test_schema_validation_per_database.py` must pass unchanged; the first proves that the inventory path and the identity-stamp gate wording still resolve.
- `REQ-008`: `tests/db/test_db_maintenance.py` must pass unchanged; the wording change must match the behavior it asserts.
- `REQ-006`: `tests/shared/test_mcp_dedup.py` must pass unchanged; no runtime behavior change is permitted by this Plan.

## Documentation Impact
- This Plan is itself the documentation change; its targets are the `Implementation Target Files` rows in the DB chapter (`docs/00_index.md` task mapping for the `db` domain) plus the Deployment chapter row. No code-driven documentation update is produced, so no additional document is named here.
- No normative ADR statement changes; the ADR row is a reference row, and the change stays inside per-area documents.

## Assumptions
- No Canonical Source Registry row is added for the database inventory (user decision), so `docs/41_db/db_08_active_databases.md` states inventory ownership without asserting canonical-source status for a claim type; `tools/check_canonical_document_prose.py` must report no finding for the new wording.
- No new consistency test is added (user decision); the existing gates cover terminology, internal links, and registry conflicts.
- The count usage at `docs/40_shared/shared_01_overview.md` lines 129 and 131 is consistent with the defined scope of `platform database` and needs no change; it was inspected, not inferred.
- `docs/40_shared/shared_02_03_types_and_protocols-reference.md` line 19 states that `DbConfig` holds the four platform database paths, which contradicts `scripts/db/config.py` (`DbConfig` has three path fields: `rag_db_path`, `session_db_path`, `workflow_db_path`); eventbus is not a `DbConfig` field. That file is not a target row of this Plan, so the wording is an implementation-time decision, not a scope item of this Plan: if it is to be corrected, a target row is needed first (`rules/workflow-lifecycle.md` Plan Amendment Approval Classes). Found in Step 3a verification, 2026-12-01.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` line 26 states that `create_schema()` initializes all four schemas (rag, session, workflow, eventbus), while `scripts/db/create_schema.py::create_schema()` (lines 135-140) creates the three DB-layer schemas only and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 32 states that `eventbus.sqlite` is created by the EventBus service. Line 26 is outside this row's cited line set, so correcting it is an implementation-time decision, not a scope item of this Plan. Found in Step 3a verification, 2026-12-01.
- `dbdocs002` applies this Plan's vocabulary to the Agent documents after this Plan is implemented; the overlap on `docs/41_db/db_08_active_databases.md` is a sequencing dependency, not a conflicting scope.
- Step 3a re-verification (2026-12-01): the source issue is archived at `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`; the `Evidence revision` line was re-recorded at HEAD `9eb09ed3aa68c3904026b31ea4e8fa96cb992bce`, at which every cited file is unchanged except that moved path.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` needs no edit because its count statements already name the scope; if the implementation decides to add a cross-reference there, `tools/check_adr_preservation.py` treats an added reference as a change, so it would need the user's decision instead of an edit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether an `audit.sqlite` ADR exists or is proposed | The name occurs nowhere under `docs/`, `issues/`, or `plans/` (checked 2026-12-01) | User decision at implementation time; this Plan adds no audit text beyond the future-store rule of `REQ-007` | False |
| UNK-02 | Whether the wording that satisfies `REQ-001` triggers a `CANONICAL-PROSE-001` finding in `tools/check_canonical_document_prose.py` | No run of the checker against the proposed wording yet; the checker is WARNING-level and exits 0 | Run the checker after the wording is written; adjust the wording, since the user's decision forbids a registry row | False |
| UNK-03 | Whether `dbdocs002` needs `related:` metadata updates in documents it does not otherwise edit | `docs/41_docs_structure` rules apply to files it edits only; its target rows were reduced by user decision | `dbdocs002`'s implementation pass confirms or refutes each defect before editing | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Medium | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low | 17 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | 23 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: eight target rows, seven documents plus the Deployment chapter, and a vocabulary that later documents consume.

Canonical-source ownership (architecture analysis, docs-appropriate substitute for the import-graph commands; no Python target, so `lint-imports` and `.importlinter` are not applicable):

- `docs/41_db/db_08_active_databases.md` — inventory ownership (Owner, Config source, Schema authority, Lifecycle, Recovery classification, role, status).
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` — separation rationale, `DbConfig`, `SQLiteHelper`, connection behavior.
- `docs/41_db/db_02_architecture_and_schema-schema-reference.md` — schema and table reference.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` — schema baseline, change policy, archive-and-recreate, data loss, rollback.
- `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` — maintenance and rotation operations.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` — recovery procedures, failure classification, runbooks.
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` — the dedup store's own contract.
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` — rationale, invariants, approved decisions.
- `docs/90_deployment/deployment_01_deployment.md` — deployment and provisioning facts.

Dependency graphing (reference scan, `rg -F "db_08_active_databases"`): the inventory document is referenced by `docs/40_shared/shared_01_overview.md`, `docs/40_shared/shared_00_document-guide.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/01_overview/overview_01_01-arch-process.md`, `docs/01_overview/overview_02_files.md`, `docs/90_deployment/deployment_01_deployment.md`, and `tests/deploy/test_init_db_schema_gate.py` (which asserts the path string in `deploy/init_db.sh` stderr). The rows of this Plan are the documents that state the shared facts; the referrers that only link to them are reference rows.

Consumer scan: no symbol, schema, or shared constant changes, so `tools/scan_change_consumers.py` is not applicable; the consumer surface is the reference scan above plus `tests/deploy/test_init_db_schema_gate.py`, recorded as a reference row.

Predictable fallout check:
- Module size: `N/A: no Python target`.
- Skill size: `N/A: no covered instruction file changes`.
- Pinned counts: `tests/deploy/test_init_db_schema_gate.py` pins the inventory path string, not a count; `tools/check_canonical_source_registry.py` counts 19 registry entries and the 13 claim types — no change, so no pinned-count test is affected. `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` pins the store-ownership inventory in code, not in docs, and is unaffected.
- Tool inventory: `N/A: no tool added or removed`.
- Generated blocks: `docs/90_deployment/deployment_01_deployment.md` contains an `AUTO-GENERATED` guard block at lines 357-365 (the DB Path Reference table); the row's targeted line 294 is outside that block, and hand-editing inside the block stays out of scope. No other target row contains a guard block (re-checked by grep, 2026-12-01; the earlier `N/A` claim was wrong).
- Validation quality baseline: `N/A: no Python target`.

Design decisions:
- **D1 — wording of the canonical statement.** Alternatives: (a) assert canonical-source status for the inventory claim, which under `docs/00_governance/governance_01_documentation-policy.md` requires a registry entry; (b) state inventory ownership in non-normative wording and remove the duplicates elsewhere. Chosen: (b), because the user decided that no registry row is added and because a per-area document must not restate normative content. Compatibility impact: `tools/check_canonical_document_prose.py` may report a WARNING if the wording drifts toward a claim-type assertion (UNK-02).
- **D2 — role term for `mcp_dedup.sqlite`.** Alternatives: (a) keep ADR-008's normative term and express the operational-state aspect on the status axis; (b) adopt `operational state store` as the role term, which contradicts an Accepted ADR and needs an amendment. Chosen: (a), per the user's decision. No ADR change.
- **D3 — vocabulary axes.** Persistence role: authoritative system of record, derived store, operational state store, disposable cache. Operational status: active database, configured database, optional database, unavailable database. `platform database` keeps its current meaning, scoped to the four DB-layer platform databases, and is distinguished from the system-wide inventory of active stores. Alternative considered: one mixed axis; rejected because it is the cause of the reported problem.
- **D4 — label for the DDL line.** `Schema authority` for every store, including `eventbus.sqlite`. Alternative: keep `Schema source` for eventbus because a registry `database-schema` entry names `scripts/eventbus/schema.sql`; rejected because the label is a document convention, and the registry entry already names the source.
- **D5 — recovery-drill coverage wording.** `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 12 already lists the drilled domains (rag, session, workflow) and the EventBus verification path; the change names the two stores outside the domains instead of implying domain coverage.
- **D6 — scope boundary for inspected findings.** `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and `docs/90_deployment/deployment_01_deployment.md` were outside the Issue's file list; the user decided that both become target rows. The count usages in `docs/40_shared/` were judged consistent and are reference rows.

Historical analysis: `Churn (30d)` and `Bus Factor` are filled from `tools/fill_affected_areas.py` after the Plan is written (see the Affected areas table).

Operational dependency inspection: `N/A: no runtime process, port, or database file is touched`; no lock check is required because no database file changes.

## Implementation steps
1. **Phase 1: Canonical model in the inventory document**
   - [ ] Add the inventory-ownership statement and the `Classification` section, define the two axes and the scope of `platform database`, and state the future-store rule (`REQ-001`, `REQ-002`, `REQ-007`; `docs/41_db/db_08_active_databases.md`).
   - [ ] Add the role and status line to each of the six store sections, unify the DDL label to `Schema authority`, and correct the two ADR-008 heading-name citations (`REQ-001`, `REQ-002`, `REQ-006`, `REQ-009`; `docs/41_db/db_08_active_databases.md`).
2. **Phase 2: Remove the duplicated inventory in the overview document**
   - [ ] Add the responsibility statement, replace the per-store inventory detail and the identity-stamp restatement with a link, qualify the count statement, and align the role term (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`).
3. **Phase 3: Align the schema-reference document**
   - [ ] Replace the inspected term occurrence with the canonical term and add the link to the canonical inventory (`REQ-002`, `REQ-003`, `REQ-006`; `docs/41_db/db_02_architecture_and_schema-schema-reference.md`).
4. **Phase 4: Align the migration document**
   - [ ] Add the responsibility statement, reduce the identity-stamp restatement to a link, and use the canonical role terms in the two tables (`REQ-002`, `REQ-003`, `REQ-004`; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`).
5. **Phase 5: Correct the maintenance document**
   - [ ] Add the responsibility statement, scope-qualify the count, and correct the `rotate_all_dbs()` coverage wording against `scripts/db/rotation.py` (`REQ-003`, `REQ-005`, `REQ-008`; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`).
6. **Phase 6: Correct the recovery document**
   - [ ] Add the responsibility statement, reach the inventory by link, and name the drill coverage for the stores outside the domains (`REQ-003`, `REQ-005`, `REQ-006`; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`).
7. **Phase 7: Qualify the dedup document**
   - [ ] Scope-qualify the count statement, reduce the two identity-stamp restatements to links, and qualify the disposable-cache statements with the status and evidence attributes (`REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`; `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`).
8. **Phase 8: Correct the Deployment chapter citation**
   - [ ] Correct the ADR-008 section-name citation and use the scoped count term (`REQ-002`, `REQ-003`, `REQ-005`, `REQ-009`; `docs/90_deployment/deployment_01_deployment.md`).
9. **Phase 9: Verification**
   - [ ] Run the gates of the Validation plan, record the term-search results (term, file, line, decision) with the change, and confirm that no test file is added (`REQ-010`; the eight target rows).
   - [ ] `deploy.sh` is not involved: no `scripts/` or `config/` file changes, so no deploy step is required; the deploy gate test is run to prove the inventory path reference still resolves (`REQ-010`; `tests/deploy/test_init_db_schema_gate.py`).

### Release units
N/A: no release unit — each phase changes one document and can be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Gate pass over the changed docs | `uv run python tools/run_validation_gates.py` | Pass for the docs rows |
| `docs/41_db/db_08_active_databases.md` | Structural and link check | `uv run python tools/check_docs_structure.py docs/41_db/db_08_active_databases.md` | No findings; internal links and anchors resolve |
| `docs/41_db/db_08_active_databases.md` | Canonical-prose check of the ownership wording | `uv run python tools/check_canonical_document_prose.py` | No finding for the new wording (UNK-02) |
| `docs/41_db/db_08_active_databases.md` | Term consistency | `uv run python tools/check_docs_consistency.py --domain db` | No claim conflict against `scripts/` and config |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Table-ownership inventory unchanged | `uv run python tools/check_db_separation.py` | Pass (no schema or path change) |
| all target rows | Content policy and quality | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py` | No findings |
| `docs/90_deployment/deployment_01_deployment.md` | Config-key and DB-path cross-check | `uv run python tools/check_docs_consistency.py --domain deployment` | Pass |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | ADR preservation, unchanged | `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_authority.py` | Pass with no ADR change |
| all target rows | Field policy | `uv run python tools/check_metadata_field_policy.py` | No findings |
| `tests/deploy/test_init_db_schema_gate.py` | Regression run, unchanged test | `uv run pytest tests/deploy/test_init_db_schema_gate.py` | Pass; the inventory path string still appears in stderr |
| `tests/db/test_db_maintenance.py`, `tests/db/test_recovery_drill.py`, `tests/shared/test_mcp_dedup.py`, `tests/db/test_schema_validation_per_database.py` | Regression run, unchanged tests | `uv run pytest tests/db tests/shared/test_mcp_dedup.py` | Pass; no runtime behavior change |
| gate mapping | Drift check | `uv run python tools/run_validation_gates.py drift` | No drift |

## Risks
- **Risk**: a broadened scope (`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/90_deployment/deployment_01_deployment.md`) diverges from the Issue's file list → **Mitigation**: the user confirmed both rows before the freeze; the factual basis is recorded in each row's `Repository Evidence`.
- **Risk**: the ownership wording can be read as a normative canonical-source claim, which `governance_01` would then require to be registered → **Mitigation**: decision D1 keeps the wording non-normative and the registry unchanged; `tools/check_canonical_document_prose.py` is run before finishing.
- **Risk**: term normalization across seven documents can change a normative sentence in ADR-008 → **Mitigation**: the ADR is a reference row, the change is limited to per-area documents, and `tools/check_adr_preservation.py` plus `tools/check_adr_authority.py` are run before finishing.
- **Risk**: removing duplicated identity-stamp wording can break a test that asserts the literal wording → **Mitigation**: `tests/deploy/test_init_db_schema_gate.py` asserts the inventory path and the gate message, not the value; the test is run unchanged, and `deploy/init_db.sh` is not edited.
- **Risk**: `dbdocs002` re-edits the same documents → **Mitigation**: this Plan owns the vocabulary and the row-level edits; `dbdocs002` applies only links and editorial corrections, recorded as a sequencing dependency in its plan and in this Plan's Assumptions.
- **Risk**: the count usages left unedited in `docs/40_shared/` may still read as contradictory → **Mitigation**: they are recorded as inspected-and-consistent under the defined scope; if the implementation finds a contradiction, it is reported instead of edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: canonical model and vocabulary in the inventory document | Completed | — | 20261202-092911 |  |
| 2 | Phase 2: remove the duplicated inventory in the overview document | Completed | — | 20261202-093139 |  |
| 3 | Phase 3: align the schema-reference document | Completed | — | 20261202-093308 |  |
| 4 | Phase 4: align the migration document | Completed | — | 20261202-093551 |  |
| 5 | Phase 5: correct the maintenance document | Completed | — | 20261202-093750 |  |
| 6 | Phase 6: correct the recovery document | Completed | — | 20261202-093928 |  |
| 7 | Phase 7: qualify the dedup document | Completed | — | 20261202-094204 |  |
| 8 | Phase 8: correct the Deployment chapter citation | Completed | — | 20261202-094417 |  |
| 9 | Phase 9: gate verification and term-search record | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-223956_01_docs_41_db_db_08_active_databases.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-223956_02_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-223956_03_docs_41_db_db_02_architecture_and_schema-schema-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-223956_04_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-223956_05_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-223956_06_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261201-223956_07_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md | 7 | Procedure | Completed | — | — |
| implementations/20261201-223956_08_docs_90_deployment_deployment_01_deployment.md.md | 8 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-192410
- **Evidence revision**: 9eb09ed3aa68c3904026b31ea4e8fa96cb992bce
- **Related target files**: `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue "Implementation Intent" bullet 1, "Required Changes" bullet 1, "Acceptance Criteria" bullet 1; per-store lines of `docs/41_db/db_08_active_databases.md` read in Step 2 | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Confirmed by repository evidence |
| REQ-002 | Issue "Implementation Intent" bullet 2, "Required Changes" bullet 2, "Problem" bullet 3 | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Explicit in issue |
| REQ-006 | Issue "Problem" bullet 4, "Implementation Intent" bullet 6, "Acceptance Criteria" bullet 5 | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Explicit in issue; the role term follows the user decision of 2026-12-01 (ADR-008 line 148) |
| REQ-007 | Issue "Implementation Intent" bullet 7, "Constraints" bullet 4 | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Explicit in issue |
| REQ-009 | Issue "Background" last paragraph; the cited heading does not exist in ADR-008 (confirmed in Step 2) | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Confirmed by repository evidence |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_08_active_databases.md` | 1 | AC-001, AC-002, AC-007 | `tests/deploy/test_init_db_schema_gate.py::test_dedup_init_aborts_on_legacy_store_without_mutating_it` | Explicit in issue; the no-new-test part is a user decision |
| REQ-001 | Issue "Implementation Intent" bullet 1, "Required Changes" bullet 1, "Acceptance Criteria" bullet 1; per-store lines of `docs/41_db/db_08_active_databases.md` read in Step 2 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-004 | Issue "Problem" bullet 1, "Required Changes" bullet 3, "Acceptance Criteria" bullet 6 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-006 | Issue "Problem" bullet 4, "Implementation Intent" bullet 6, "Acceptance Criteria" bullet 5 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue; the role term follows the user decision of 2026-12-01 (ADR-008 line 148) |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 2 | AC-003, AC-005, AC-006 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue; the no-new-test part is a user decision |
| REQ-002 | Issue "Implementation Intent" bullet 2, "Required Changes" bullet 2, "Problem" bullet 3 | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-004 | `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` | Explicit in issue |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-004 | `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` | Explicit in issue |
| REQ-006 | Issue "Problem" bullet 4, "Implementation Intent" bullet 6, "Acceptance Criteria" bullet 5 | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-004 | `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` | Explicit in issue; the role term follows the user decision of 2026-12-01 (ADR-008 line 148) |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 3 | AC-004 | `tests/tools/test_check_db_separation.py::test_mdq_store_registered_in_ownership_inventory` | Explicit in issue; the no-new-test part is a user decision |
| REQ-002 | Issue "Implementation Intent" bullet 2, "Required Changes" bullet 2, "Problem" bullet 3 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-004, AC-005 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-004, AC-005 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-004 | Issue "Problem" bullet 1, "Required Changes" bullet 3, "Acceptance Criteria" bullet 6 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-004, AC-005 | `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-004, AC-005 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-004, AC-005 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue; the no-new-test part is a user decision |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-005, AC-008 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-005, AC-008 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-008 | Step 2 finding at `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 38 against `scripts/db/rotation.py`; reached through the Issue "Required Changes" bullet 5 term search | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-005, AC-008 | `tests/db/test_db_maintenance.py` | Derived from confirmed evidence |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 5 | AC-005, AC-008 | `tests/db/test_db_maintenance.py` | Explicit in issue; the no-new-test part is a user decision |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 6 | AC-004, AC-005 | `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` | Explicit in issue |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 6 | AC-004, AC-005 | `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` | Explicit in issue |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 6 | AC-004, AC-005 | `tests/db/test_recovery_drill.py::test_all_domains_drill_passes_and_live_dbs_untouched` | Explicit in issue; the no-new-test part is a user decision |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-004, AC-005, AC-006 | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Explicit in issue |
| REQ-004 | Issue "Problem" bullet 1, "Required Changes" bullet 3, "Acceptance Criteria" bullet 6 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-004, AC-005, AC-006 | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Confirmed by repository evidence |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-004, AC-005, AC-006 | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Explicit in issue |
| REQ-006 | Issue "Problem" bullet 4, "Implementation Intent" bullet 6, "Acceptance Criteria" bullet 5 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-004, AC-005, AC-006 | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Explicit in issue; the role term follows the user decision of 2026-12-01 (ADR-008 line 148) |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` | 7 | AC-004, AC-005, AC-006 | `tests/shared/test_mcp_dedup.py::test_acquire_creates_owned_pending_row` | Explicit in issue; the no-new-test part is a user decision |
| REQ-002 | Issue "Implementation Intent" bullet 2, "Required Changes" bullet 2, "Problem" bullet 3 | `docs/90_deployment/deployment_01_deployment.md` | 8 | AC-004, AC-005, AC-007 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-003 | Issue "Implementation Intent" bullet 3, "Required Changes" bullet 3, "Acceptance Criteria" bullet 2 | `docs/90_deployment/deployment_01_deployment.md` | 8 | AC-004, AC-005, AC-007 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-005 | Issue "Problem" bullet 2, "Required Changes" bullet 4, "Acceptance Criteria" bullet 4 | `docs/90_deployment/deployment_01_deployment.md` | 8 | AC-004, AC-005, AC-007 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-009 | Issue "Background" last paragraph; the cited heading does not exist in ADR-008 (confirmed in Step 2) | `docs/90_deployment/deployment_01_deployment.md` | 8 | AC-004, AC-005, AC-007 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-010 | Issue "Testing Expectations"; the no-new-test decision is a user decision recorded 2026-12-01 | `docs/90_deployment/deployment_01_deployment.md` | 8 | AC-004, AC-005, AC-007 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue; the no-new-test part is a user decision |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-223956 -->
