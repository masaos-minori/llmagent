---
title: "ADR-005: Relationship Between RAG Canonical Data and Derived Indexes"
area: governance
tags:
  - rag
  - index
  - canonical-source
related:
  - adr_02_01_002_platform-config-isolation.md
  - rag_04_dto-models-types.md
  - rag_05_07-rag-index-consistency-checks.md
  - rag_05_08-rag-mcp-internal-operations-direct-db-access.md
  - db_02_architecture_and_schema-schema-reference.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_05_01-configuration-reference.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - adr_02_06_009_rag-fts5-text-separation.md
  - governance_01_documentation-policy.md
---

# ADR-005: Relationship Between RAG Canonical Data and Derived Indexes

## Keywords

- rag
- source data
- derived index
- chunks
- fts

## Status

Accepted

## Summary

`documents` and `chunks` are defined as the canonical data for document and chunk content, and `chunks_fts` and `chunks_vec` as rebuildable derived indexes, making the criteria for consistency checks, deletion order, and recovery unambiguous.

## Context

### Problem

The RAG infrastructure has four data stores, `documents`, `chunks`, `chunks_fts`, and `chunks_vec`, each with a different role. There is a risk of mistakenly updating canonical data from a derived index, and of orphan records arising from an inconsistent deletion order. A design guarantee is also needed that the data can be rebuilt even if FTS5 or the Vector Engine is replaced.

### Constraints

- Multiple derived-index tables coexist in `rag.sqlite`
- `chunks_fts` is an FTS5 virtual table and does not support standard FK constraints
- `chunks_vec` is a sqlite-vec extension and does not support standard FK constraints
- Because `chunks_vec` has no FK, explicit deletion is the primary mechanism on delete; the `chunks_vec_ad` trigger is only a backstop
- Consistency checks run at startup and manually

## Assumptions

- Target environment: a single host; the RAG layer owns `rag.sqlite` under the repository's per-process SQLite database separation
- Expected scale: limited concurrency
- Trust boundary: privileges are granted only within the processes of the RAG layer, not within SQLite
- External dependencies: none (SQLite is a local file)
- Items to re-evaluate if the assumptions no longer hold: distributed execution, integration with an external index store

## Decision

### Decision Details

1. `documents` is the canonical data per document. It holds per-URL metadata and has a `url` UNIQUE constraint.
2. `chunks` is the canonical data for chunk content. It has `content`, `normalized_content`, `chunk_index`, and a `doc_id` FK (ON DELETE CASCADE).
3. `chunks_fts` is a derived full-text-search index generated from `chunks`. It is synchronized by AFTER INSERT/AFTER UPDATE/AFTER DELETE triggers.
4. `chunks_vec` is a derived vector-search index generated from `chunks`. Explicit INSERTs are performed during the ingestion pipeline, and explicit DELETEs on deletion.
5. Canonical data is not updated from derived indexes. Direct INSERT/UPDATE into `chunks_fts` is prohibited outside the schema triggers and the `RagMaintenanceService` maintenance operations (rebuild through `/session rag-rebuild-fts`, per-URL reconciliation). (Explicit in code — `tools/check_chunks_fts_invariant.py` sanctioned paths)
6. Consistency checks detect differences using `chunks` as the reference.
7. When a document is deleted, the target `chunks_vec` rows are deleted first, then `documents` (CASCADE also deletes `chunks`; the triggers synchronize `chunks_fts` and clean `chunks_vec` as a backstop).
8. FTS5 synchronization and manual rebuilds follow the text-selection rule owned by ADR-009 (INV-03, INV-07); this ADR owns only the synchronization and rebuild operations.
9. Even if FTS5 or the Vector Engine is replaced, the indexes can be rebuilt from `documents` and `chunks`.
10. The following operational decisions are reflected in Operations:
    - `fts_gap > 0`: rebuild FTS5
    - `fts_orphan_count > 0`: rebuild FTS5
    - `orphan_vec_count > 0`: remove the orphan `chunks_vec` rows through `RagMaintenanceService.prune_orphan_vectors()`
    - `vec != chunks`: investigate as an embedding or synchronization failure
11. The ingestion path (`delete_document_chain()`) and the MCP deletion path (`DocumentManager.delete_document()` of the rag_pipeline MCP server) apply the same deletion order (`chunks_vec` before `documents`) through the shared helper.

