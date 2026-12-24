---
title: "Ingestion Pipeline Overview and Execution"
area: rag
tags:
  - ingestion-pipeline
  - execution-guide
  - crawler
  - chunk-splitter
  - ingester
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_05_01-configuration-reference.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)

---

## 1. Execution Guide

The ingestion pipeline runs as three separate scripts (crawl, chunk split, embed and store) that hand off through files. For the commands, prerequisites, and `--force` semantics, see [rag_05_02-execution-guide.md](rag_05_02-execution-guide.md); for the current argument list, run each script with `--help`.

### File Lifecycle

| Path | Created By | Content | Deletion Policy |
|---|---|---|---|
| `{rag_src_dir}/{timestamp}-{slug}-{hash8}.json` | crawler.py | URL, Title, Language, Content, Code Blocks | Not deleted by the pipeline code; no automated retention or cleanup |
| `{rag_src_dir}/chunk/{stem}-{generation_id}-{idx:04d}.json` | chunk_splitter.py | Chunk information, Strategy | One generation per source document: a manifest `chunk/{stem}-{generation_id}.manifest` (generation id, expected count, file names, SHA-256 hashes) and an active-generation pointer `chunk/{stem}.active` (the active generation id) sit next to the chunk files, and only the active generation is ingested. The lifecycle is write, manifest, validate, activate by renaming the pointer, then remove the previous generation. Moved out of `chunk/` after ingestion: to `registered/` on success, to `failed/` on failure (a `.error.json` file naming the failure reason is written for every failed chunk; keys taken from the payload, such as `url` and `chunk_index`, appear only when the payload is readable) |
| `{rag_src_dir}/registered/{stem}-{generation_id}-{idx:04d}.json` | ingester.py | Chunk → Registered | No automated retention or cleanup; files accumulate until removed manually |
| `{rag_src_dir}/journal.jsonl` | `file_routing.py` during `ingester.py` runs | One line per routing move attempt | Never deleted by the pipeline code; no automated retention; manual truncation or archiving is safe only when `chunk/` holds no file an earlier run reported as moved, normally after a run that left `chunk/` empty |

Crawl JSON files are never deleted. A later `chunk_splitter.py` run without `--force` skips a source whose active generation is complete, with each chunk file in `chunk/` or, after ingestion, in `registered/`. Use `--force` to regenerate chunks. See [rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md) for the full rule.

Chunk files are grouped per URL and per crawl generation (payload `fetched_at`), processed oldest first, so files from distinct generations of one URL never compete in one group.

> **Retention:** No retention or cleanup setting exists for `rag-src/registered/`. See "Retention of `registered/`" in [rag_01_system_overview.md](rag_01_system_overview.md).
>
> **Artifact format:** Crawl and chunk artifacts are JSON written and read with `orjson`. The required keys and their Required/Nullable/Conditional classification are owned by the canonical field-contract table in [rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md).

`rag_src_dir` is set in the ingestion config files (see [Configuration Reference](rag_05_01-configuration-reference.md)).


## Keywords

- ingestion-pipeline
- execution-guide
- crawler
- chunk-splitter
- ingester
- rag
