---
title: "Error Handling Reference"
area: rag
tags:
  - rag
  - configuration
related:
  - rag_00_document-guide.md
  - rag_05_01-configuration-reference.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_03_01_query_pipeline-overview.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_06_ingestion_pipeline-supporting-components.md
---

# Error Handling Reference

## Crawler

All failures that occur during a crawl are non-fatal at URL granularity. An HTTP failure is
retried with backoff before falling through to the same per-URL exception handling
that an unhandled exception or an unsupported `lang` value also hits, each of which
skips just that URL without stopping the overall crawl — see
`scripts/rag/ingestion/crawler.py` for the exact retry count/backoff formula.

Configuration errors are a different class. The crawler constructor validates that the
configuration keys it requires are present and that the values in the shared numeric
minimum set are in range before any request is issued, and raises one `ValueError` naming
every problem: the missing-key list first, then the range errors naming their key. Such a
failure aborts the crawl before it starts and is not caught by the per-URL handling above.
A key the crawler treats as optional is not reported when absent, so the missing-key part
of the error names only the keys proven to be missing.

## ChunkSplitter

| Error | Action |
|---|---|
| Sudachi tokenization error | `TokenizationError` propagates to the per-file catch in `_iter_file_outcomes()`; the entire file is aborted; `ERROR` (with traceback); continue to next file |
| Failure at file level | `ERROR` (with traceback); continue to next file |
| Existing chunks | Skip unless `--force` is specified |
| Size-rule discard (content below `min_chunk`) | Not an error; emits a per-file `WARNING` (zero chunks) or `INFO` (kept + discarded) discard summary with `discard_reason="below_min_chunk"`; continue to next file |

**Note:** A size-rule discard is an observability event, not a failure: it never aborts the file and does not change the written chunk count semantics. The record shape and trigger are documented in
[rag_05_03-logging.md](rag_05_03-logging.md).

## Chunk-Stage Exit Status

The chunk stage reports run-level success through its process exit code. `main()` drives
`ChunkSplitter.run_all()` (`scripts/rag/ingestion/chunk_splitter.py`), which returns a
`ChunkRunResult` aggregate exposing `processed`, `skipped`, and `failed` counts plus a
`failures` map of each failed source path to its `IngestionFailureReason`. `main()`
returns `1` when `failed > 0` and `0` otherwise, and `sys.exit(main())` therefore yields a
non-zero exit code whenever one or more source files fail and `0` when only legitimate
skips occurred.

This exit contract composes with the per-file continue policy in the `ChunkSplitter`
table above: a failure aborts just that file (logged `ERROR` with traceback) while the run
continues to the next file, so a single bad source never stops the rest of the batch. Each
failure maps to a fixed reason:

- Write/publish `OSError` → `STORAGE_FAILED`
- `ChunkFormatError` → `PARSE_FAILED` (except when reading the source crawl JSON, below)
- `PipelineValidationError` → `VALIDATION_FAILED`
- `TokenizationError` and any other exception → `UNEXPECTED_FAILURE`

**Known gap:** an unreadable or invalid crawl JSON does not fail the run. `_read_source_data()` catches `ChunkFormatError`, logs an `ERROR`, and the file is counted as `skipped`, so the exit code stays `0`.

## Pipeline Utils — Artifact Validation (`read_crawl_json()` / `read_chunk_json()`)

Both canonical artifact readers (`scripts/rag/ingestion/pipeline_utils.py`) raise
`ChunkFormatError` (`scripts/rag/exceptions.py`, a `RagLayerError` and `ValueError`
subclass) on any validation failure — there is no silent-default fallback path in
either reader.