### Scope

- **Target components**: `DocumentManager` (ingestion), `DocumentManager` (rag_pipeline MCP server), `RagMaintenanceService`, `check_rag_consistency()`
- **Target processes**: the Agent process, the ingester process, and the rag-pipeline MCP server process (its document deletion path)
- **Target data**: the `documents` table, the `chunks` table, the `chunks_fts` virtual table, the `chunks_vec` virtual table
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `DocumentManager.delete_existing_document()`, `delete_document_chain()`, rag_pipeline `DocumentManager.delete_document()`, `RagMaintenanceService.reconcile_url()`, `RagMaintenanceService.rebuild_fts()`

### Out of Scope

- Details of individual ingestion steps
- Selection criteria for the vector embedding model
- Details of the FTS5 tokenizer configuration
- Ranking algorithm for search results

## Rationale

### 1. Primary Reason for Adoption — Data Integrity

A clear canonical/derived boundary prevents reverse updates through the supported write paths and makes violations detectable through static and consistency checks.

### 2. Second Reason for Adoption — Operability

Defining the deletion-order invariant prevents orphan records. Because consistency checks and repair procedures are unified, operators are not left uncertain.

### 3. Third Reason for Adoption — Portability

Because the indexes can be rebuilt even if FTS5 or the Vector Engine is replaced, future technology migrations become easier.

## Alternatives Considered

### Alternative A: Derived indexes as authoritative

- **Advantages:** reverse lookup from the indexes is possible; the original text might be regenerated from search results
- **Disadvantages:** the original text is lost when a search index breaks; complete data loss if both indexes break; consistency checks run in the opposite direction
- **Reason for Rejection:** rejected to prioritize Data Integrity and prevent data loss caused by search-index corruption
- **Reconsideration Conditions:** search indexes become a more accurate source of information than the original text; redundancy of both indexes is established

### Alternative B: No deletion order invariant

- **Advantages:** simple structure; few dependencies
- **Disadvantages:** orphan records arise; risk of data loss; consistency checks become more complex
- **Reason for Rejection:** rejected to prioritize Data Integrity and prevent orphan records
- **Reconsideration Conditions:** sqlite-vec supports FK constraints; FTS5 supports standard DELETE

### Alternative C: Manual sync only

- **Advantages:** explicit control is possible; no trigger overhead
- **Disadvantages:** inconsistencies caused by human operational errors; no real-time synchronization; increased operational burden
- **Reason for Rejection:** rejected to prioritize Operability, ensuring real-time synchronization and preventing human operational errors
- **Reconsideration Conditions:** trigger performance problems become serious; manual synchronization tools become sufficiently mature

## Consequences

### Positive Consequences

- A clear separation between canonical and derived data is ensured
- The deletion-order invariant prevents orphan records
- Consistency checks and repair procedures are unified
- Replacing FTS5 or the Vector Engine becomes easier

### Negative Consequences

- `chunks_vec` has no FK (see Exceptions)
- The consistency-check thresholds are strict (zero tolerance)
- Trigger overhead
- Cost at rebuild time

### Operational Consequences

- A consistency check runs at startup
- Repairing a mismatch requires a manual command
- Rebuild with `/session rag-rebuild-fts` or `ingester.py --force`

### Security Consequences

- Trust boundary: privileges are granted only within the processes of the RAG layer, not within SQLite
- Secret handling: follow the principle of minimal exposure

## Invariants

- INV-01: Canonical data is not updated from derived indexes.
- INV-02: When a document is deleted, rows are deleted in the order `chunks_vec` → `documents`.
- INV-03: Normal FTS5 synchronization and manual rebuilds use the same generation rule, the text-selection rule owned by ADR-009 (INV-03, INV-07).
- INV-04: Consistency checks detect differences using `chunks` as the reference.
- INV-05: The ingestion path and the MCP deletion path use the same deletion order (`chunks_vec` before `documents`).

## Exceptions

- `chunks_vec` declares no foreign key to `chunks`, because an `sqlite-vec` virtual table cannot declare one. This limitation is accepted. Referential integrity between `chunks_vec` and `chunks` is maintained by three mechanisms: every deletion path deletes the `chunks_vec` rows explicitly before `documents` (INV-02, INV-05); the `chunks_vec_ad` trigger on `chunks` removes the matching vector row as a backstop, including on the `documents` cascade; and the consistency check reports `orphan_vec_count` (INV-04).

