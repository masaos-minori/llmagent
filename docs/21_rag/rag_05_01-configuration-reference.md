---
title: "Configuration Reference"
area: rag
tags:
  - rag
  - configuration
related:
  - rag_00_document-guide.md
  - rag_02_02_ingestion_pipeline-crawler.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_06_ingestion_pipeline-supporting-components.md
  - adr_02_01_002_platform-config-isolation.md
  - deployment_01_deployment.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - adr_02_06_010_rag-fallback.md
  - governance_03_issue-and-uncertainty-management.md
---


# Configuration Reference

Crawler / chunk_splitter / ingester / rag-pipeline-mcp are each independent processes, reading only their respective configuration files. There are no shared configuration files. If multiple processes require the same DB path or external service URL, they must specify them individually in their respective configuration files.

→ For details on the Process Separation Policy: [ADR-002](../10_adr/adr_02_01_002_platform-config-isolation.md) / [Process Separation Policy](../40_shared/shared_03_01_runtime_and_execution-config-and-logging.md#2a-process-separation-policy-config-isolation-policy)

The `config/*.toml` files below own the current operational values, and the corresponding config dataclasses own the key set and code defaults. Per-key inventories are intentionally not duplicated here; this reference records only ownership, semantics that are not obvious from a key name, and constraints.

## `config/crawler.toml`

Used by: `crawler.py` only.

- Keys cover the crawl output directory (`rag_src_dir`), the SQLite path used only to read ETag/Last-Modified for Conditional GET (`rag_db_path`), SQLite timeouts, request delay/retry/timeout/concurrency, the BFS bounds (`max_depth`, which visits depths `0..max_depth` inclusive, and `max_pages`), and the crawler address-policy keys (`allowed_private_hosts`, `max_body_bytes`), both of which are required keys at construction.
- `allowed_private_hosts`: explicit per-host allowlist for the crawler address policy. Default empty, so a host is accepted only when every resolver answer is a public address and the default stays fail-closed. Membership is the exact host name, not a prefix or a CIDR range. Applied by the address policy on the fetch path (`scripts/rag/ingestion/http_fetcher.py`); `RobotsCache` keeps its own default empty allowlist, so the robots path is fail-closed for a privately resolved host.
- `max_body_bytes`: maximum response body size in bytes, default `2097152` (2 MiB). The bound is enforced during the download: the body is read incrementally and the fetch is refused as soon as the running total passes the bound, and an over-cap `Content-Length` closes the response before its body is read, together with the content-type gate that accepts only `text/html` and `application/xhtml+xml`. Full policy detail: [Crawler pipeline](rag_02_02_ingestion_pipeline-crawler.md).
- `max_pages`: maximum number of pages **persisted** by the crawl for the site. The BFS persists until `max_pages` pages are written and schedules up to `2 * max_pages` URLs per `crawl_site` call (a fixed internal scheduling headroom) so that non-persisted fetches (304, empty content, unsupported language, task failures) cannot consume the operator's page budget or make the loop unbounded. A `BFS stop: scheduled=%d persisted=%d max_pages=%d` summary line is logged when the crawl stops. `skip_nofollow` excludes `rel="nofollow"` links from the BFS queue. `skip_external` excludes cross-origin links from the BFS queue and also gates cross-origin redirect hops at the fetch path, so a hop to a host outside the start host is refused when the flag is on.
- `respect_robots`: opts into a per-host robots.txt policy. When enabled, `robots.txt` is fetched per host via `ensure_host()` (one fetch per host, lazily before that host's first page request) and each outcome maps to a policy decision: `200` parses; `404` and other 4xx except `401`/`403` allow all; `401`, `403`, 5xx, a body that cannot be parsed, and network errors disallow all (fail-closed); disallowed URLs (including the start URL) are refused at fetch time with a distinct log. Its recorded decision is that it stays opt-in `false`: no `robots.txt` request is issued and crawling behavior is unchanged when the flag is off, so enabling it is an operator choice rather than a default. Full policy detail: [Crawler pipeline](rag_02_02_ingestion_pipeline-crawler.md).
- `target_urls` is a list of `[url, lang]` pairs, used when `--url` is not specified.
- `min_chunk` is present here as well as in `chunk_splitter.toml`; chunks smaller than it are discarded as noise.
- Numeric minimums are owned by `scripts/shared/config_validator.py` and executed by the crawler constructor at the parse point: integers must be at least 1, except `sqlite_busy_timeout_ms` and `max_depth`, which may be 0. A negative `max_depth` is therefore rejected at construction with one `ValueError` naming the key, before any request is issued; `max_depth` must also be present, so a crawler config that omits it raises `ValueError` naming the key. Error detail: [rag_05_04-error-handling-reference.md, "Crawler"](rag_05_04-error-handling-reference.md).

## `config/chunk_splitter.toml`

Used by: `chunk_splitter.py` only.

- Keys cover the chunk input/output base directory, chunk size bounds (`min_chunk`, `max_chunk`), and `chunk_overlap` (characters carried from the previous chunk; zero disables overlap).
- `md_index_enable` enables heading splitting for non-`.md` content with two or more heading lines; `.md`/`.markdown`/`.mdx` URLs always use heading splits. `md_snippet_max_chars` is the per-section limit above which a section falls back to text splitting. A heading section within `md_snippet_max_chars` is written as one chunk even when it is longer than `max_chunk`, so `max_chunk` is not a ceiling on the heading path.
- The four chunk-size keys are validated as a unit in `ChunkSplitter.__init__` (`scripts/rag/ingestion/chunk_splitter.py`); a violation raises `PipelineValidationError` at construction. Enforced relations: `min_chunk >= 0`; `min_chunk <= max_chunk`; `chunk_overlap >= 0` and `chunk_overlap < max_chunk`; and, when `md_index_enable` is true, `min_chunk <= md_snippet_max_chars <= max_chunk`; that relation is checked only when the flag is true, which is why the shipped 600-versus-500 pair constructs cleanly with the flag off. The values themselves remain an unvalidated heuristic (NC-034) with no measured rationale; only the relations between them are enforced.
- `en_stopwords` and `ja_stop_pos` are the stopwords excluded from FTS5 indexing and chunking; `ja_stop_pos` is a list of Japanese Sudachi part-of-speech names (not English labels).

## `config/ingester.toml`

Used by: `ingester.py` only.

- Keys cover the chunk input directory (`{rag_src_dir}/chunk/*.json`), the SQLite path (`rag_db_path`), the `sqlite-vec` shared library (`sqlite_vec_so`), SQLite timeouts, the embedding endpoint (`embed_url`), embedding retry (exponential backoff), and the embedding thread count (`embed_workers`); `embed_retry` and `embed_workers` are ingestion-dict keys with no query-side DTO field. `embed_workers` is read once, by the parallel-execution owner (`ChunkFactory`); the value 8 was approved on 2026-12-21 from the live benchmark against the configured endpoint (200 seeded chunks: 8.42 s, 5.53 s and 3.90 s wall time at worker counts 1, 4 and 8, zero embedding failures; record `/tmp/opencode/embed_workers_benchmark_record.json`) — the fastest measured count with no failures, inside the benchmark's 8-count host-load cap — and the code fallback is aligned to the same value.
- The capacity keys this file declares are consumed by the ingester entry point itself: `scripts/rag/ingestion/ingester.py` reads them from this file, samples `rag.sqlite` once at startup, and refuses the batch write at the entry while the recorded level is critical (`ingest_all`). The pairs are interim values; the revision trigger is to revise them against measured corpus growth when the ingest completes. The copies in the crawler and read-side configs still exist for validation and carry no tracker wiring of their own.
- The RAG-side embedding dimension is not a config key: it is the code-level constant from `get_embedding_dims()` (`scripts/shared/vector_validation.py`) and must match the actual deployed embedding model. The Memory-side dimension is a configuration key (`memory_embed_dim`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`), and the startup check compares the two. For model provisioning see [deployment_01_deployment.md section 1.4](../90_deployment/deployment_01_deployment.md#14-obtaining-llm-models); concrete model names are operator choices recorded in each LLM service configuration.

**Note:** `strict_artifact_validation` is not a setting (`RagIngester.__init__` does not read it, and artifact validation function calls do not specify `strict`). Rejection of chunks with missing required fields is always enabled via Python defaults in the artifact validation function.

## `config/rag_pipeline_mcp_server.toml`

Used by: `rag-pipeline-mcp` only (the rag-pipeline MCP server process). Loaded via `RagPipelineConfig.from_dict()` in `mcp_servers/rag_pipeline/rag_pipeline_models.py`. Does NOT use `agent.toml` (as stated in the header comment).

- Keys cover the SQLite path and `sqlite-vec` library, the SQLite connection timeouts (`sqlite_timeout`, `sqlite_busy_timeout_ms`), the LLM and embedding endpoints, the stage switches (`use_mqe`, `use_rrf`, `use_rerank`, `use_refiner`), search sizing (`top_k_search`, `top_k_rerank`, `rag_top_k`, `rag_min_score`, `max_chunks_per_doc`), `rrf_k` (rag-layer default 60, owned by `_DEFAULTS_FOR_ALL` in `rag/config_resolution.py`), `mqe_n_queries`, refiner limits, and the MQE/rerank prompt templates (placeholders `{n_queries}`, `{query}` and `{query}`, `{items_text}`).
- `auth_token` is the inbound Bearer token required by the rag-pipeline MCP server itself; it is an `${ENV:...}` reference and must match the Agent's `[mcp_servers.rag_pipeline].auth_token` in `config/agent.toml`.

**Single configuration object:** the server builds one immutable `RagPipelineConfig` at startup, and the security posture, the pipeline and the posture fingerprint all read that same object; nothing changes it afterwards, so the effective runtime values equal the validated file values.

**Validation at startup:** the stage switches (`use_mqe`, `use_rrf`, `use_rerank`, `use_refiner`) accept only TOML booleans, so a string, an integer or a null fails startup with the key name. `embed_retry`, `embed_workers`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `max_chunks_per_doc`, `mqe_n_queries`, `rrf_k` and `sqlite_timeout` must be integers of at least 1 — `embed_retry` and `embed_workers` are validated when present although `RagPipelineConfig` does not carry them — `sqlite_busy_timeout_ms` an integer of at least 0, and `rag_min_score` a finite number that is not negative.

**Precedence rule:** When a key exists in `config/rag_pipeline_mcp_server.toml`, its value overrides the corresponding code default in `RagPipelineConfig`; code defaults apply only when a key is absent from the `.toml` file. The rag-layer resolver's connection values come from the db-layer constants `DEFAULT_SQLITE_TIMEOUT` and `DEFAULT_SQLITE_BUSY_TIMEOUT_MS` in `scripts/db/config.py` rather than restated numbers, and `sqlite_vec_so` is required (non-empty) when `use_search=True`.

`rag_pipeline_mcp_server.toml` is completely independent of `agent.toml`, and both files can have different values for same-named keys like `use_mqe`. Its header comment states the purpose: to override module-level caches for `agent_rag`, `rag_llm`, and `sqlite_helper`, and run the RAG pipeline independently from the main agent process.

## Hardcoded Values

The following values are **hardcoded** and cannot be changed via
`config/rag_pipeline_mcp_server.toml`; modifying them requires a source code change.
`host`/`port` are not configuration keys because `RagPipelineConfig` does not load them.

| Value | Source File |
|---|---|
| `http_host` | `MCPServer` base class (`server.py`) |
| `http_port` | `rag_pipeline_server.py` |
| `http_timeout` | `rag_pipeline_service.py` |

`http_timeout` is the HTTP client timeout of the MCP server itself and is not loaded from configuration or `RagPipelineConfig`. The in-process RAG query-path calls (`RagLLM._call_llm`, `get_embedding` in `scripts/rag/llm_client.py`) pass `timeout=client.timeout` explicitly at each POST, inheriting the injected `httpx.AsyncClient`'s configured timeout (120.0s in both production client paths: the agent's `llm.http_timeout`, and the rag_pipeline server's process-level client).

> **Warning:** Hardcoded values listed above cannot be changed by editing
> `config/rag_pipeline_mcp_server.toml`. Any modification must be made in the
> corresponding source file.

## `config/agent.toml`

Used by: Agent process only. Loaded via `ConfigLoader().load_all()` to build `AgentConfig`.

`config/agent.toml` has no RAG section. The embedding endpoint is owned by the Memory section (`memory_embed_url`); see [agent_08_03_configuration-tools-memory.md](../23_agent/agent_08_03_configuration-tools-memory.md). The refiner is configured in `config/rag_pipeline_mcp_server.toml`; refiner keys in `config/agent.toml` are rejected at startup. The Agent-side configuration does not carry the search-stage parameters (`use_search`, `use_mqe`, `use_rrf`, `use_rerank`, `top_k_search`, `top_k_rerank`, `rag_top_k`, `rag_min_score`, `max_chunks_per_doc`. Those are owned by `config/rag_pipeline_mcp_server.toml` (see the `config/rag_pipeline_mcp_server.toml` section above).

- The Agent process reads `memory.memory_embed_url` (memory embedding client and the `embed-llm` health check).
- RAG has no remote-delegation keys: a configuration file that carries `rag_query_service_url`, `rag_auth_token`, `rag_pipeline_service_url`, or `rag_identity_mismatch_policy` is rejected when it is loaded.

(Explicit in code — `scripts/agent/config_builders.py`)

---


## Keywords

- configuration
