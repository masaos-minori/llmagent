---
title: "RAG MCP Internal Operations (Direct DB Access)"
area: rag
tags:
  - rag
  - configuration
related:
  - rag_00_document-guide.md
  - rag_05_01-configuration-reference.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - adr_02_06_005_rag-source-derived-index-relationships.md
---


# RAG MCP Internal Operations (Direct DB Access)

The following operations are internal processes of the RAG MCP service and access `rag.sqlite` directly via `SQLiteHelper("rag")`. These are **not** direct database accesses by the agent layer, but rather processing within the responsibility scope of the RAG MCP service.

## `list_documents()`

Exposed through the `rag_list_documents` MCP tool of the rag-pipeline MCP server to return a list of documents with their respective chunk counts.

See `list_documents()` in `scripts/mcp_servers/rag_pipeline/document_manager.py` for the current signature.

**Access Pattern:** Read-only queries against the `documents` and `chunks` tables.

## `delete_document()`

Exposed through the `rag_delete_document` MCP tool of the rag-pipeline MCP server to perform deletion of a document and its associated chunks/embeddings.

**Known gap:** `_make_helper()` builds `SQLiteHelper` without `sqlite_vec_so`, so the sqlite-vec extension is not loaded and the `chunks_vec` delete fails with `sqlite3.OperationalError: no such module: vec0`. The `rag_delete_document` tool currently cannot delete a document.

See `delete_document()` in `scripts/mcp_servers/rag_pipeline/document_manager.py` for the current signature.

**Deletion Order (Important):** This method delegates the deletion to the shared `delete_document_chain()` helper and issues no `DELETE` statement of its own. The helper enforces a strict deletion order to prevent orphaned records.

1. First, explicitly delete rows from `chunks_vec` (the embedding vectors corresponding to the document's chunks).
2. Delete the row from `documents` (`ON DELETE CASCADE` handles the cascading deletion of `chunks` rows, which in turn triggers synchronization of `chunks_fts`).

This order is necessary because `chunks_vec` does not have a foreign key constraint pointing to `chunks`. Explicit `DELETE` statements for the `chunks` table do not exist in the code (see [ADR-005](../10_adr/adr_02_06_005_rag-source-derived-index-relationships.md) for details).

The same helper backs the ingestion pipeline path, so the deletion order has one implementation shared by both paths — see [rag_02_04_ingestion_pipeline-ingester.md section 4.2.1](rag_02_04_ingestion_pipeline-ingester.md#421-immutable-deletion-order).

Other derivative records (e.g., rows in the `chunks` table) depend on cascading deletes or triggers where applicable.

---


## CLI Tools
For current CLI usage, run `crawler.py --help`, `chunk_splitter.py --help`, or `ingester.py --help` in `scripts/rag/ingestion/`.

## Keywords

- configuration
