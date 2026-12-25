---
title: "MCP Server Catalog: mdq-mcp"
area: mcp
tags:
  - mcp
  - server-catalog
  - mdq
related:
  - mcp_00_document-guide.md
  - mcp_04_01_web-search-file-read-github.md
  - mcp_04_02_file-write-file-delete-shell.md
  - mcp_04_03_rag-pipeline-and-cicd.md
  - mcp_04_05_git.md
  - security_02_high-risk-tool-common-policy.md
  - mcp_06_04_verification-methods.md
  - mcp_03_06_tool-runtime-availability-metadata.md
---

# MCP Server Catalog: mdq-mcp

Tool membership and risk tiers: [mcp_01_tool_ownership_matrix.md](mcp_01_tool_ownership_matrix.md). Health response semantics common to all servers: [mcp_02_02](mcp_02_02_startup-modes-and-health.md). Cross-cutting policy: [security_02_high-risk-tool-common-policy.md](../91_security/security_02_high-risk-tool-common-policy.md) (Layered protection model). Agent-side approval confirms user intent only; it is not a bypass for any check below.

## mdq-mcp

**Purpose:** Indexing Markdown documentation and context compression. For production RAG search, use `rag-pipeline-mcp`. All tools are production.
**Startup Mode:** `subprocess` (HTTP)
**Configuration:** `config/mdq_mcp_server.toml` (`allowed_dirs`, `db_path`, glob filters, size and result limits, `search_timeout_sec`, grep and outline limits)
**Scope:** FTS5 (BM25) structural Markdown search only. mdq-mcp has no hybrid or semantic search and no embedding-related configuration; the `mode` parameter of `search_docs` accepts `bm25` only.

**Authentication:** every endpoint requires the Bearer token (`auth_token` in `config/mdq_mcp_server.toml`, the `MCP_MDQ_AUTH_TOKEN` variable); the server refuses to start with an empty value. `allowed_dirs` path authorization applies after authentication (see `mcp_05_05_mdq-enforcement-and-lockdown.md`).

**Enforced limits:**

- `include_globs` / `exclude_globs` apply to all four indexing scans.
- `max_file_bytes`: a larger file is skipped with a warning and is not indexed. The gate measures bytes on disk before the file is read; the decoded-character count of a file is a separate measure reported by the per-file outcome record and never gates indexing, so a multi-byte file can exceed the byte gate while reading shorter in characters. (Compatibility: this key was renamed from `max_file_chars`; a deployed configuration still using the old key fails startup validation, so the configuration file and the code must be updated in the same change.)
- `max_chunk_chars`: content is truncated before `content_hash` is calculated. The hash of the section before truncation is kept as `section_content_hash`, and the truncation flag and the original character count are recorded beside the stored character count, so a truncated section stays distinguishable. Each hash covers a different input: `documents.source_content_hash` covers the bytes read from the file, `documents.path_mtime_fingerprint` covers the path and mtime identity input, `chunks.section_content_hash` covers the section before truncation, and `chunks.content_hash` covers the stored content. No column named `content_hash` holds a hash of anything other than content.
- `max_snippet_chars` truncates search snippets.
- `search_timeout_sec`: a timed-out `search_docs` call stops its worker through the progress-handler stop event and waits for it inside the bounded drain interval (`DRAIN_INTERVAL_SEC`, module constant); the call is reported with the code `timeout` and the worker's connection is closed by the worker before the caller returns. A worker that does not stop inside the drain interval is left to release its own connection, and the connection an interrupted search holds is never reused by another search. See `mcp_05_05_mdq-enforcement-and-lockdown.md` for the enforcement boundary.

- `search_timeout_sec` also bounds `grep_docs`: the matching runs in a forked worker process that is killed at the deadline, so the call is reported with the code `timeout` and other requests are served during the match. Active workers are capped at the per-server concurrency convention (`DEFAULT_PER_SERVER_CONCURRENCY`). Proven by `tests/mcp_servers/mdq/test_mdq_grep_timeout.py`.

**Stored data:** `chunks.tags_json` holds the YAML frontmatter `tags:` values (list or comma-separated) and is the data `search_docs` `tag_filter` matches against. `token_count` is an approximation (`max(1, len(content) // 4)`, so an empty or very short section still reports at least 1), not an accurate tokenizer.

