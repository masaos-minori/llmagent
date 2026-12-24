---
title: "ChunkSplitter Detail"
area: rag
tags:
  - chunk-splitter
  - chunking-strategies
  - sudachi
  - markdown-heading
  - crawler
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_05_01-configuration-reference.md
  - rag_05_04-error-handling-reference.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)


## 3. ChunkSplitter (`scripts/rag/ingestion/chunk_splitter.py`)

### 3.1 Class Overview

`ChunkSplitter` splits `rag-src/*.json` files into chunks based on language and content type, saving them to `rag-src/chunk/`. Each run writes one generation per source: chunk files `{stem}-{generation_id}-{idx:04d}.json` (the id is a deterministic 16-hex digest of the grouping-key fields and the ordered chunk content) and a manifest `{stem}-{generation_id}.manifest`. Files are written under temporary names and published in descending index order, the manifest is published, the complete generation is validated through the envelope-validated reader (manifest, count, SHA-256 hashes, generation id, contiguous indices), and only then the pointer `{stem}.active` is switched with `os.replace`. The previous generation is removed after activation, never before, so a failed rebuild leaves the previous generation active. A rerun with `force=False` is skipped when the pointer names a generation that validates completely, where each chunk file may be in `chunk/` or, after ingestion, in `registered/`; a forced rebuild of identical content that is complete in `chunk/` is a no-op, and a forced run that produces no chunks retires the previous generation. A skip is identified by the source stem and the active generation id, which its log record names, and the skip decision reads only the pointer and the generation, not the source file. A source that cannot be read or chunked keeps its existing generation. Language-specific splitting is composed from `ChunkEnglishMixin` and `ChunkJapaneseMixin`. The JSON payload shapes are defined by `CrawlJsonPayload` and `ChunkMetadata` in `scripts/rag/ingestion/pipeline_utils.py`; the chunk payload shape that the pipeline writes is enforced by that module's writer and reader pair, and pinned by the field contract in 3.4a. The chunk grouping keys are owned by that `ChunkMetadata`: the generation-id digest takes them in its declaration order, and a metadata mapping missing one of them raises instead of hashing a placeholder.

### 3.1.1 Markdown Heading Chunking Configuration

Current values are owned by `config/chunk_splitter.toml`. `md_index_enable` enables heuristic Markdown detection for non-`.md` sources, and `md_snippet_max_chars` bounds one heading section before it falls back to sentence-based chunking. `.md`, `.markdown` and `.mdx` sources use heading chunking whatever `md_index_enable` is, and a heading section that fits within `md_snippet_max_chars` is written as one chunk even when it is longer than `max_chunk`. The `min_chunk`/`max_chunk`/`md_snippet_max_chars` relation is validated only when `md_index_enable` is true, at construction, so the exemption is not a configuration error.

### 3.1.2 Chunking Parameters (Shared with crawler)

`min_chunk` and `max_chunk` bound chunk size in characters: text exceeding `max_chunk` is split, except on the English sentence path, where a single sentence longer than `max_chunk` is kept whole, so a sentence-derived chunk may exceed `max_chunk` (the second exemption alongside the heading exemption stated in 3.1.1). On the code path, a block longer than `max_chunk` is always split: the pending buffer is emitted before the pieces, or recorded as a discard when it is shorter than `min_chunk`. A buffer shorter than `min_chunk` is also recorded as a discard when the next block does not fit with it. The merged short tail and the overlap prefix can still take a code chunk past `max_chunk`. A chunk that ends up shorter than `min_chunk` is treated as noise — dropped by the English path, including sentence-derived chunks after merging on the stripped length, and by the heading path, retained by the Japanese merge (see the Japanese oversized-sentence rule below). In the Japanese merge, retention holds only when at least one chunk already exists: when no chunk exists yet, the final-buffer item is recorded as a discard. The `min_chunk` discard is measured on the **post-filter (stopword-stripped) string length** — the same basis the code uses — even though the stored `content` keeps every word. On the code path the discarded characters are the dropped items themselves, the sum of the dropped item lengths, not a length net of inserted separators. `chunk_overlap` prepends that many trailing characters of the previous chunk to the next (zero disables it); it applies to the code merge, the English paragraph merge and the Japanese merge, not between pieces of the English sentence split. `en_stopwords` is used only for that English-path discard measurement; `ja_stop_pos` (Sudachi part-of-speech categories) filters the Japanese `normalized_content` and is not used for the discard decision. Neither removes anything from the stored `content`; see [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md).

### 3.1.3 Markdown Source Detection Behavior

