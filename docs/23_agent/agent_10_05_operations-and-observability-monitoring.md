---
title: "Agent Operations and Observability"
area: agent
tags:
  - agent
  - operations
  - observability
  - capacity
  - monitoring
related:
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_10_02_operations-and-observability-audit-and-otel.md
  - agent_10_03_operations-and-observability-workflow-observability.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md
  - agent_00_document-guide.md
  - agent_03_03_turn-processing-flow-workflow-engine.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - deployment_01_deployment.md
---
# Agent Operations and Observability

- Configuration → [agent_08_04_configuration-mcp-approval-obs.md](agent_08_04_configuration-mcp-approval-obs.md)

## Monitoring Partial Completions and Truncation

| Status | Detection Method | Action |
|---|---|---|
| LLM Stream Interruption (Partial Completion) | `/stats` shows `partials > 0`. Agent log: `WARNING Partial LLM completion saved: {kind}` | Check details in `session_diagnostics` (`kind=partial_completion`). Verify LLM endpoint stability. |
| Context Compression (HistoryManager) | `/stats` shows `Compress: N > 0`. Agent log: `INFO History compressed: %s messages summarized` | Increase `context_char_limit` or reduce context size. |
| Max Tool Turns Reached | Agent log: `WARNING Reached max_tool_turns=%s` | Increase `max_tool_turns` in `config/agent.toml`. |
| Dedup Protection Degraded (MCP dedup store) | Dispatcher WARNING-level log on any of: dedup store unavailable or open refused by start-state classification (`lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`, `identity_mismatch` — the last means the server's `[dedup]` values drifted from the installed store's identity fingerprint and are corrected in the server config, never in the store file), dedup acquisition failure, `reconciliation_required` classifications (expired lease needs audited reconciliation), attempt-cap `outcome_unknown` degradation, terminal `replay_unavailable` refusals, lease conflicts (`DedupLeaseConflict`, reported as `dedup_state="lease_conflict"`, never re-dispatched), lease renewal failure, and dedup store write failure (warning-only). The tool-audit payload records the taken branch in `dedup_state` (`store_error`, `in_progress`, `reconciliation_required`, `outcome_unknown`, `replay_unavailable`, `lease_conflict`) and the execution snapshot's `dedup` component (`gen=<generation>;schema=<fingerprint>` or `absent`); refused calls report `error_type="dedup_store_error"`, `dedup_in_progress`, or `dedup_unreplayable` depending on the branch. | See the Replay Decision Table in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md) for the retry-class-dependent degradation behavior, and the Recovery Policy Matrix in [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md) for the `mcp_dedup.sqlite` disposable-cache classification. |
| Dedup Store Capacity Status (MCP dedup store) | Each wired server's `GET /health` `details.dedup` block reports per-metric `status` (`ok`, `warning`, `fail`) for row count, row growth, and WAL size against the optional `[dedup]` threshold keys `max_dedup_rows`, `max_dedup_growth_per_hour`, `max_dedup_wal_mb`; absent keys report no status, and an unavailable store reports no `dedup` key. `legal_hold_states` and `held_past_retention` report held-state rows past the retention as held rows, not as retained-at-large. | Check the configured thresholds and `retention_days`. Terminal rows past the retention are swept at most once per process on first use; unresolved states are not swept — their lifecycle belongs to `reconcile_execution()` and the eligibility matrix in [db_09](../41_db/db_09_mcp_dedup_and_execution_snapshot.md). No automatic action, alert, or escalation is introduced. |

The `Dedup Protection Degraded` row above stays a list of log conditions; its numeric criteria are
the configured `[dedup]` threshold keys named in the capacity row. Status is reported only: a
computed `ok`/`warning`/`fail` never gates store or dispatcher behaviour (owner decision `D-6`).

For the formal partial completion model, see [agent_03 Partial-Completion Model](agent_03_03_turn-processing-flow-workflow-engine.md).