**Operations:**

- `/health` returns more fields than the basic response (refer to [mcp_06 Health probes](mcp_06_04_verification-methods.md#health-probes)).
- Readiness guarantee: readiness for the corpus means the stored `chunks_fts` definition and the three `chunks` trigger definitions match the canonical statements in `scripts/shared/mdq_schema.py`, the functional synchronization probe passes against the live index, and the FTS index is not empty over the rows it should cover. Matching by name is not readiness: a plain table named `chunks_fts`, a different tokenizer, a different column order or column count, and a trigger body that does not write to the index are each refused, and an FTS index with no rows while documents or chunks exist reports `rebuild_in_progress` instead of ready. Proven by `tests/mcp_servers/mdq/test_mdq_fts_schema.py` (`test_plain_table_named_chunks_fts_is_refused`, `test_noop_trigger_body_is_refused`) and `tests/mcp_servers/mdq/test_mdq_fts_trigger_sync.py` (`test_every_probe_fails_when_every_body_is_noop`).
- The `details` map carries `mdq_schema_id`, the shape identity of that single canonical source: whitespace, comments, and line breaks do not change it, while an added column or a changed trigger body does. The same value is the `mdq_schema` component of the execution snapshot (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`), so two processes report the same identity only when they run the same shape. Proven by `tests/mcp_servers/mdq/test_mdq_schema_identity.py` (`test_formatting_variant_keeps_the_identity`, `test_shape_change_changes_the_identity`).
- The `details` entry `readiness_condition` names the condition the probe observed, and each condition name reports through the existing closed capability vocabulary; the condition names are neither capability states nor reason codes, and both closed sets are unchanged. The mapping is recorded in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` (`scripts/mcp_servers/mdq/health_check.py`).
- Logs: `<log_dir>/mdq-mcp.log`. Audit: Layer1 `tool_exec`, Layer2 `mcp_tool_exec` (one shared audit record per dispatched tool call, appended through the audit client, which stamps `service` as `mdq` for this server and writes to the single audit store), Layer3 none. There is no dedicated audit log file.
- Transaction ownership: one caller owns the connection and the transaction for a file operation. The indexing entry points (`index_paths`, `refresh_index`) open the connection, start it with `BEGIN IMMEDIATE`, and commit; `scripts/mcp_servers/mdq/index_write.py` and the delete helper in `scripts/mcp_servers/mdq/indexer.py` execute statements only and never commit. A failure inside the operation rolls the whole transaction back, so no partial rows remain, and the per-file outcome reports `failed` with reason code `write_failure` rather than a partial success. Proven by `tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py`.
- The `index_state` row for a file is written in the same transaction as its document and chunk rows, so the state and the rows it describes move together: a rolled-back operation leaves no state row, and a forced run records state for each file it indexes. Proven by `tests/mcp_servers/mdq/test_mdq_index_state_consistency.py` (`test_forced_then_incremental_reports_no_change`).
- Retry class: `index_paths` and `refresh_index` declare `retry_policy = never`, temporarily. The reason is that no operation-specific reconciliation exists yet, so a retried call could re-run a write over the state the first call left; the classification is reconsidered only after operation-specific reconciliation is proven. The two tools are therefore absent from the `RETRYABLE_TOOLS` reference data (`scripts/shared/tool_constants.py`), and the storeless dispatch path refuses them with `dedup_store_error` per the fail-closed rule (`mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`). Proven by `tests/shared/test_tool_constants.py` (`test_mdq_write_tools_are_explicitly_non_retryable`) and `tests/mcp_servers/test_mcp_dispatch.py` (`test_store_failure_refuses_index_paths`, `test_store_failure_refuses_refresh_index`).

### Indexing outcomes and counters

Every file an indexing or refresh scan reaches produces one per-file outcome record: the root-relative POSIX path (never an absolute path), a status from the closed set `indexed`, `skipped_unchanged`, `skipped_size_limit`, `skipped_no_content`, `failed`, an optional reason code from the closed set `unchanged`, `size_limit`, `no_content`, `file_disappeared`, `write_failure`, `invalid_frontmatter`, and — when the parser recorded one — warning codes with a warning count and the decoded character count. A value outside either set is a construction error, so no run can report an outcome the audit surface does not recognize.

Counters name two distinct units, and neither counts the other's unit:

- Path-level: the number of requested paths and the paths indexed, skipped, deleted, and failed. A directory is one path entry.
- File-level: the files discovered, committed, skipped, and failed. `refresh_index` additionally reports the unchanged files as the part of skipped files a refresh found already current — completed work, not a skip to report.

The outcome text is rendered from these counters, not from the absence of an exception. A run reports `Indexing complete` only when no file and no path failed and everything the run discovered was committed or unchanged; any other completed run reports `partial_success`. A run in which every discovered file failed reports no text at all: it raises a service error that the dispatch boundary renders as a tool-domain failure with the code `unexpected_error` (see Error codes), not as a completed run. A file's `index_state` entry advances only after its rows commit, so a failed file is re-read on the next run rather than skipped as already current.

### Index scan semantics

`include_globs` / `exclude_globs` match against normalized root-relative POSIX paths with case-sensitive behavior, at any path depth: a pattern also matches a nested path segment, not only a path that starts at the root. Discovered files are deduplicated by their canonical (resolved) path, so two names for one file contribute one file. Symlinked directories are not traversed: a directory reached only through a symlink contributes no files. A symlinked file is discovered and is judged at read time by `allowed_dirs` path authorization like any other file, so a symlink cannot move a read outside the authorized roots.

`exclude_globs` also binds a file that `index_paths` or `refresh_index` names explicitly: it is not indexed, and the reply names it (`Excluded by exclude_globs, not indexed: <paths>`). Exclusion is judged on the canonical path relative to the allowed root, so it does not depend on the directory a request names, and a symlink cannot bring an excluded target in. A refresh still deletes the rows of an excluded file under the directories it scans. Proven by `tests/mcp_servers/mdq/test_mdq_excluded_explicit.py`.

`include_globs` binds an explicitly named file in the same way: a file that no pattern matches from its allowed root is skipped (counted as a skipped path and logged, not named in the reply), and a refresh removes its rows. A scan also matches patterns from the allowed root, so a scan of a directory below a pattern's leading directories finds the same files as a scan of the root. Proven by `tests/mcp_servers/mdq/test_mdq_include_rule.py`.

### Path identity

A file has one identity in the index: its canonical (resolved) path. `index_paths`, `refresh_index`, `outline`, and an explicit `grep_docs` path are resolved at the request boundary, so a relative path, a path containing `..`, and a path through a symlink name the same rows. Authorization is decided on the resolved path. Proven by `tests/mcp_servers/mdq/test_mdq_path_identity.py`.

An index written before this rule can hold rows under a non-canonical spelling, and indexing such a file again fails on a duplicate chunk ID. `mdq.sqlite` is a derived store: stop mdq-mcp, delete the database file and its `-wal` / `-shm` siblings, start the server, and index again.

### Path Control

All tools receiving paths enforce fail-closed authorization via `allowed_dirs`. Configure `allowed_dirs` in `config/mdq_mcp_server.toml` before using indexing tools.

| Tool | Path Input | Authorization |
|---|---|---|
| `index_paths` | Directory/File to index | `authorize_path()` raises `MdqAuthorizationError` if outside `allowed_dirs` |
| `refresh_index` | Path to refresh | Path authorization; raises `MdqAuthorizationError` if any path is denied |
| `outline` | File to outline | `authorize_path()` raises `MdqAuthorizationError` if outside `allowed_dirs` |
| `search_docs` | `source_path` of indexed chunks (authorized in SQL) | Chunks outside the canonicalized `allowed_dirs` roots are excluded by the query predicate (see Query boundary contract). Empty `allowed_dirs` matches no row (fail-closed) |
| `get_chunk` | `source_path` of chunk to retrieve (re-checked upon reading) | Raises `MdqAuthorizationError` if outside `allowed_dirs` |
| `grep_docs` | Explicitly specified path, or the authorized set of all indexed `source_path`s (re-checked upon reading) | An unauthorized explicit path rejects the entire call with `MdqAuthorizationError`; with no filter, unauthorized paths are silently excluded |

- `outline`, `index_paths`, and `refresh_index` authorize a path before testing whether it exists, so a path outside `allowed_dirs` gets the same authorization error whether or not it exists. Proven by `tests/mcp_servers/mdq/test_mdq_path_jail.py` (`TestAuthorizationPrecedesExistence`).
- `..` traversal and symbolic-link escapes are blocked by `Path.resolve()` within `authorize_path()` (`scripts/mcp_servers/mdq/auth.py`).
- Empty `allowed_dirs = []` (default) denies all path access (fail-closed). `canonicalized_roots()` gives the SQL query boundary the same canonical form `authorize_path()` resolves to, so the predicate and the authorization never disagree.

### Input contract

Each tool's `inputSchema` is the JSON Schema of its request model, produced by `build_input_schema()` from the model declaration, so the contract a client discovers and the contract the handler validates are one definition rather than two statements that can disagree. The request models are strict: an argument whose type the model does not declare is rejected rather than coerced, and a field the model does not declare is rejected. Bounds declared on a model are published in the generated schema, so a value outside a bound is rejected by both paths. A rejected call is reported with the code `validation_error`, the code `MdqValidationError` resolves to in the error vocabulary above.

The read paths report their consistency state as structured metadata, and the display wording stays display output: `refresh_in_progress` states whether a refresh is in flight, `index_generation` is the generation the last completed run recorded (`null` when no run has completed in this process), and `get_chunk` reports its truncation decision as `truncated`, `char_count`, and `truncation_char_count`. No state is read out of the warning or marker strings, so a wording change cannot change what a caller observes about the state. Proven by `tests/mcp_servers/mdq/test_mdq_validation_parity.py` and `tests/mcp_servers/mdq/test_mdq_read_consistency_metadata.py`.

### Query boundary contract

`search_docs` applies the authorized-source predicate in SQL before `COUNT`, ranking, and `LIMIT`, so an unauthorized row can neither change a visible count nor fill a result slot. Filter semantics are exact, not pattern-based:

- `path_prefix` compares the literal prefix with a path-separator boundary (`%` and `_` in the prefix are data, not wildcards), and the filter is authorized before the query is built.
- `tag_filter` matches whole JSON array values, so a similar tag does not match.
- `matched_count` is the authorized count reported by the predicate before any `LIMIT`. The response header shows a definitive count ("N found") only when no filtering occurs (match count equals shown count); otherwise it distinguishes "matched" from "shown" and does not claim the limited count is the total.
- `effective_limit = min(request limit, server max_results_limit)` is applied directly to the SQL `LIMIT` clause, so a large requested `limit` never fetches more rows than the server setting.
- Each search owns one connection through `db.helper.SQLiteHelper`, cancelled through the progress-handler stop event within the bounded drain; active searches are capped at `MAX_ACTIVE_SEARCHES`, the existing per-server concurrency convention (`DEFAULT_PER_SERVER_CONCURRENCY`).
- The raw query text never reaches the response, the metadata, or the persistent log line: the hashed identifier from `hash_query_value()` is used instead.

### grep_docs match and context semantics

`grep_docs` searches the stored section chunks and reports each match with its location and its context:

- The reported line number is the source-file line where the match starts. The stored content drops fenced blocks and leading blank lines, so `grep_docs` parses each matching source file again (only after authorization, and only up to `max_file_bytes`) and locates the chunk's section by heading and content. No line map is persisted. A match on the synthesized heading line reports the heading line.
- When the file cannot be read, exceeds `max_file_bytes`, or the section's text changed after indexing, the line is an estimate: the section's stored start line plus the match's line index within the heading plus stored content.
- A section's `end_line` is the last source line before the next heading. A file indexed before this definition keeps its old value until it is indexed again.
- Regex semantics are the plain defaults: no matching flags are added, `.` does not cross a line, and `^` / `$` anchor at the ends of the chunk text rather than at line boundaries.
- Each chunk contributes every pattern hit up to the match cap, so one chunk can fill the cap and a truncated response is reported as truncated.
- `context_before`, `context_after`, and `max_chars_per_match` use the configured values when a request omits them, and `outline` `max_depth` uses `max_outline_depth`. The configured `max_chars_per_match` and `max_outline_depth` are caps: a request can only lower them. Proven by `tests/mcp_servers/mdq/test_mdq_config_defaults.py`.
- The requested context is returned with the match. An explicit zero context means no context lines; only an absent value selects the configured default.
- The per-match character limit is applied to the context-inclusive text, not to the match alone: the match text is exact within the limit, context lines are returned whole, taken nearest the match first and alternating sides, so the lines furthest from the match are the ones dropped when the limit is tight, and the rendered match plus returned lines never exceed the limit.

### Availability and execution contract

One availability function answers both discovery and dispatch, and it is evaluated per tool name at call time inside the dispatch boundary before the handler runs, so `GET /v1/tools` and `POST /v1/call_tool` never report different states for the same call. `config_dependent` is `true` for every mdq tool entry (see `mcp_03_06_tool-runtime-availability-metadata.md`).

- A tool is disabled when no authorized root is configured, because every tool serves content under `allowed_dirs`.
- `grep_docs` is additionally disabled when `enable_grep` is `false`.
- A disabled tool is refused before the handler runs with the code `tool_disabled`, and the refusal is recorded as `outcome="rejected"`.

### Health surface

The health body carries only non-sensitive state: the service name, the size of the authorized-root list, the deny-all flag, and the read-only dedup metrics. Dependency values are reason codes from the closed health-reason vocabulary, so no absolute database path, no database-wide count, no database-wide timestamp, and no configuration path appears in the response. Readiness is reported through the `mdq.corpus` capability block, the capability name the tool catalog declares for mdq: the state is `unavailable` with the availability reason code when a dependency fails and `ok` otherwise. A missing production configuration is a pre-bind failure, so no configuration dependency remains for a health request to report.

### Stats surface

`stats` reports counts scoped to the currently authorized roots. With no authorized root configured the call is refused rather than returning database-wide zero counts, so "no access" and "nothing indexed" stay distinguishable. The raw `index_state` metadata dictionary is not part of the response.

### Administrator diagnostics

Administrator diagnostics stay on the existing runtime-availability diagnostics surface — the declared `config_dependent`, `enabled`, and `disabled_reason` metadata plus the Security Posture checks — rather than a new surface. mdq publishes the posture built at startup; its checks cover the configured allowlist, allowlist entries that exist, the database path, schema and FTS health, and index availability.

### Error codes

The error vocabulary is one closed set of lowercase-snake codes, recorded in `mcp_02_03_audit-logging-and-errors.md`: `validation_error`, `authorization_error`, `tool_disabled`, `not_found`, `database_unavailable`, `consistency_error`, `timeout`, and `unexpected_error`. `timeout` is reported by the search path and by the `grep_docs` time bound, and is resolved from the cause of the exception it raises (a `TimeoutError` cause maps to `timeout` in `scripts/mcp_servers/mdq/mdq_error_codes.py`); `tool_disabled` has no exception class and is produced by the dispatch boundary. `unexpected_error` covers a failure with no mdq exception class. A code never carries exception text, SQLite detail, or a path, and `error_type` in an audit record is one of these codes rather than an exception class name.

Search-path classification is by cause, not by swallowing: a rejected FTS5 query syntax resolves to `validation_error`, an index-consistency failure (missing table, corruption) resolves to `consistency_error` and is not retryable, a busy or locked database resolves to `consistency_error` and is retryable, and an interrupted statement resolves to `timeout`. A malformed FTS5 query is not reported as a successful zero-result response.

Tool-domain failures return HTTP 200 with `is_error=true` and the code, per `mcp_02_01_endpoints-and-transport.md`, so they count as transport successes in the health registry and are not retried; retry classification applies only to transport failures (see `mcp_03_03_transport-and-health.md`). The exception handlers render the transport response only.

### Guard and postcondition coverage

mdq-mcp is a high-risk category (path-authorized document access).

- **Agent approval:** not applicable server-side; mdq enforces only its own technical constraints (Bearer token, `allowed_dirs`).
- **Common guard:** the Path Control table is the common guard and the traversal- and symlink-containment reference implementation the cross-cutting policy measures the other high-risk servers against.
- **Command-specific guard:** per-tool `authorize_path()` on every path-bearing tool. Read tools re-check the stored `source_path` of each chunk at read time, so a chunk that left `allowed_dirs` is excluded or rejected at read time rather than at index time. Staleness is judged by one shared state set — `fresh`, `stale`, `missing`, `unknown`, `inconsistent` — defined in `scripts/mcp_servers/mdq/mdq_models.py` and used by the read path and health alike: `stale` is the boundary comparison `mtime_ns > int(indexed_at * 1e9)`, `missing` is a recorded file that no longer exists on disk, `unknown` is a row whose stored time values cannot be compared, and `inconsistent` is a chunk with no document row. The read path inspects the filesystem at the authorized path instead of reading stored columns alone. The check is a reporting guard only: `outline` reports the state as the metadata field `stale`, which is true when the file is not `fresh`, and `stale_warning` is display text rather than the reported state, so a wording change cannot change what a caller observes; the stale count is input to the Security Posture index check rather than a field of the health body, and neither rejects the call. Health publishes the per-state counts, and `stale_document_count` stays the count of documents in the `stale` state. `stats()` reports a stale count scoped to the authorized roots. Proven by `tests/mcp_servers/mdq/test_mdq_stale_detection.py` (`test_stale_one_nanosecond_past_boundary`, `test_sql_condition_agrees_with_python_predicate`).
- **Postcondition verification:** checked inside the transaction before success is reported. `_postconditions_ok()` (`scripts/mcp_servers/mdq/indexer.py` 80-109) counts the document row, its chunks, the FTS5 rows the sync triggers wrote, and the `index_state` key; the state row is written first, so a failed check prevents that row from committing. When a count does not hold, the transaction is rolled back and the outcome reports `failed` with reason code `write_failure` instead of committing partial rows. The reporting mechanisms remain: `refresh_paths()` records per-path failures, continues the batch, and returns indexed, skipped, deleted, and failed counts; the Security Posture check `server.index_available` warns when documents exist while the FTS index holds no rows. Proven by `tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py` (`test_failed_check_prevents_the_state_row_from_committing`) and `tests/mcp_servers/mdq/test_mdq_index_serialization.py`.
- **Audit:** Exactly one `mcp_tool_exec` record per authenticated call, emitted from the single audit boundary in `call_tool()` rather than from an exception handler. `target` is the redacted target from `extract_audit_target()`: a query or pattern hash, a root-relative path identifier, or a hash when the path is outside the authorized roots; no raw query text, regex, chunk identifier, or absolute path is stored. `outcome` is `ok`, `error`, or `rejected` (a call refused before the tool's work is `rejected`, a failure during it is `error`), `error_type` is a code from the closed vocabulary above, and `server_key` is `mdq`. No dedicated audit log; before/after state snapshots are not applicable.

### Markdown Compatibility Scope

| Markdown Feature | Support | Fallback Behavior |
|---|---|---|
| ATX Headings (H1–H6) | Yes | — |
| Fenced Code Blocks | Yes | `#` inside fences are not treated as headings. Fence content itself is also excluded from section indexing text and is not searched in `search_docs`/`grep_docs` (because `parser.py` uses `continue` to skip fence lines before adding them to the section body) |
| YAML Frontmatter | Yes | Parsed and removed from the beginning of the file. Invalid YAML stays non-blocking: the file is still indexed and the frontmatter falls back to empty tags, while the run records a structured warning — the reason code `invalid_frontmatter` with a warning count and the decoded character count — and the record carries no absolute path |
| Content before H1 | Yes | Stored in the `<root>` section |
| Duplicate Headings | Yes | Individual chunk IDs are assigned via ordinality |
| Setext Headings (===,---) | No | Treated as plain text |
| HTML Blocks | No | Treated as plain text |
| MDX | No | Excluded from indexing (.mdx files are excluded via glob) |
| GFM Tables | No | Stored as plain text within the parent section |
| Inline HTML Tags | No | Treated as plain text |

The fence-content exclusion is a retrieval scope decision, stated by the parser feature list, the two tool descriptions, and this table.

### Audit `detail` Metadata

The audit `detail` field carries no exception-class names. It is built from structured metadata (a `(text, metadata)` tuple) returned by each `MdqService` method, not by parsing output text, so audit values stay consistent when output wording changes. It carries result, shown, indexed, skipped, deleted, and failed counts and a `truncated=true` flag where applicable; for the indexing tools the counts recorded in the audit detail are the path-level unit described under "Indexing outcomes and counters" — the file-level counters stay in the structured metadata the service returns and are not added to the audit record; for `get_chunk`, `truncated=true` is the `truncated` field of the structured metadata the service returns, not a value read from the `"[Truncated"` marker in the output text (the fields are named under Input contract). For the indexing tools it also carries the request's own path count and the authorized root as a hash, because the metadata carries counts only and the root path itself must not reach the record.

### Dry-Run Preview

`dry_run=True` on `index_paths` and `refresh_index` runs the same work the executed call runs — path validation, `authorize_path()` per path, the scan, and the per-file decision — and performs no side effect: no database write, no `index_state` change, and no row deletion. The decision and the counters are produced; nothing is committed, so a preview of the same input cannot disagree with the executed run about what it would do. A path denied by `allowed_dirs` is denied in preview exactly as in execution: `MdqAuthorizationError` is raised and no decision record is produced for it.

A preview call returns the planned metadata shape (`PlannedOutcomeMetadata`, `scripts/mcp_servers/mdq/mdq_models_audit.py`): `planned_path_count`, `planned_discovered_count`, `planned_add_count`, `planned_update_count`, `planned_delete_count`, `planned_skip_count`, `planned_warning_count`, `planned_failed_count`, and the bounded `representative_paths`. The counters name the same unit the executed counters name — the file-level unit described under "Indexing outcomes and counters", reported as planned values rather than committed ones, which is the exception to the audit statement above — with `planned_path_count` as the path-level entry, and `planned_warning_count` is an overlay count, not one of the primary action labels. A parse warning keeps the file's status as recorded in the closed set; the planned fields report the warning count, they do not add a status. The execution fields `execution_mode` and `side_effect_applied` are the shared contract's, reported by the dispatch boundary rather than carried in this metadata.

The approval preview for these two tools shows the common root of the requested paths and a bounded sample instead of the argument dump: the sample is capped at 10 paths (`_MDQ_PREVIEW_SAMPLE_LIMIT`, `scripts/agent/tool_result_formatter.py`) inside the 300-character display ceiling, and the formatter reads the masked arguments the approval flow passes it. The approval display then appends the masked dry-run output, whose header line is rendered from the existing counter vocabulary plus a line stating that the counts are planned, not executed. The persistent audit payload shape is unchanged by the preview: the record still carries the structured metadata the service returns, and `execution_mode` reports `preview` with `side_effect_applied` false. Proven by `tests/mcp_servers/mdq/test_mdq_dry_run.py` (`test_preview_index_writes_no_document_or_state_row`, `test_index_preview_denies_a_path_outside_allowed_dirs`, `test_preview_call_reports_preview_and_writes_no_ledger_row`, `test_single_file_counts_match_after_execution`).

---

## Verification

### Production-readiness criteria

Criteria are satisfied by a named module or unmeasured; the status vocabulary and the change process belong to `mcp_03_06_tool-runtime-availability-metadata.md`.

- **Integrity** — FK enforcement on the service connection: `tests/mcp_servers/mdq/test_mdq_foreign_keys.py`.
- **Security** — fail-closed path authorization and authentication: `tests/mcp_servers/mdq/test_mdq_path_jail.py`, `tests/mcp_servers/mdq/test_auth.py`.
- **Observability** — health and posture report the closed vocabularies: `tests/mcp_servers/mdq/test_mdq_health_posture.py`.
- **Performance** — unmeasured: no percentile threshold agreed.
- **Recovery** — unmeasured: mdq is not a recovery-drill domain.

### Measured scale

The dimensions are chunk count, database size, chunk length, and concurrency; p50, p95, and p99 come from `tests/mcp_servers/mdq/test_mdq_benchmark.py`, and values come from a run outside xdist, where the plugin measures.

## Keywords

- mcp
- server-catalog
- mdq-mcp