## Failure Policy

### Fail-Fast Conditions

- Document deletion requires a `write_mode=True` connection: foreign keys are enforced only in write mode, and without them the `documents` delete does not cascade to `chunks` (Explicit in code — `scripts/db/helper.py` `SQLiteHelper.open()`)

### Fail-Open or Degraded Conditions

- The startup classification of the consistency check results (Degraded findings, a failed check, a timed-out check) is owned by ADR-004 Decision Group 2 item 7; the severity routing and the startup messages are described in `rag_05_07` (`docs/21_rag/rag_05_07-rag-index-consistency-checks.md`) (Explicit in code — `scripts/agent/startup_validation.py`)
- The post-ingestion consistency check logs each issue as a warning and does not fail the ingestion run (Explicit in code — `scripts/rag/ingestion/document_manager.py` `DocumentManager.check_consistency()`)

### Retry Policy

Not applicable (this ADR defines no retry policy of its own)

### Fallback Policy

Not applicable (no Fallback exists: a mismatch is reported and repaired through the manual commands, never masked by switching to another index or data source)

## Data Ownership and Persistence

- **System of Record**: the `documents` table and the `chunks` table
- **Derived Data**: the `chunks_fts` virtual table and the `chunks_vec` virtual table
- **Ownership**: RAG layer (owner of the canonical data)
- **Persistence**: SQLite file system
- **Transaction Boundary**: per document
- **Recovery Source**: canonical data (`documents` + `chunks`)
- **Deletion Rule**: `chunks_vec` → `documents` (`chunks` via CASCADE, `chunks_fts` via Trigger)

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| No orphan `chunks_vec` rows remain after deletion | INV-02 | Integration | Yes | `tests/agent/services/test_rag_index_integrity.py::test_delete_document_chain_no_orphan_vec` |
| Deleting `documents` cascades the deletion to `chunks` | INV-02 | Integration | Yes | `tests/agent/services/test_rag_index_integrity.py::test_canonical_deletion_leaves_no_orphans_and_cascades_chunks` |
| The output of the FTS Trigger and of a manual rebuild match | INV-03 | Integration | Yes | `tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_fts_trigger_and_manual_rebuild_use_same_text_selection_rule` |
| The consistency check detects Gaps and Orphans | INV-04 | Regression | Yes | `tests/agent/services/test_rag_index_integrity.py::test_consistency_check_detects_fts_gap` |
| The MCP deletion path removes `chunks_vec` and cascades to `chunks` | INV-05 | Integration | Yes | `tests/mcp_servers/rag_pipeline/test_document_manager.py::TestDeleteDocument::test_cascades_to_chunks_and_removes_chunks_vec` |
| The deletion helper deletes `chunks_vec` before `documents` | INV-02 | Unit | Yes | `tests/rag/ingestion/test_delete_chain.py::TestDeleteDocumentChain::test_delete_chunks_vec_before_documents` |
| A direct `chunks_fts` INSERT/UPDATE outside the sanctioned paths is detected | INV-01 | Lint regression | Yes | `tests/test_chunks_fts_invariant_lint.py::test_violation_detected` |
| `chunks_fts` is derived from `chunks` (no direct INSERTs) | INV-01 | Integration | Yes | `tests/agent/services/test_rag_index_integrity.py::test_chunks_fts_is_trigger_synced` |

### Startup Validation

- `check_rag_consistency()` runs at startup
- Degraded findings, a failed check, and a timed-out check are recorded as warnings and startup continues; a Fatal finding aborts startup (ADR-004 Decision Group 2 item 7)

### Deployment Validation

- Check the consistency-check results before and after deployment
- The post-deployment consistency check passes

### Runtime Monitoring

- Health Check: consistency-check results
- Metrics: `fts_gap`, `fts_orphan_count`, `orphan_vec_count`
- Logs: consistency-check events, error events
- Alert conditions: `fts_orphan_count > 0`
- Degraded condition: `fts_gap > 0` or `orphan_vec_count > 0`

### Manual Review

- Investigation of consistency-check mismatches
- Consistency-check verification before deployment

## Implementation Notes

