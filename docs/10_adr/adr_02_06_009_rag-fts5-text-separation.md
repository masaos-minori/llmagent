---
title: "ADR-009: Separating RAG FTS5 Search Text from LLM Presentation Text"
area: governance
tags:
  - rag
  - fts5
  - text-separation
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
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - adr_02_01_004_platform-environment-failure-handling-policy.md
  - governance_01_documentation-policy.md
---

# ADR-009: Separating RAG FTS5 Search Text from LLM Presentation Text

## Keywords

- rag
- fts5
- text separation
- chunks

## Status

Accepted

## Summary

Normalized text for search quality is separated from the readable original text presented to the LLM, and the purpose of each is fixed as an invariant. `chunks.content` is defined as the canonical source of LLM-facing text, and `chunks.normalized_content` as derived data used only for the FTS5 Index.

## Context

### Problem

Japanese BM25 search requires normalization by morphological analysis, but the context presented to the LLM must use the original readable text. Managing both texts in the same field creates a trade-off between search quality and LLM comprehensibility.

### Constraints

- `chunks_fts` is an external-content FTS5 table over `chunks` with a single indexed column, so what it indexes is decided by the text written to it, not by a separate column
- Japanese normalization (Sudachi) runs at chunking time and its result is stored in `chunks.normalized_content`
- Different tokenizer approaches are used for Japanese and for English/code
- The embedding of a chunk is computed from `content`, not from `normalized_content`

## Assumptions

- Target environment: a single host; the RAG layer owns `rag.sqlite` under the repository's per-process SQLite database separation
- Expected scale: limited concurrency
- Trust boundary: privileges are granted only within the processes of the RAG layer, not within SQLite
- External dependencies: none (SQLite is a local file)
- Items to re-evaluate if the assumptions no longer hold: distributed execution, integration with an external index store

## Decision

### Decision Details

1. `chunks.content` is the original readable text and the only text used for the LLM Context.
2. `chunks.normalized_content` is text normalized for search and is used only for the FTS5 Index.
3. FTS5 indexes `COALESCE(normalized_content, content)`.
4. Japanese text may be normalized by Sudachi or a similar tool; the choice of tool is outside this decision (Out of Scope).
5. For English, code, and text not subject to normalization, including Markdown heading chunks of non-Japanese sources, `normalized_content = NULL`, falling back to `content`. A Japanese Markdown heading chunk carries the normalized value, as every other Japanese chunk does.
6. A normalization failure never alters `content`: normalized text never replaces it, and a source file whose Japanese normalization fails produces no chunks.
7. The original text is not restored from `normalized_content`.
8. The FTS Trigger and manual rebuilds use the same text-selection rule.
9. Changes to the Tokenizer or normalization method do not change the original LLM-facing text.
10. Merged into Decision Detail 5; the number is kept so that existing references stay valid.
11. AugmentStage outputs only `content` and does not output `normalized_content` to the LLM Context.
12. A sentence whose normalization succeeds but yields empty text keeps its original text in `content`, with `normalized_content = NULL`.

### Scope

- **Target components**: `ChunkJapaneseMixin`, `AugmentStage`, `RagRepository`, `RagMaintenanceService`
- **Target processes**: the rag-pipeline MCP server (`AugmentStage`, `RagRepository`), the chunk_splitter and ingester processes (`ChunkJapaneseMixin`), and the Agent process (`RagMaintenanceService` only)
- **Target data**: the `chunks` table, the `chunks_fts` virtual table
- **Target Environment Profile**: production (the only supported execution mode; ADR-004 applies one failure-handling policy to every environment)
- **Target APIs or processing paths**: `AugmentStage.run()`, `_format_chunks()` (`scripts/rag/stages/augment.py`), `RagMaintenanceService.rebuild_fts()`

### Out of Scope

- Detailed configuration of individual Tokenizers
- Selection criteria for Sudachi dictionaries
- Selection criteria for the vector embedding model
- Details of the FTS5 tokenizer configuration
- Ranking algorithm for search results

## Rationale

### 1. Primary Reason for Adoption — Search Quality

Normalization by morphological analysis is required for Japanese BM25 search (see Context), and indexing the normalized text in FTS5 improves search quality.

### 2. Second Reason for Adoption — LLM Usability

Presenting normalized text to the LLM loses meaning and reduces its comprehension, so the LLM must receive the original readable text (see Context).

### 3. Third Reason for Adoption — Data Integrity