| Error | Action |
|---|---|
| File read failure (`OSError`) | `ChunkFormatError` |
| JSON parse failure | `ChunkFormatError` |
| Parsed JSON is not an object | `ChunkFormatError` |
| Missing one or more required keys (exact-key-set check; separate key sets for crawl and chunk artifacts) | `ChunkFormatError` |
| Unknown key present beyond the required key set and the canonical envelope keys (`ENVELOPE_KEYS` in `scripts/rag/ingestion/pipeline_utils.py`: `schema_version`, `artifact_type`, `created_by`, `generation_id`) — both readers | `ChunkFormatError` |
| Required-classified field is missing, `null`, or the wrong type (`_validate_str`) | `ChunkFormatError` |
| Conditional-classified field has the wrong type (`_validate_str_or_empty`) | `ChunkFormatError` |
| Nullable-classified field is present but neither `str` nor `null` (`_validate_nullable_str`) | `ChunkFormatError` |
| `chunk_index` is `bool`, non-`int`, or negative (`_validate_int_non_negative`; `bool` explicitly rejected before the `int` check) | `ChunkFormatError` |
| An envelope key (`schema_version`, `artifact_type`, `created_by`, `generation_id`) is missing, not a string, or malformed (`validate_envelope`) | `ChunkFormatError` |
| `schema_version` is not the supported version | `ChunkFormatError` |
| `artifact_type` is not the reader's own type (a chunk artifact read by `read_crawl_json()` or a crawl artifact read by `read_chunk_json()`) | `ChunkFormatError` |
| A generation fails validation before activation (`validate_generation`: manifest unreadable or mismatched, missing file, hash mismatch, count mismatch, non-contiguous `chunk_index`) | `ChunkFormatError` |
| Crawl artifact only: `content` is empty and `code_blocks` is also empty (cross-field rule) | `ChunkFormatError` |

The `.error.json` sidecar a failed chunk writes carries `schema_version`, `artifact_type`, `created_by`, `failure_reason`, `detail` and `timestamp` (no `generation_id`), plus `url`, `chunk_index` (an integer) and `source_file` when the payload is readable, or an `error` note when it is not.

**Catch guidance**: Callers should catch `ChunkFormatError` specifically, not the broader `RagLayerError` base class (see Catch-site pattern below).

For the full per-field Required/Nullable/Conditional classification referenced above,
see the canonical table in
[rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md).

### ChunkFormatError Classification Guidance

#### Hierarchy position

`ChunkFormatError` is defined in `scripts/rag/exceptions.py` as a subclass of both
`RagLayerError` (the rag-layer base class) and `ValueError`. Its sibling classes under
`RagLayerError` (`PipelineValidationError`, `TokenizationError`, `RagRerankError`,
`RagExpansionError`, `RagPipelineError`) each cover a distinct condition described in
their docstrings. Raise each class only when its docstring condition applies — e.g., use
`ChunkFormatError` for a malformed chunk document. An unexecutable FTS query is not
raised as a rag-layer class: the retrieval leg catches it inside its leg and records the
failure in `SearchDiagnostics.fts_errors` (`scripts/rag/stages/search.py`).

#### Catch-site pattern

Every current caller (the chunk splitter, file routing, ingester, and chunk grouping
modules under `scripts/rag/ingestion/`) catches `ChunkFormatError` specifically rather
than `RagLayerError` or `ValueError`. New code should follow the same pattern: catch
`ChunkFormatError` specifically, not its base classes.

#### Exception hierarchy

The RAG-layer error classes, including `RagRerankError` and `RagPipelineError`, are defined in `scripts/rag/exceptions.py` and derive from `RagLayerError`; some also derive from `ValueError` or `RuntimeError`, but `RagRerankError` and `RagExpansionError` derive from `RagLayerError` only. `MqeParseError` (a `ValueError`) is defined in `scripts/rag/llm_prompts.py`.

#### Service boundary

`RagPipelineServiceError` (a `RuntimeError`) is defined in `scripts/mcp_servers/rag_pipeline/rag_pipeline_models.py`. The rag-pipeline MCP service converts every `RagLayerError` raised by the pipeline into it and keeps the original exception as `__cause__` (Explicit in code). Only the `failure` outcome is reported as an error: `degraded` and `empty` stay normal tool results. Because `RagPipelineServiceError` is not a `ValueError`, the dispatch layer re-raises it, so `_dispatch_rag_tool()` catches it and returns a tool-level result with `is_error` true instead of a transport-level failure. The reported message is generic and does not include the cause text, which can carry a host or path; transport-level handling (for example the 503 health gate) still applies to non-tool paths.

## RagIngester

