# Implementation procedure: docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md

## Goal

Cite the surviving module in the parallel-embedding bullet and add the module-size sweep record (measurements, the two merges, the rejected candidates with reasons, no threshold) to the ingester doc (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verification 20261218 at HEAD `09c92f60d`: superseded on the anchor position — the landed ingestrev009/010 batches added rows to this doc; the anchor holds by text, re-measured live at `:59`: the "Parallel Embedding" bullet reads "Embedding runs in `embed_workers` threads per URL group (`scripts/rag/ingestion/chunk_preparation.py`)." The doc already cites `scripts/rag/ingestion/embedding.py` in the "Embedding Input" bullet (same subsection 4.2).
- Cross-batch: satisfied — the ingestrev001/004/005/009/010 batches (`20261218-101924`, `-110544`, `-111732`, `-121230`, `-122025`) each added rows to this doc at different anchors and all landed before this verification; anchors re-measured by bullet text.
- Sweep numbers to record (re-measured live 20261218 at HEAD `09c92f60d`, `wc -c`): `embedding.py` 6147 B, `chunk_preparation.py` 3342 B, `document_manager.py` 6339 B, `document_persistence.py` 3235 B before the merges; both merged modules land about 9.2 KB and 9.5 KB against the existing 32768 B module-size gate (final measured values recorded in the section); the pre-merge sweep table (with the small `__init__.py` marker at 90 B, re-confirmed) is in the source issue.
- Wording constraint (REQ-005 grep read-back): the sweep record must not print the deleted file names (`chunk_preparation`, `document_persistence`, `_embed_and_store`); name them as "the chunk-preparation module" and "the document-persistence module" so `rg -n "chunk_preparation|document_persistence|_embed_and_store" scripts tests docs` stays empty while the history is preserved (plan Assumptions and the Issue's "record the sweep so it is not repeated").

## Design decisions
- Bullet fix: replace the citation in the "Parallel Embedding" bullet with `scripts/rag/ingestion/embedding.py` (AC-5); intent-level wording, no line numbers (plan Documentation Impact).
- Sweep record as a short measurement section: the two merges with their reason (one concern across two files with a one-way import), the merged sizes against the existing maximum-size gate as a measurement without proposing any minimum-size threshold (UNK-02 recommendation), and the rejected candidates with the Issue's reasons, each in one clause: the package `__init__.py` marker (package identity, `-m rag.ingestion.ingester` entry point and patch targets depend on it); `etag_manager.py` into `document_manager.py` (ETag decision surface versus document lifecycle; the fix is a shared read in one owner, not a merged file); `chunk_grouping.py` into `transaction_commit.py` (pre-commit pure transformation versus the transaction boundary); `pipeline_utils.py` (chunk-generation vocabulary under separate review; validation owner that several freshness fixes depend on staying stable); the crawler allocation's small pair `content_extractor.py` + `language_resolver.py` (measured and judged in the crawler batch, not here).

## Alternatives considered
- Recording the sweep with a numeric minimum-size threshold: rejected (plan UNK-02) — a numeric threshold needs owner approval and only a maximum-size gate exists.
- Naming the deleted modules verbatim in the sweep record: rejected — it would keep the AC-1/AC-3 read-back greps non-empty (Design decisions wording constraint).

## Implementation
### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure
- Update the bullet citation and add the sweep record section near the pipeline-module prose; no other content changes.

### Method
- Plan Phase 3, after both code phases; run the docs gates.

### Details
- The section title and placement are implementer discretion (heading style consistent with the surrounding subsections); `check_docs_consistency.py` compares cited paths against existing files, so only surviving paths may appear in backticked citations.

## Compatibility considerations
- `docs/21_rag/rag_02_01_ingestion_pipeline-overview.md` and `docs/21_rag/rag_05_04-error-handling-reference.md` are read back, not edited (plan Documentation Impact; the overview names neither merged module).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | read-back | `rg -n "Parallel Embedding" docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Bullet cites embedding.py (AC-5) |
| Sweep record | read-back | `rg -n "chunk_preparation|document_persistence|_embed_and_store" docs` | No hits (REQ-005) |
| Docs gates | static | `uv run python tools/check_docs_consistency.py` | Clean (AC-5) |

## Completion criteria
- The bullet cites the surviving module, the sweep record holds sizes, both merges and every rejected candidate with its reason, no deleted file name appears, and the docs gates are clean (REQ-006, AC-5).

## Out of Scope
- The code phases (seq 01-09), `rag_05_05` (seq 11), the overview and error-handling docs (read back only), any numeric size policy (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-233704 | 20261218-233704 | reconciliation findings: the sweep measurements at origin/master (5282/6251 B before, 8712/9373 B after) are the correct pre-merge values; the rejected-candidate bullet naming content_extractor.py + language_resolver.py is stale - no such files exist under scripts/ now (judged in the crawler batch before their deletion); two docs citations outside this row were fixed for the AC-1 grep: rag_02_06 line 82 and rag_02_05 line 32, both citing document_persistence.py |
| 2 | N/A: doc-only row, no tests added | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is the documentation update |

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
- **Requirement ID**: `REQ-006` (surviving citation, sweep record without threshold)
- **Source issue**: issues/20261214-215056_ingestrev012_merge-small-ingestion-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-181311_ingestrev012_merge-small-ingestion-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-123737
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`