Keeping `content` as a separate, never-replaced field guarantees that every stored chunk carries its original text (INV-05, INV-06). A file whose normalization fails is left out of indexing as a whole (and counted as failed) rather than indexed with altered or partial text, so a stored chunk is never a lossy copy and `content` is always a reliable source of information.

## Alternatives Considered

### Alternative A: Single Text Field

- **Advantages:** simple structure; no data redundancy
- **Disadvantages:** lower Japanese search accuracy; a trade-off between normalization and readability
- **Reason for Rejection:** Rejected to prioritize Search Quality and LLM Usability and satisfy both requirements.
- **Reconsideration Conditions:** Japanese search is no longer needed; normalization becomes unnecessary

### Alternative B: Normalize Both Fields

- **Advantages:** simple structure; data consistency is ensured
- **Disadvantages:** lower LLM comprehension; the original readable text is lost
- **Reason for Rejection:** Rejected to prioritize LLM Usability and preserve LLM comprehension.
- **Reconsideration Conditions:** the LLM can understand normalized text; the original readable text is no longer needed

### Alternative C: No COALESCE Fallback

- **Advantages:** simple implementation; no errors occur
- **Disadvantages:** English/code cannot be searched; search quality becomes uneven
- **Reason for Rejection:** Rejected to prioritize Search Quality and enable search in all languages.
- **Reconsideration Conditions:** English/code search is no longer needed; normalization becomes mandatory

### Alternative D: Store the stopword-stripped projection as `content` for English (Shape A)

- **Advantages:** FTS5 would index the stripped text directly
- **Disadvantages:** `content` would no longer be the original text, which requires amending INV-04; no FTS quality measurement favors keeping the projection
- **Reason for Rejection:** Rejected to keep `content` the original readable text and to follow INV-04 without an exception.
- **Reconsideration Conditions:** An FTS quality measurement favors the stripped projection

## Consequences

### Positive Consequences

- Japanese search accuracy improves
- The quality of context presented to the LLM improves
- A stored chunk never loses its original text to normalization (INV-05, INV-08); a file whose normalization fails is left out and counted as failed, and must be re-chunked after the cause is fixed

### Negative Consequences

- Data redundancy increases
- The normalization pipeline adds complexity
- Debugging becomes harder because FTS5 and the LLM use different text

### Operational Consequences

- `/session rag-rebuild-fts` regenerates `chunks_fts` from the stored `content` and `normalized_content` through `RagMaintenanceService.rebuild_fts()`; it does not recompute normalization. The run is recorded as a job and reports success only after the FTS row count is re-measured against `chunks`.
- Changing the normalization method requires re-chunking the sources so that `normalized_content` is regenerated

### Security Consequences

- Trust boundary: privileges are granted only within the processes of the RAG layer, not within SQLite
- Secret handling: follow the principle of minimal exposure

## Invariants

- INV-01: `chunks.content` is the only text used for the LLM Context.
- INV-02: `chunks.normalized_content` is used only for the FTS5 Index.
- INV-03: FTS5 indexes `COALESCE(normalized_content, content)`.
- INV-04: For English, code, and text not subject to normalization — including Markdown heading chunks of non-Japanese sources — `normalized_content = NULL`, falling back to `content`; a Japanese Markdown heading chunk carries the normalized value.
- INV-05: A normalization failure never alters `content`: normalized text never replaces it, and a source file whose Japanese normalization fails produces no chunks.
- INV-06: The original text is not restored from `normalized_content`.
- INV-07: The FTS Trigger and manual rebuilds use the same text-selection rule.
- INV-08: Changes to the Tokenizer or normalization method do not change the original LLM-facing text.
- INV-10: AugmentStage outputs only `content` and does not output `normalized_content` to the LLM Context.
- INV-11: A sentence whose normalized text is empty keeps its original text in `content` with `normalized_content = NULL`.

INV-09 is not used; Decision Detail numbers and invariant numbers are therefore not aligned.

### English Text Selection

- **Decision.** For English, `chunks.normalized_content` is `NULL` and `chunks.content`
  is the original crawled text region (every word retained, including stopwords).
  English therefore follows INV-04 exactly; no exception is made.
- **Basis.** INV-04 already dictates `NULL` for English, so this follows the documented
  invariant without an exception. The rejected alternative is recorded in
  Alternative D.
- **Tradeoff.** Under this rule, FTS5 indexes the original `content` via
  `COALESCE(normalized_content, content)` (INV-03); search-time tokenization no longer
  drops stopwords, which may change English BM25 ranking but preserves the
  LLM-facing original.

## Failure Policy

### Failure Conditions

