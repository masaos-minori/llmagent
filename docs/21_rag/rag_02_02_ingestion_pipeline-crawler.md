---
title: "WebCrawler Detail"
area: rag
tags:
  - web-crawler
  - bfs-crawl
  - conditional-get
  - local-file-ingestion
  - crawler
  - rag
related:
  - rag_00_document-guide.md
  - rag_01_system_overview.md
  - rag_02_01_ingestion_pipeline-overview.md
  - rag_02_03_ingestion_pipeline-chunksplitter.md
  - rag_02_04_ingestion_pipeline-ingester.md
  - rag_02_07_ingestion_pipeline-utils.md
  - rag_05_01-configuration-reference.md
  - rag_04_dto-models-types.md
  - rag_05_03-logging.md
  - rag_05_04-error-handling-reference.md
---


# RAG Ingestion Pipeline

- System Overview → [rag_01_system_overview.md](rag_01_system_overview.md)
- Configuration → [rag_05_01-configuration-reference.md](rag_05_01-configuration-reference.md)


## 2. WebCrawler (`scripts/rag/ingestion/crawler.py`)

### 2.1 Class Overview

`WebCrawler` performs a BFS crawl from a starting URL within the same origin visiting depths `0..max_depth` inclusive and saves each page as a JSON file in `rag-src/`. It supports Conditional GET (ETag/Last-Modified), local files, and automatic language detection by CJK ratio per page (`--lang auto`). Concurrency is bounded by an `asyncio.Semaphore`. The crawl output payload shape is defined by `CrawlJsonPayload` in `scripts/rag/ingestion/pipeline_utils.py`.

### 2.1.1 Configuration Parameters

