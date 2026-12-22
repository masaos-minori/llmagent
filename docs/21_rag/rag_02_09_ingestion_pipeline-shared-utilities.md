---
title: "Shared Utilities Detail"
area: rag
tags:
  - shared-utilities
  - unicode-normalization
  - cosine-similarity
  - prompt-injection
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_02_08_ingestion_pipeline-shared.md
  - rag_05_01-configuration-reference.md
---

# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)

---

## Shared Utilities Detail (`scripts/rag/utils.py`)

This module provides stateless helpers shared by ingestion and query code.

**Vectors**

- `floats_to_blob()` packs a float list into a little-endian float32 BLOB for sqlite-vec. It raises `TypeError` for a non-list and `ValueError` for an empty list, non-numeric elements (a boolean, string, or null is not numeric), non-finite elements, or elements outside the float32 range; the element rules are the shared contract in `scripts/shared/vector_validation.py`, and no length rule applies because the query path packs vectors of the caller's length; a residual packing failure is logged and the `struct.error` is re-raised.

**Text normalization**

- `normalize_unicode()` applies NFKC normalization so that full-width and compatibility characters index consistently. It raises `TypeError` for a non-str input.

**Prompt injection sanitization**

- `sanitize_document()` replaces text matching the known injection patterns (for example "ignore instructions", "system:", "new instructions:") with a `[REMOVED]` marker and leaves clean text unchanged. It also replaces the boundary marker strings of the RAG context block, matched case-insensitively with optional whitespace inside the brackets, with the same `[REMOVED]` placeholder, so retrieved text cannot close or reopen the block; the phrase list is best-effort and this marker handling is the structural control.
- `sanitize_document_full()` does the same and also returns a `SanitizeResult` audit trail recording whether sanitization happened, the named detection categories, and the per-category occurrence counts; the recorded values are category names and counts, never the matched document text. A boundary-marker match counts as sanitization in that audit trail and is recorded under its own category name.
- `sanitize_field()` is the variant for single-line fields such as a chunk title or url: it collapses line breaks and control characters before applying the same sanitization, so a field cannot start a new line that mimics a header or a boundary marker.
- `format_chunk_content()` renders chunk content for a prompt site: it applies `sanitize_document()` first, truncates to `max_chars` only when it is not `None`, then flattens newlines only when `single_line` is true — the order is the documented contract, so a `max_chars` cut cannot leave a raw fragment of a neutralized boundary marker. These are query-time prompt-construction helpers, not ingestion write-path functions; the three query-time renderings (the augment stage's `_format_chunks`, `RagLLM.refine_context`, and `_build_rerank_prompt`) call them with their own explicit shapes.
- `chunk_label()` returns the `(title or url, sanitized url)` pair for a chunk header: both inputs go through `sanitize_field()`, the sanitized title is the label when it is non-empty and otherwise the sanitized url stands in, and the sanitized url is returned separately because the injected-block header uses it a second time after the `|` separator.

**URL validation**

- `validate_url()` returns true only for an http or https URL with a non-empty host.
- `is_local_file_url()` is the shared local-file URL rule: a `file://` URL with a non-empty remainder is a local-file URL, and a `file://` URL with nothing after the scheme names no file, so an artifact carrying it is rejected with the validation-failure reason. `local_file_url_path()` returns the decoded `Path` for a `file://` URL whose authority is empty or `localhost`, and None otherwise (bare prefix, foreign authority, non-file URL). `local_file_url()` builds the stored form (`file://` plus the resolved absolute path) and is the single writer of the `file://` literal.

The module is a library module: it attaches no log handler, and the caller controls log routing.

---

## Keywords

- shared-utilities
- unicode-normalization
- cosine-similarity
- prompt-injection
- rag