- When Japanese normalization fails (`TokenizationError`), chunking of that source file stops and no chunk is written for it; the failure is logged, the remaining source files are still processed, and chunks already stored for that file are left unchanged. The file is counted in `ChunkRunResult.failed`, not in `skipped`; this is a file-level failure that does not abort the run, not a Fail-Fast abort of the ingestion run (Explicit in code — `scripts/rag/ingestion/chunk_japanese.py` `_normalize_ja_sentence()`, `scripts/rag/ingestion/chunk_splitter.py` `ChunkSplitter.process_all()`)
- When an FTS Trigger fails, the statement on `chunks` that fired it fails with it (SQLite trigger semantics)

### Fail-Open or Degraded Conditions

- The startup classification of the consistency check results is owned by ADR-004 Decision Group 2 item 7 and described in ADR-005; this ADR defines no additional Fail-Open or Degraded condition

### Retry Policy

Not applicable (this ADR defines no retry policy of its own)

### Fallback Policy

Not applicable (no failure Fallback exists). The `COALESCE(normalized_content, content)` rule is a data-selection rule for chunks that have no `normalized_content`, not a Fallback for a failed normalization; a failed normalization never produces a chunk (see Failure Conditions).

## Data Ownership and Persistence

- **System of Record**: the `chunks` table (`content` + `normalized_content`)
- **Derived Data**: the `chunks_fts` virtual table
- **Ownership**: RAG layer (owner of the canonical data)
- **Persistence**: SQLite file system
- **Transaction Boundary**: per document
- **Recovery Source**: the `chunks` table (`content` + `normalized_content`); `chunks_fts` is rebuilt from it
- **Deletion Rule**: deleting a document removes its `chunks` rows by CASCADE and the matching `chunks_fts` rows by Trigger; the deletion order is defined by ADR-005

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| Normalized text is registered in FTS5 for Japanese | INV-03 | Integration | Yes | `tests/rag/test_fts_japanese.py::TestChunksAiTrigger::test_ja_normalized_content_indexed_in_fts`, `tests/rag/test_fts_japanese.py::TestChunksAiTrigger::test_trigger_uses_coalesce_order` |
| The original text is used for the LLM Context | INV-01 | Integration | Yes | `tests/rag/test_rag_pipeline.py::TestFormatChunksDesign2::test_content_appears_in_output` |
| For English and code, `content` is used for FTS5 | INV-04 | Integration | Yes | `tests/rag/test_fts_fallback.py::TestCodeFtsFallback::test_code_search_returns_original_content`, `tests/rag/test_fts_japanese.py::TestChunksAiTrigger::test_ja_raw_content_fallback_when_normalized_null` |
| The Index content is the same after an FTS rebuild | INV-07 | Regression | Yes | `tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_fts_trigger_and_manual_rebuild_use_same_text_selection_rule`, `tests/rag/test_fts_sync.py::TestFtsTriggerSync::test_rebuild_fts_preserves_normalized_content_semantics`, `tests/agent/services/test_rag_index_integrity.py::test_rebuild_fts_uses_coalesce` |
| `normalized_content` does not leak into the RAG Context Block | INV-02 | Integration | Yes | `tests/rag/test_rag_pipeline.py::TestFormatChunksDesign2::test_normalized_content_does_not_appear` |
| AugmentStage outputs only `content` | INV-10 | Integration | Yes | `tests/rag/test_rag_pipeline_stage.py::TestAugmentStage::test_augment_stage_content_only_invariant` |
| A normalization failure produces no chunk and leaves existing chunks unchanged | INV-05 | Unit | No | `tests/rag/ingestion/test_chunk_splitter.py` |
| The original text is never restored from normalized text by a rebuild | INV-06 | Integration | No | `tests/rag/test_fts_sync.py` |
| Tokenizer and normalization-setting changes do not change the original text | INV-08 | Unit | No | `tests/rag/ingestion/test_chunk_splitter.py` |
| An empty normalized value is stored as NULL with its original content | INV-11 | Unit | No | `tests/rag/ingestion/test_ingester.py` |

### Startup Validation

- `check_rag_consistency()` runs at startup
- Degraded findings, a failed check, and a timed-out check are recorded as warnings and startup continues; a Fatal finding aborts startup (ADR-004 Decision Group 2 item 7)

### Deployment Validation

- Check the consistency-check results before and after deployment
- The post-deployment consistency check passes

### Runtime Monitoring

- Health Check: consistency-check results
- Metrics: `fts_gap`, `fts_orphan_count`
- Logs: consistency-check events, error events
- Alert conditions: `fts_orphan_count > 0`
- Degraded condition: `fts_gap > 0`