`max_depth` bounds the crawl's BFS traversal depth to prevent unbounded growth
in processing time, storage, and external-site load. The single owner of the bound is
`scripts/rag/ingestion/link_discovery.py`: `LinkDiscovery` states the rule inclusively,
a depth at or below `max_depth` is within the bound and one above it is not, so the
crawl visits depths `0..max_depth` and the BFS paths ask it for the decision.
`max_pages` bounds the
number of pages **persisted** by the crawl for the site: the BFS persists until
`max_pages` pages are written to `rag-src/` and then stops. Because 304 /
empty-content / language-rejected / failed fetches do not persist, the BFS
schedules up to `2 * max_pages` URLs per `crawl_site` call (fixed internal
scheduling headroom). A not-modified page below `max_depth` costs one extra
request for link discovery, and that request consumes scheduling headroom only,
never the persisted budget. The BFS logs a `BFS stop: scheduled=%d persisted=%d
max_pages=%d` summary line when the crawl stops (at `INFO`, on a logger with no handler, so it is not emitted: see the known gap in [rag_05_03-logging.md](rag_05_03-logging.md#implementation-notes)). See
[Configuration Reference, `config/crawler.toml`](rag_05_01-configuration-reference.md)
for the current operational values. No historical rationale for the
specific limit values is recorded in this repository; `config/crawler.toml`'s
own inline comment states these are unvalidated heuristics.
`skip_nofollow` controls whether nofollow-marked links are excluded from
the BFS queue.

`respect_robots` opts into a per-host robots.txt policy. When enabled, the
start host's `robots.txt` is fetched eagerly before the crawl begins, and for
every other host `RobotsCache.ensure_host()` fetches it lazily once per host
(before that host's first page request; the fetch is idempotent per host).
Fetch outcomes map to policy decisions: `200` parses the body; `404` and other
4xx except 401/403 allow all; `401`, `403`, 5xx, a body that cannot be parsed,
and network errors (timeouts included) disallow all, each logged with its failure
class. Before requesting
any URL, the orchestrator ensures the host's rules and skips a disallowed URL
(the start URL included) with a distinct log; `LinkDiscovery` additionally
skips any URL whose path is `Disallow`ned for the crawler user agent at
enqueue time as a pre-filter. It defaults to disabled, so no `robots.txt`
request is issued and crawling behavior is unchanged when the flag is off. See
[Configuration Reference, `config/crawler.toml`](rag_05_01-configuration-reference.md).

### 2.1.2 Configuration Validation At Construction

The crawler constructor validates that the configuration keys it requires are present in
the loaded configuration and that the values in the shared numeric minimum set are in
range, including `max_depth`, whose minimum of 0 is owned by
`scripts/shared/config_validator.py` and executed by the constructor at the parse point.
It raises one `ValueError` naming every problem, the missing-key list first and the range
errors after, before the crawl starts. A key the crawler treats as optional is not reported when absent. See
[rag_05_04-error-handling-reference.md, "Crawler"](rag_05_04-error-handling-reference.md).

### 2.1.3 `crawl_file` Behavior

`crawl_file(path, lang)` reads a local file and writes the crawl JSON to `rag-src/`. Unlike web URLs, no HTTP round-trips occur. Python files (.py) are stored as code blocks and subject to code-specific chunking. Other file types store their content directly in the `content` field.

`crawl_file` accepts `en`, `ja`, and `auto`. For `lang == "auto"`, the language is resolved by CJK-ratio detection on the file content, matching the resolution used for crawled web pages (see Language Detection below). An unsupported value other than `en`, `ja`, and `auto` is rejected (a warning is logged and nothing is written).

### 2.2 Detailed Behavior

- **Text Extraction:** Body text via `crawler_utils.extract_text()`; code blocks from BeautifulSoup4 `<pre>` elements.
- **Language Detection:** If the CJK ratio (Hiragana + Katakana + CJK Unified Ideographs) is at or above the threshold → `ja`; otherwise `en`. Pages shorter than the minimum detection length use the hint language. `--lang auto` always performs automatic detection, with `en` as fallback.
- **Idempotency:** A `visited` set prevents duplicate fetching of the same URL within a single execution.
- **Conditional GET:** Reads `documents.etag` / `documents.last_modified` from SQLite and sends `If-None-Match` / `If-Modified-Since`. A 304 response is neither extracted nor persisted. When the page's depth is below `max_depth`, the page is fetched once more without validators so that its links are still discovered, which costs one extra request per unchanged page; at the depth limit no second request is made. A failed fetch is logged separately and discovers nothing. The lookup uses the SQLite connection the crawl session holds, and sends no conditional headers when the session has no open connection.
- **Robots.txt Policy:** Opt-in via `respect_robots`. When enabled, `robots.txt` is fetched once per host — eagerly for the start host and lazily via `ensure_host()` before any other host's first page request — and a disallowed URL is refused at fetch time, before any request for it, with a distinct log; enqueue-time filtering remains as a pre-filter. For a redirect hop whose host is not the start host, the hop host's parser is loaded through `ensure_host()` before `is_allowed()` is consulted for the hop URL, so a `robots denied` decision comes from a loaded parser rather than an empty cache. A `robots.txt` fetch that returns 401/403 or 5xx, or fails with a network error, disallows the entire host (fail-closed), so an unresponsive start host blocks its whole subtree; `404` and other 4xx except 401/403 allow all. A `200` body that cannot be parsed (`ValueError`) also disallows the entire host, matching the unresponsive-host policy. The `robots.txt` request is not followed by automatic redirects: each hop is judged by the address policy before it is requested, and a chain longer than the hop cap (`MAX_REDIRECT_HOPS` in `crawler_utils.py`, the single cap shared with the page loop) disallows the host. The configured `allowed_private_hosts` allowlist is applied by the address policy on the fetch path; `RobotsCache` keeps its default empty allowlist, so the robots path stays fail-closed for a privately resolved host.
- **Address Policy At The Request Boundary:** The address policy in `crawler_utils.resolve_and_classify()` runs before every request, for the initial URL and for every redirect hop including a same-host hop. A host is accepted only when it is listed in `allowed_private_hosts` or every resolver answer is a public address; a refused host is never contacted. The connection is pinned to the address that was judged, while the original host name is preserved as the `Host` header and as the TLS server name, so a later resolver answer cannot move the connection (the rebinding guard). Environment proxies are not used on the pinned path, because a proxy resolves names itself and would defeat pinning. A response is accepted only when its content type is `text/html` or `application/xhtml+xml` and its body is within `max_body_bytes` (a required key; shipped value `2097152`); both gates run before any parse call. Both page requests and `robots.txt` requests carry the recorded crawler User-Agent `Mozilla/5.0 (compatible; RAG-bot/1.0; +local)`, the value `CRAWLER_USER_AGENT` in `crawler_utils` that `CRAWLER_REQUEST_HEADERS` sends on both paths, and the request rate is the host-level `crawl_delay` semantics unchanged by this policy. The `Accept-Language` entry of that mapping is a request-side preference, separate from language detection, which acts on the fetched content.
- **Redirect Handling:** Automatic redirect following is off (`httpx.AsyncClient` is built with `follow_redirects=False`); `fetch_html` follows redirects hop by hop through the single decision point (`_hop_policy`). While `skip_external` is on, the origin rule allows only the start host (plus a single http-to-https upgrade), so a cross-origin hop is refused. When the flag is off, the address policy alone decides each hop. Each refusal reason names the rule it enforces: `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, `robots denied`, and `self-redirect refused` for a hop whose resolved target equals the current URL. A refused hop is logged distinctly, issues no request to the refused target, persists nothing, and enqueues nothing. An accepted page is persisted under its final URL and marked visited; the queue URL keeps its pre-fetch lookup and each accepted hop re-looks up the hop target's own validators before its request, so on the next run a redirected page is requested conditionally under its final URL. Each hop is judged by the address policy above and requested on the pinned connection, so a rebinding response cannot point the connection at a private address.

#### Local File Injection

##### Generating Freshness Data (Note on Responsibility Boundaries)

`crawl_file()` only calculates the mtime (ISO string) and SHA-256 hash of the file content and stores them in the `last_modified` and `etag` fields of the crawl payload; it does not perform any skip/decision logic. The JSON payload is always output unconditionally. Stored file URLs are produced by the shared builder in `rag/utils.py`, which resolves the path and applies the single `file://` prefix. Dispatch uses the shared predicate plus the shared extractor: the path is percent-decoded, the URL authority must be empty or `localhost`, otherwise the target is refused.

Decisions on whether to skip or re-ingest are made by `DocumentManager` (`handle_existing_document()`, `scripts/rag/ingestion/document_manager.py`), NOT by `WebCrawler`.

| Condition | Decision (`DocumentManager` performs) |
|---|---|
| `etag` (SHA-256) is identical | Skip — Content has not changed |
| `etag` is different | Automatic re-ingestion (deletes old record and re-embeds) |
| No `etag` in DB | Re-ingestion (conservative decision) |

For local files, the `etag` column contains the hex digest of the SHA-256. Since `file://` URLs do not have HTTP ETags, collisions do not occur. Using `--force` bypasses the hash check and always triggers re-ingestion. For the operator-facing procedure, see [rag_05_06-local-file-re-ingestion.md](rag_05_06-local-file-re-ingestion.md).

This separation exists for two reasons: (1) **separation of concerns** — `crawl_file()` / `CrawlPersister.save()` handles I/O and metadata calculation (mtime, SHA-256), while `DocumentManager` handles business-logic decisions based on those values; (2) **testability** — each concern can be tested independently (calculation logic without a database, decision logic without file I/O), and the freshness-decision policy can evolve (e.g. changing the skip/re-ingest rule) without touching crawl-time file reading.

#### Comparison: Web vs. Local Injection

| Aspect | Web (HTTP) | Local Files (`file://`) |
|---|---|---|
| Freshness Basis | ETag / Last-Modified Header | File mtime / SHA-256 |
| Skipping Mechanism | 304 Not Modified | Comparison of saved mtime or hash |
| Forced Re-indexing | `--force` flag | `--force` flag |

### 2.3 CLI Arguments

Run `uv run python scripts/rag/ingestion/crawler.py --help` for the current argument
list.

### 2.4 Output JSON Format

`read_crawl_json()` (`scripts/rag/ingestion/pipeline_utils.py`) is the canonical
reader for crawl-stage JSON artifacts. A crawl artifact requires exactly its
defined key set — a missing key or an invalid field type raises
`ChunkFormatError` (see [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)).
For the full Required/Nullable/Conditional classification of these fields, see the
canonical crawl/chunk artifact-field contract table in
[rag_02_03_ingestion_pipeline-chunksplitter.md](rag_02_03_ingestion_pipeline-chunksplitter.md).
See also [rag_04_dto-models-types.md](rag_04_dto-models-types.md) for
the `CrawlDocument` DTO this reader returns.

### 2.5 Error Handling

See [rag_05_04-error-handling-reference.md](rag_05_04-error-handling-reference.md)'s
"Crawler" section for HTTP-failure retry, per-URL exception, and language-mismatch
handling. (The short-text hint-language fallback is covered in section 2.2's
"Language Detection" bullet, not an error case.)

### 2.6 Logging

See [rag_05_03-logging.md](rag_05_03-logging.md) for details.

### 2.7 Configuration (`config/crawler.toml`)

See [rag_05_01-configuration-reference.md, `config/crawler.toml`](rag_05_01-configuration-reference.md).


## Keywords

- web-crawler
- bfs-crawl
- conditional-get
- local-file-ingestion
- crawler
- rag
