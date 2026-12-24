---
title: "DocumentManager Detail"
area: rag
tags:
  - document-manager
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_05_01-configuration-reference.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
  - rag_05_07-rag-index-consistency-checks.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)

---

## 4.8 DocumentManager (`scripts/rag/ingestion/document_manager.py`)

`DocumentManager` manages the lifecycle of documents for `RagIngester`: detection of existing documents, document deletion, and post-ingestion consistency reporting.

**Existing-document handling (`handle_existing_document()`):** returns the document id together with a skip flag and a replace-chunks flag. The decision reads the stored freshness row once through the shared reader `read_stored_freshness()` (`etag_manager.py`); the class itself performs no freshness write. `DocumentStore.decide_existing_document()` (`document_manager.py`) is the entry point that owns this registered/skip/replace decision: it looks up the `documents` row, delegates to `handle_existing_document()`, and returns the decision tuple `TransactionManager.commit` executes, without writing any row itself. The file branch first asks the shared local-file rule in the RAG utilities (`is_local_file_url()`, `rag.utils`) to decide that a url names a local file, then applies the hash-comparison rule; the HTTP branch is unchanged.

- With `--force`, the document is never skipped and its chunks are replaced.
- For `file://` sources, the stored and new content hashes (kept in the `etag` column) are compared: a match skips the document, a mismatch triggers automatic re-ingestion, and a missing hash on either side counts as changed.
- For other sources, a skip happens only when the stored and new validators are both present in at least one of ETag and Last-Modified and equal; a page whose stored or new validators are both absent has no change signal, so it is re-ingested on every run. Otherwise the chunks are replaced and the freshness fields (`etag`, `last_modified`, `fetched_at`) are written by the document re-insert inside the same transaction, under the `ETagManager` guard: a stale incoming payload skips the replace and keeps the stored row, and a failed re-ingestion leaves chunks and freshness unchanged.
- When no stored row is found, the document is neither skipped nor replaced.

**Deletion:** `delete_existing_document()` and the module-level `delete_document_chain()` delete the `chunks_vec` rows of the document first and then the `documents` row; the cascade removes `chunks`. This order is the invariant defined by [ADR-005](../10_adr/adr_02_06_005_rag-source-derived-index-relationships.md).

**Post-ingestion consistency check (`check_consistency()`):** runs the RAG consistency check and logs each issue as a warning without failing the ingestion run. If the check itself raises a database or value error, the failure is logged and `None` is returned. The optional completion callback is invoked afterwards; an exception raised by the callback is logged and not re-raised. See [rag_05_07](rag_05_07-rag-index-consistency-checks.md).

---

## Keywords

- document-manager
- etag-manager
- doc_id
- rag
