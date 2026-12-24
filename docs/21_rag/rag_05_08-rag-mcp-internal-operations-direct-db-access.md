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

The delete connection loads sqlite-vec from the server's `sqlite_vec_so` setting, because `chunks_vec` is a `vec0` virtual table. If the setting is empty or the extension cannot be loaded, the delete fails and nothing is committed. `list_documents()` does not load the extension.

See `delete_document()` in `scripts/mcp_servers/rag_pipeline/document_manager.py` for the current signature.

**Deletion order:** The method delegates to the shared `delete_document_chain()` helper, which the ingestion path also uses, and issues no `DELETE` statement of its own. See [rag_02_04 section 4.2.1](rag_02_04_ingestion_pipeline-ingester.md#421-immutable-deletion-order).

---

## Keywords

- configuration