- Schema triggers on `chunks` keep `chunks_fts` synchronized and clean `chunks_vec` as a backstop for direct `chunks` deletes; `chunks_vec` rows are written explicitly by the ingestion pipeline.
- `delete_document_chain()` deletes the `chunks_vec` rows of a document, then the `documents` row; the cascade removes `chunks`. The rag_pipeline MCP server's `DocumentManager.delete_document()` calls this same helper, so both paths apply the order through one implementation.
- `RagMaintenanceService.rebuild_fts()` regenerates `chunks_fts` under the ADR-009 text-selection rule, the same as the triggers.
- `check_rag_consistency()` computes the counts and mismatches from `chunks`; the startup check and `/session rag-consistency` report them.

See Implementation References for the current file/symbol list.

## Known Deviations

Not applicable

## Review Triggers

Re-evaluate this ADR when any of the following conditions occurs.

- The operational scale or concurrency changes significantly
- The deployment changes from a single host to multiple hosts or a distributed configuration
- Security or audit requirements change
- Performance targets or resource constraints change
- An external protocol or adopted library is changed or discontinued
- Failure history shows that the assumptions or the Failure Policy are no longer valid
- The reasons for rejecting an alternative no longer hold
- `sqlite-vec` supports FK constraints
- FTS5 supports standard DELETE
- Persistent storage moves to something other than files

## Approval

### Required Reviewers

- Architecture Owner
- Affected Component Owner
- Security Reviewer: when there is a security impact
- Operations Reviewer: when operations, monitoring, or recovery are affected
- Data Owner: when data ownership, schema, or retention are affected

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval (amendment, 2026-12-04)**: The Decision 10 remediation for `orphan_vec_count > 0`, the Decision 11 shared-helper sentence, and the startup-check bullet reword under Fail-Open or Degraded Conditions. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-004.
- **Current Decision Approval (amendment, 2026-12-04)**: Rewriting Decision 8 and the `RagMaintenanceService.rebuild_fts()` Implementation Note to reference ADR-009 (INV-03, INV-07) instead of restating the text-selection expression. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-005.
- **Current Decision Approval (amendment, 2026-12-04)**: Moving the startup classification of the consistency check results from the RAG guide to ADR-004 in Fail-Open or Degraded Conditions. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-020.
- **Current Decision Approval (amendment, 2026-12-04)**: Referencing the ADR-009 text-selection invariants (INV-03, INV-07) from INV-03. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-06)**: The Startup Validation verification bullet states the startup classification as ADR-004 Decision Group 2 item 7 defines it (Degraded findings, a failed check, and a timed-out check are warnings and startup continues; a Fatal finding aborts startup), replacing the statement that a mismatch records only a warning. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-004: Failure Handling Policy Across Environments
- ADR-009: Separating RAG FTS5 Search Text from LLM Presentation Text — synchronization and rebuilds follow its text-selection rule

## Implementation References

- `scripts/rag/ingestion/document_manager.py` — `DocumentManager.delete_existing_document()`, `delete_document_chain()`
- `scripts/agent/services/rag_maintenance_service.py` — `RagMaintenanceService.reconcile_url()`, `RagMaintenanceService.rebuild_fts()`
- `scripts/db/rag_consistency.py` — `check_rag_consistency()`
- `scripts/mcp_servers/rag_pipeline/document_manager.py` — `DocumentManager.delete_document()`
- `scripts/db/schema_sql.py` — RAG schema and triggers
- `tools/check_chunks_fts_invariant.py` — direct `chunks_fts` write detection
- `documents` table — `url` UNIQUE, `title`, `lang`, `fetched_at`, `etag`, `last_modified`, `chunking_strategy`
- `chunks` table — `content`, `normalized_content`, `chunk_index`, `chunk_type`, `doc_id` FK
- `chunks_fts` virtual table — FTS5 trigger synchronization
- `chunks_vec` virtual table — sqlite-vec KNN index
- Triggers — `chunks_ai`, `chunks_au`, `chunks_ad`, `chunks_vec_ad`
- Tests — `tests/agent/services/test_rag_index_integrity.py`
- Tests — `tests/rag/ingestion/test_delete_chain.py`, `tests/rag/test_fts_sync.py`, `tests/mcp_servers/rag_pipeline/test_document_manager.py`, `tests/test_chunks_fts_invariant_lint.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