**Implementation Notes:**
- When the character limit is exceeded and compression fails, `HistoryManager` performs fallback truncation (deleting low-priority messages) as a failsafe and increments `stat_fallback_truncate_count`, shown as `Fallback trunc: N` in `/stats`.

## Capacity Monitoring

The capacity metrics are the closed metric-name set defined once by
`scripts/shared/capacity_metrics.py`: `db_size`, `wal_size`, `free_disk`, `growth_rate`,
`backup_age`, `retention_lag`, and `integrity_state`. One quantity per metric: the
filesystem-usage percentage is not a metric here, because it measures the same quantity as
`free_disk` with interleaved severities. Each metric has one canonical unit carried in the
configuration key name (`*_mb`, `*_mb_per_hour`, `*_days`, `*_seconds`), and a measurement is
normalized to that unit before it is classified; a value is never compared across units.

- Severity direction: a high-water metric worsens as the value rises, so its warning threshold
  sits below its critical threshold; `free_disk` is low-water, so its warning sits above critical.
  A configured pair that contradicts the direction is rejected at validation by the single definition
  in the same module, which every layer calls.
- Revalidation: leaving `critical` requires two consecutive normal samples plus one integrity
  confirmation. A sample that is not normal resets the count, and an integrity failure reports
  `critical` immediately, bypassing the sample counts.
- Readiness: a warning level reports the store as degraded with no reason code, because the health
  contract has one capacity code and it names the critical condition; a critical level reports
  degraded with `capacity_critical` and makes readiness false, which requires an `ok` reading. An
  unconfigured metric or an unmeasured store assigns no level, so it reports `ok`.
  The audit store is the one exception to the critical mapping: the `audit_availability` contract field
  reports its `critical` as `unavailable`, not as `degraded` with `capacity_critical`, because the field
  gates new side-effecting calls (see [mcp_06_10](../22_mcp/mcp_06_10_health-reasons-and-error-kinds.md)).
- Report-only metrics: `backup_age` has no verified-backup producer in this repository, so the
  collector never measures it, no level is assigned, and no alert can fire on it. The MCP dedup
  `[dedup]` keys stay operator-supplied with no default, and their status gates no store or
  dispatcher behavior (owner decision `D-6`).
- Values: no numeric threshold is recorded in this document. The canonical source is the owning
  configuration file for each store: `config/agent.toml` (`session.sqlite`, `workflow.sqlite`),
  `config/ingester.toml` (`rag.sqlite`, with validated copies in `config/crawler.toml` and
  `config/rag_pipeline_mcp_server.toml`), `config/mdq_mcp_server.toml` (`mdq.sqlite`), and
  `config/eventbus.toml` (`eventbus.sqlite`, which keeps the EventBus vocabulary documented by
  ADR-006 INV-22 rather than this metric set). Per-store policy is recorded in
  [db_08](../41_db/db_08_active_databases.md).

## Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| All `embedding attempt 3/3` fail | embed-llm is not running or overloaded | Run `curl -s <embed-llm-endpoint>/health` (endpoint from the embedding settings in `config/agent.toml`) and wait for the model to load |
| `AttributeError: enable_load_extension` | Python was built without sqlite extension support | Rebuild Python with sqlite support |
| `no such table: chunks_vec` | Failure to load `sqlite-vec` extension | Verify `ls <sqlite-vec library path>` (path from the configured extension setting) |
| FTS search returns 0 results | `chunks_fts` is in an asynchronous state | Run `/session rag-rebuild-fts` |
| `blob_bytes` ≠ expected | Embedding dimension mismatch | Verify the BLOB byte count matches `scripts/db/store_protocols.py::get_embedding_dims()` (returns a fixed code constant, not a config value) |
| Frequent `Sudachi tokenize error` | `sudachidict-core` is not installed | Run `uv sync` (`sudachipy` and `sudachidict-core` are declared in `pyproject.toml`; see `docs/90_deployment/deployment_01_deployment.md`) |
| `llama-server` fails to start | Path or permission issue with model files | Check `ls -lh <model directory>` |
| Extremely high latency | RAM exhausted due to multiple models loaded | Adjust `--threads` and keep the total within the available CPU cores |
| Server shows UNAVAILABLE in `/mcp` | Health registry marks server as unavailable | There is no background watchdog; a crashed subprocess-mode server is retried only on the next tool dispatch (`ensure_ready()`), so check the agent logs for lifecycle start/restart messages and cooldown rejections. Note that changing the server *definition* (URL, auth, transport, etc.) requires a full agent restart — `/reload` does not apply MCP configuration changes. |