| Error | Action |
|---|---|
| Embedding API failure | Retry with exponential backoff up to `embed_retry` |
| Retry limit reached (single chunk) | `WARNING`; the whole URL group fails: nothing is committed and all its chunk files move to `failed/` |
| Whitespace-only chunk content | No embed request attempted; `WARNING`; validation failure (not counted in the embedding-failure totals); the whole URL group is not committed and moves to `failed/` |
| Invalid `lang` value | `ValueError`; skip URL group; `ERROR` (with traceback) |
| Invalid `fetched_at` (incoming or stored) | `ETagManager._parse_incoming()` or `DocumentManager._stale_candidate()` raises `InvalidIncomingTimestampError` (invalid incoming `fetched_at`); `ETagManager._is_stale_update()` or `_stale_candidate()` raises `InvalidStoredTimestampError` (invalid stored `fetched_at`) — both subclass `ValueError`; the message text (`Invalid incoming timestamp: {value}` vs `Invalid stored timestamp: {value}`) distinguishes the two at the call site. Uncaught at the call site (`RagIngester.ingest_url_group()`), it propagates to the same catch-all as "Invalid `lang` value" above: skip URL group; `ERROR` (with traceback). See [rag_02_06_ingestion_pipeline-supporting-components.md section 4.9.1](rag_02_06_ingestion_pipeline-supporting-components.md#491-freshness-comparison-edge-cases-and-error-handling). |
| `sqlite3.Error` during URL group processing (caught by `_process_url_groups()`) | Skip URL group; `ERROR` (with traceback); continue with remaining groups; `check_consistency` still runs after the batch |
| `.error.json` sidecar write failure for a failed chunk (`OSError` during routing) | `WARNING`; the failure text is reported on the per-file routing result and the journal's optional field; the file still moves to `failed/`; routing continues; the process exit status is unchanged |

## RagPipeline

| Error | Action |
|---|---|
| DB open error | Raises `RagPipelineError` (does not return `""`). The `failure` outcome is recorded before the raise, so the caller sees a failure outcome rather than an empty result; at the service boundary the exception becomes `RagPipelineServiceError` and the tool result reports `is_error` true with a generic message. |
| `use_search=False` | Immediately returns `""` |
| Retrieval leg failure | Each retrieval leg catches the module-level `_LEG_ERRORS` tuple (`sqlite3.OperationalError`, `RuntimeError`, `ValueError`, `OverflowError`, `struct.error`) and degrades that leg; an exception outside that set propagates out of `SearchStage.run` — the escape families are sqlite3 error classes that are not `OperationalError` (`sqlite3.DatabaseError`, `sqlite3.InterfaceError`), `TypeError`, and rag-layer classes that mix in no builtin type. Error counters are per retrieval leg: `vector_errors` counts vector-leg failures and `fts_errors` counts FTS-leg failures only, so a failure in one leg does not count against the other. The search stage reports `failure` with reason `all search legs failed` when every attempted leg failed, and `degraded` with reason `search leg failure` when one leg failed while another succeeded; an empty result from a leg that succeeded is `success`, not degradation. Warning logs report the two counters separately. |
| Cross-encoder failure | `RerankStage.run()` catches `RagRerankError` and falls back to the RRF-ranked results (sliced and deduplicated), recording the fallback reason `rerank_exception`. Other exceptions from the stage propagate to the stage lifecycle, which records `StageResult.status="failure"` for `RuntimeError`, `sqlite3.OperationalError`, `httpx` errors, and `TimeoutError`, logs a warning, and records every stage after it as `skipped` with reason `dependency_failed:<failed stage class name>` instead of running them, so `ctx.reranked` stays empty. If `use_rerank=False`, RRF ordering and deduplication are used instead and the stage is recorded as `disabled`. |
| Startup config validation failure | `RagPipeline.__init__()` runs `RagConfigValidator().validate()`; a failing result raises `ValueError` and aborts construction. Warnings-only results are logged and allow continuation. |
| Empty or absent `sqlite_vec_so` with `use_search=True` | `RagPipeline.__init__()` aborts with a `ValueError` naming `sqlite_vec_so` before the database is opened. |

Rag-layer LLM failures convert at the stage before the lifecycle sees them: `MqeStage` records the reason `mqe_exception` when it catches `RagExpansionError`, and `RerankStage` records the reason `rerank_exception` when it catches `RagRerankError`, so the lifecycle catch tuple documented in the Cross-encoder failure row is a defensive net for escapes rather than the handler for rag-layer LLM failures.

---


## Keywords

- configuration
- exception-hierarchy