URLs ending in `.md`, `.markdown`, or `.mdx` always use heading chunking regardless of `md_index_enable`, and there is no configuration or per-source override for this. This applies to remote URLs and to local `file://` sources alike (the suffix check ignores the scheme prefix). For other files, heuristic detection (a minimum number of heading lines in the content) is used only if `md_index_enable=true`. (Explicit in code — `scripts/rag/ingestion/chunk_splitter.py::_is_markdown_source`)

### 3.1.4 Markdown Heading Chunking Behavior

Text is split by Markdown headings (# through ######) in one pass over the whole text. Each heading-delimited section then takes exactly one of three paths:

- **Fits** (`len(section) <= md_snippet_max_chars` and at least `min_chunk` characters): the section becomes one chunk.
- **Oversized** (`len(section) > md_snippet_max_chars`): the section alone is split by the language-appropriate chunker (`_chunk_japanese` when `lang` is `"ja"`, otherwise `_chunk_english`). The fallback is decided per section, not for the document as a whole, and runs after heading splitting; the two strategies are never applied in parallel.
- **Undersized** (fits but is smaller than `min_chunk`): the section is discarded. When no other chunk is written for the source (`written == 0`), the discard is logged at `logging.WARNING` (`below_min_chunk`); when other content is written it is logged at `logging.INFO` — matching `chunk_splitter` production (`scripts/rag/ingestion/chunk_splitter.py`). This bullet describes the all-discarded case; the discard is not silent.

**Metadata:** Every chunk returned by this path is tagged with the `"text"` chunk-type marker, so no metadata field distinguishes a whole-section chunk from a fallback-split fragment. `chunking_strategy` is `"heading"` for the whole source regardless of which sections fell back.

**Japanese content:** When `lang` is `"ja"`, Markdown sections follow Japanese chunking semantics: an oversized section is segmented by `_chunk_japanese` (Sudachi morphological analysis), and a whole in-section chunk carries a `normalized_content` produced by the same Sudachi normalization. Japanese chunks routed through heading chunking therefore carry non-empty `normalized_content`, same as the Japanese text path. Non-ja Markdown chunks still emit empty `normalized_content`; FTS5 indexes `COALESCE(normalized_content, content)`, so for those chunks the original `content` is indexed directly.

**Japanese oversized-sentence rule and non-empty content.** In the Japanese text path, `_merge_ja_sentence_pairs` never emits a chunk whose original text is empty, so `{stem}-{generation_id}-0000.json` (the completeness sentinel published last) always carries real content and a `force=False` rerun is not driven into a re-chunk loop. A single Japanese sentence longer than `max_chunk` is detected before the buffer rules and segmented into pieces each within `max_chunk` by the shared `chunk_utils._split_overlong` rule, whatever the state of the running buffer; a buffered lead is emitted before those pieces so no source text is dropped. Split sub-parts surface `normalized_content = None` and COALESCE falls back to the original text. One documented exception to the `max_chunk` bound remains: a final sentence shorter than `min_chunk` is merged into the last chunk instead of being dropped, so that merged chunk can exceed `max_chunk` (the same rule as `merge_text_items` in `scripts/rag/ingestion/chunk_utils.py`).

**Size-rule guarantees:**

| Behavior | Rule (production) | Guaranteeing test |
|---|---|---|
| Undersized section discarded, English path | discarded; `logging.WARNING` when `written == 0` (`below_min_chunk`) | `test_T_001_below_min_chunk_english_logs_warning` |
| Undersized section discarded, Markdown heading path | discarded; `logging.WARNING` when `written == 0` (`below_min_chunk`) | `test_T_002_below_min_chunk_markdown_logs_warning` |
| Discard logged when other content is written | `logging.INFO` when `written > 0` | `test_T_004_kept_and_discarded_logs_info` |
| `min_chunk` greater than `max_chunk` at construction | `PipelineValidationError` | `test_min_chunk_greater_than_max_chunk_raises_at_construction` |

### 3.2 Splitting Strategies

| Content Type | Strategy |
|---|---|
| Japanese text | Morphological analysis via Sudachi SplitMode.C; pair of `(original sentence, space-joined normalized form)` |
| English text | Sentence boundary splitting via regex (`(?<=[.!?])\s+`); short paragraphs are joined, and chunks smaller than `min_chunk` after stopword removal are discarded |
| `.md`/`.markdown`/`.mdx` URLs | Heading boundary splitting (`#` through `######`); always applied regardless of `md_index_enable` |
| Non-.md content with ≥2 heading lines | Heading boundary splitting; applied only if `md_index_enable=true` |
| Code blocks | Empty line splitting (language independent); excluded from stopword removal or morphological analysis |

- Japanese chunks: `content` = original text, `normalized_content` = normalized form via Sudachi
- English chunks: `content` = the original crawled text region (every word retained, including stopwords); `normalized_content` = `null` (Shape B: stopword filtering is dropped, so English behaves like code/markdown under ADR-009 INV-04)
- Code chunks: `content` = original code, `normalized_content` = `null`. FTS5 indexes the original `content` via `COALESCE(normalized_content, content)`
- `chunk_type`: `"text"` or `"code"`
- `chunking_strategy`: `"text"` or `"heading"`

### 3.3 CLI Arguments

Run `uv run python scripts/rag/ingestion/chunk_splitter.py --help` for the current
argument list.

### 3.4 Output JSON Format

The exact output JSON shape is written by `pipeline_utils._build_chunk_payload()` and enforced by `read_chunk_json()` per the field contract in 3.4a. `source_file` holds the filename of the crawler output, including the `.json` extension.

### 3.4a Canonical Artifact-Field Contract

This is the canonical field-contract table for both artifact types in the RAG
ingestion pipeline — other `docs/rag_*.md` documents link here instead of
duplicating this table. Classification is derived directly from the validator each
field is checked against in `scripts/rag/ingestion/pipeline_utils.py`
(`read_crawl_json()` / `read_chunk_json()`); both raise `ChunkFormatError` (see
[rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md))
on a missing required key or an invalid field type.

**Missing key vs. `null` vs. empty string**: a key absent from the JSON payload is
always rejected by an exact-key-set check, regardless of classification below —
`null`/empty-string tolerance applies only once the key is present. `null` is accepted
only for `Nullable` fields; empty string is accepted only for `Conditional` fields;
`Required` fields accept neither.

#### Crawl artifacts (8 required keys) — reader: `read_crawl_json()`

See `read_crawl_json()` and its `_validate_*` helper functions in
`scripts/rag/ingestion/pipeline_utils.py` for the exact per-field
classification/validator mapping.

Crawl artifacts do not carry `normalized_content` / `chunk_index` / `source_file` /
`chunk_type` / `chunking_strategy` as input keys — `read_crawl_json()` returns a
`CrawlDocument` without these fields, and `_crawl_to_chunk_document()`
(`scripts/rag/ingestion/chunk_splitter.py`) sets placeholders: `chunking_strategy="text"`,
`normalized_content=None`, `chunk_index=0`, `source_file=""`, `chunk_type=""` (these
crawl-stage values do not exist yet).

#### Chunk artifacts (13 required keys) — reader: `read_chunk_json()`

See `read_chunk_json()` and its `_validate_*` helper functions in
`scripts/rag/ingestion/pipeline_utils.py` for the exact per-field
classification/validator mapping.

`read_chunk_json()` additionally rejects any key beyond these 13 plus the four envelope
keys. The envelope is validated, not merely accepted: `schema_version` must be `"1"` (an
unknown or future version is rejected), `artifact_type` must be `chunk` (a crawl artifact is
rejected), `created_by` must be `chunk_splitter`, and `generation_id` must be 16 lowercase hex
characters; `generation_id` is mapped onto `ChunkDocument.generation_id`.

#### Cross-Field Validation Rules

There is exactly one cross-field validation rule among the crawl/chunk artifact fields documented above. It applies only to crawl artifacts:

- **Rule**: For crawl artifacts, `content` may be an empty string only when `code_blocks` is non-empty. If both are empty, the payload is rejected with `ChunkFormatError`.
- **Rationale**: Traced to `CrawlPersister.save()`'s `.py`-file handling (`crawl_persister.py`). When processing a `.py` file, the crawler stores the source code in `code_blocks=[content]` with `content=""`, allowing the code chunker to apply. The cross-field rule permits this legitimate empty-content case while rejecting a genuinely broken/incomplete crawl result (both fields empty).
- **Chunk artifacts**: No equivalent exception — `content` is required and must be non-empty for chunk artifacts.
- **Valid example** (`.py` file): `{"content": "", "code_blocks": ["def foo(): ..."]}`
- **Invalid example**: `{"content": "", "code_blocks": []}` → rejected with `ChunkFormatError("crawl: empty 'content' requires non-empty 'code_blocks'")`

### 3.5 Error Handling

For the file-level-failure, existing-chunks and Sudachi-tokenization-error cases, see
[rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)'s
"ChunkSplitter" section. There is no try/except at the chunk level: a
`TokenizationError` propagates to the per-file catch in `_iter_file_outcomes` (used by `run_all` and `process_all`)
(`scripts/rag/ingestion/chunk_splitter.py`), aborting the **entire file**, not one chunk.

### 3.6 Logging

See [rag_05_03-logging.md](rag_05_03-logging.md) for the chunk splitter log destination, format, and levels.

### 3.7 Configuration

See [rag_05_01-configuration-reference.md, `config/chunk_splitter.toml`](rag_05_01-configuration-reference.md).

## Keywords

- chunk-splitter
- chunking-strategies
- sudachi
- markdown-heading
- crawler
- rag