### Manual Review

- Investigation of consistency-check mismatches
- Consistency-check verification before deployment
- INV-05, INV-06, INV-08, and INV-11 have partial automated coverage: the automated tests cover only
  the scenarios identified in the Automated Tests table.
- Manual review still covers a real Sudachi dictionary failure and a SplitMode or dictionary change; these
  remain Non-Blocking manual-review scope.

## Implementation Notes

- `ChunkSplitter` produces `(chunk_type, content, normalized_content)` triples: Japanese text is split and normalized by `ChunkJapaneseMixin`; English text, code blocks, and non-Japanese Markdown heading chunks (selected by `_is_markdown_source()`) get an empty `normalized_content`; a Japanese Markdown heading chunk is normalized.
- The ingestion transaction stores an empty `normalized_content` as NULL in `chunks`; the chunk embedding is computed from `content`.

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
- The Japanese normalization method or the Sudachi dictionary changes
- The FTS5 tokenizer or the indexed column set of `chunks_fts` changes
- The LLM context starts to use any text other than `chunks.content`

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
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-08; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-04)**: Folding INV-09 into INV-04, the Failure Conditions relabel, and the normalization-failure and existing-chunk reword, stating that a file whose normalization fails is counted as failed (`ChunkRunResult.failed`) and not as skipped. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-04 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-012.
- **Current Decision Approval (Shape B, English normalization)**: Approved as of 2026-11-19 under the task-level approval decision (repository owner). Scope: English `chunks.normalized_content` is `NULL` and `chunks.content` is the original crawled text (Shape B); records the rejected Shape-A tradeoff. Individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: The Startup Validation verification bullet states the startup classification as ADR-004 Decision Group 2 item 7 defines it, and the Fail-Open or Degraded Conditions entry refers to ADR-004 item 7 and ADR-005 instead of stating that no downgrade to warnings exists. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).
- **Current Decision Approval (amendment, 2026-12-24)**: Decision Details 4, 5, and 10 are reworded without changing any rule or invariant (Decision Detail 10 is merged into 5), and the invariant numbering note is added. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-053.
- **Current Decision Approval (pending)**: ADR-009 Decision Detail 5, INV-04, and the `ChunkSplitter` Implementation Notes sentence limit the NULL `normalized_content` rule for Markdown heading chunks to non-Japanese sources and state that a Japanese Markdown heading chunk carries the normalized value, as the chunker already behaves; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-054.

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-002: Per-Process Configuration Ownership and Config Isolation
- ADR-005: Relationship Between RAG Canonical Data and Derived Indexes
- ADR-004: Failure Handling Policy Across Environments

## Implementation References

- `scripts/rag/ingestion/chunk_splitter.py` — `ChunkSplitter._build_text_triples()`, `ChunkSplitter._is_markdown_source()`, `ChunkSplitter._build_chunk_payload()`
- `scripts/rag/ingestion/chunk_japanese.py` — `ChunkJapaneseMixin._chunk_japanese()`, `ChunkJapaneseMixin._normalize_ja_sentence()`
- `scripts/rag/ingestion/embedding.py` — `embed_and_store()` (embeds `content`)
- `scripts/rag/ingestion/transaction_commit.py` — `TransactionManager._insert_chunks_batch()`
- `scripts/rag/stages/augment.py` — `_format_chunks()`, `AugmentStage.run()`
- `scripts/agent/services/rag_maintenance_service.py` — `RagMaintenanceService.rebuild_fts()`
- `scripts/db/schema_sql.py` — `chunks_fts` and the `chunks_ai`, `chunks_au`, `chunks_ad` triggers
- `tools/check_chunks_fts_invariant.py` — direct `chunks_fts` write detection
- `chunks` table — `content`, `normalized_content`
- `chunks_fts` virtual table — FTS5 index over `COALESCE(normalized_content, content)`
- Tests — `tests/rag/test_fts_sync.py`, `tests/rag/test_fts_japanese.py`, `tests/rag/test_fts_fallback.py`, `tests/rag/test_rag_pipeline.py`, `tests/rag/test_rag_pipeline_stage.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `tests/agent/services/test_rag_index_integrity.py`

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
- [x] Each Invariant has a corresponding Verification (gaps: Verification > Manual Review)
- [x] Automatable verification does not rely only on Manual Review
- [x] The relationship with existing ADRs is recorded
- [x] The ADR does not contradict related Specifications
- [x] No discrepancy with the current implementation is confirmed (Known Deviations records none)
- [x] The Owner and required Reviewers are defined
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