## Runtime Diagnostics (Session End Summary)

At the end of a session, a lightweight diagnostic summary is persisted to the `session_diagnostics` table via `DiagnosticStore.save(kind="session_summary")`. This persists across REPL sessions and can be used for post-mortem analysis.

### Querying Session Diagnostics

```bash
# Aggregate by kind
sqlite3 <session_db_path> "SELECT kind, COUNT(*) AS n FROM session_diagnostics GROUP BY kind ORDER BY n DESC;"

# Session summaries with tool errors
sqlite3 <session_db_path> "SELECT kind, content FROM session_diagnostics WHERE kind = 'session_summary' AND json_extract(content, '$.tool_errors') > 0 ORDER BY created_at DESC LIMIT 10;"
```

### Diagnostic Kinds

In addition to `session_summary` and `mid_turn_error`, the following `kind` values are stored via `DiagnosticStore`:

| Kind | Source | Content |
|---|---|---|
| `partial_completion` | `scripts/agent/llm_turn_runner.py::_handle_llm_error` | Turn number, reason, and partial text length for turns where the LLM stream ended partially |
| `llm_transport_error` | Session Management | The partial completion text itself, or generic transport error details |
| `guard_hint` | Tool Loop Guard Function | Hints emitted when tool loop guards (cycle detection, duplicate threshold exceeded) trigger |
| `transport_failure` | Tool Runner | Transport layer failure during tool execution (tool name, server_key, error details) |
| `serialization_event` | Tool Runner | Round-based serialization execution events |
| `rag_query` | RAG Export Command | Pipeline diagnostics (`stage_results`, etc.) for RAG queries. Aggregated into `rag_query_count`/`rag_stage_outcomes` in `session_summary` |

### Session Summary

`session_summary` is a JSON document of per-session counters: turns, tool calls and errors, LLM transport counters (partial completions, parse errors, heartbeat timeouts, reconnects), token totals, compression and fallback-truncation counts, latency, workflow counts (workflows, tasks, retries, artifact URIs) and RAG query aggregates (`rag_query_count`, `rag_stage_outcomes`). The field set is defined by the summary builder in code, not here.

- The workflow fields fall back to zero or an empty list if querying the workflow DB fails.
- `partial_sections` names the sections the summary does not assert, and a `rag_query` entry whose payload cannot be parsed counts toward `rag_query_count` while contributing no `rag_stage_outcomes`.
- A failure to persist diagnostics is logged at DEBUG level and never blocks conversation continuation or session shutdown.
- Session-finalization warnings go to the active output sink when the transition entry point supplies one (`CLIView` for `/clear new` and `/session load`), and fall back to the `agent.session_persister` logger otherwise.
- `counter_scopes` lists the five process-lifetime keys (`parse_errors`, `heartbeat_timeouts`, `reconnects`, `compress_count`, `fallback_truncate_count`): their owners are `LLMClient` and `HistoryManager`, and they carry across sessions instead of resetting with the per-session counters.
- Rows persisted before `counter_scopes` existed keep their carried-over values: they are not migrated or retroactively corrected.
- The `[diagnostics]` settings (`encryption_key`, `retention_days`,
  `sensitive_fields`) are read fresh once per `DiagnosticStore` operation: edits
  to `config/agent.toml` take effect from the next diagnostic write or query
  without restarting the agent, and all decisions inside one operation use that
  single snapshot.

## Keywords

- agent
- operations
- observability
- capacity monitoring
- capacity metrics
- severity direction
- revalidation
- report-only metrics
- readiness
