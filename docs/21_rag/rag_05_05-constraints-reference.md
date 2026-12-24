---
title: "Constraints Reference"
area: rag
tags:
  - rag
  - configuration
related:
  - rag_00_document-guide.md
  - rag_05_01-configuration-reference.md
---


# Constraints Reference

The chunk-size, chunk-overlap, crawl-depth, and max-pages bounds are unvalidated heuristics (each owning config file's inline comment says so); no rationale or empirical basis for the specific values is recorded in this repository. Current operational values are owned by `config/chunk_splitter.toml` and `config/crawler.toml` (see [Configuration Reference](rag_05_01-configuration-reference.md)).

| Constraint | Rule | Behavior when violated | Enforcement |
|---|---|---|---|
| Language detection | CJK ratio at or above a threshold → `ja`, otherwise `en`; text shorter than the minimum detection length uses the language hint | No error | `detect_lang()` (`scripts/rag/ingestion/crawler_utils.py`) |
| Chunk size | Keeps chunks at a useful retrieval granularity; value in `config/chunk_splitter.toml` | Sub-minimum chunks are discarded as noise; over-maximum sections are split by sentence-level chunking | `scripts/rag/ingestion/chunk_splitter.py` |
| Chunk overlap | A trailing slice of the previous chunk preserves context; value in `config/chunk_splitter.toml` | A negative value, or `max_chunk` or more, raises `PipelineValidationError` | `ChunkSplitter.__init__` |
| Embedding dimensions | Fixed code-level constant (`get_embedding_dims()`), float32 little-endian BLOB; changing the model requires a code change | `TypeError` for a non-bytes blob, `ValueError` for a wrong length | `scripts/shared/vector_validation.py` (element count, numeric type rejecting booleans, finiteness, float32 range); the consistency check verifies every stored row |
| Crawl depth | Bounds BFS traversal time and external-site load; value in `config/crawler.toml` | BFS traversal ends for the site; not an error | `scripts/rag/ingestion/link_discovery.py` |
| Max crawl pages | Bounds processing time and storage growth; value in `config/crawler.toml` | BFS traversal ends for the site; not an error | `scripts/rag/ingestion/orchestrator.py` |
| Database | SQLite single node only (`ADR-008` assumption: a single host, multiple processes) | Not enforced per request; see the ADR's "Reconsideration Conditions" | Architectural |
| `chunk_index` | Non-negative `int`, no implicit conversion | `bool` is rejected before the `int` check | `_validate_int_non_negative` |
| `url` | Required non-empty string for both artifact types | No fallback | `_validate_str` |
| `content` | Required non-empty for chunk artifacts; a crawl artifact may be empty only when `code_blocks` is non-empty | Rejected | `_validate_str`; cross-field rule |
| `lang` | Any non-empty string at parse time; `ja`/`en` at document insertion | `ValueError` | `DocumentStore.validate_lang()` and the `documents.lang` CHECK constraint |
| `chunking_strategy` | Any non-empty string; `"text"`/`"heading"` is a convention only, not used for dispatch | Consistency is checked within a URL group | `_validate_str` |

These bounds are tuning heuristics with no recorded quality-impact guidance; verify retrieval quality before changing them.

**Evidence:**
- CJK threshold, character count threshold, chunk size/overlap, embedding dims/endianness: Explicit in code (`scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `scripts/shared/vector_validation.py` for the dimension and for the element, finiteness, and float32-range rules applied by `scripts/rag/utils.py:floats_to_blob`, `config/chunk_splitter.toml`).
- Crawl depth and max pages: Explicit in code (`max_depth` is a required key); operational values are in `config/crawler.toml`.
- Artifact envelope: `schema_version` is `1`, `artifact_type` is `crawl` or `chunk` (the reader's own type), `created_by` is `crawler` or `chunk_splitter`, and `generation_id` matches 16 lowercase hex characters: Explicit in code (`scripts/rag/ingestion/pipeline_utils.py` `validate_envelope()`).
- `chunk_index`/`url`/`content` validation, `lang`/`chunking_strategy` parse-time non-enforcement: Explicit in code
  (`scripts/rag/ingestion/pipeline_utils.py` validator definitions, `read_crawl_json()`/`read_chunk_json()` call sites).
- `lang` allowed set (`ja`, `en`): Explicit in code (`scripts/rag/ingestion/document_manager.py` `DocumentStore.validate_lang()`, `scripts/db/schema_sql.py` `documents.lang` CHECK).

---


## Keywords

- configuration
- constraints
- chunking
- embedding-dims
