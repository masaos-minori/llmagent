---
title: "Agent Operations and Observability - RAG Diagnostics and Memory"
area: agent
tags:
  - agent
  - operations
  - rag-diagnostics
  - memory-status
  - graceful-shutdown
related:
  - agent_00_document-guide.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_10_02_operations-and-observability-audit-and-otel.md
  - agent_10_03_operations-and-observability-workflow-observability.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
  - agent_10_05_operations-and-observability-monitoring.md
  - agent_08_04_configuration-mcp-approval-obs.md
  - rag_03_03_query_pipeline-context-and-diagnostics.md
---

# Agent Operations and Observability

- Configuration → [agent_08_04_configuration-mcp-approval-obs.md](agent_08_04_configuration-mcp-approval-obs.md)

## RAG Pipeline Diagnostics

### Interpreting Stage Results

| Stage | `success` | `degraded` | `disabled` | `failure` |
|---|---|---|---|---|
| `MqeStage` | MQE queries generated | `RagExpansionError` caught (reason `mqe_exception`); original query used | `use_mqe=False` | An exception escaped the stage |
| `SearchStage` | No search leg failed (the result may be empty) | Some search legs failed | — | All search legs failed, or an exception escaped |
| `FusionStage` | RRF merge applied | — | `use_rrf=False` | An exception escaped the stage |
| `RerankStage` | Cross-encoder rerank applied | `RagRerankError` caught (reason `rerank_exception`); RRF order used | `use_rerank=False` | An exception escaped the stage |
| `AugmentStage` | Context built | No reranked results | — | An exception escaped the stage |
| `refiner` | Refiner compressed chunks | `"refiner_returned_empty"` (empty output) or `"refiner_exception: {e}"` (LLM error) | — | Not recorded; refiner errors are reported as `degraded` |

### Status Values

| Status | Meaning |
|---|---|
| `success` | Stage completed successfully |
| `degraded` | An expected error or missing input was handled with a lower-quality result |
| `disabled` | Stage bypassed by a configuration flag |
| `skipped` | Not run because an earlier stage failed (reason `dependency_failed:<stage>`) |
| `failure` | The stage failed (all search legs, or an escaped `RuntimeError`, SQLite operational error, HTTP error, or timeout); later stages are `skipped` |

### Refiner Stage Record

`Refiner` (present when `use_refiner=True`) appears as an additional entry in `last_stage_results`.

## RAG Ingestion Diagnostics

The standalone ingestion pipeline prints progress and one `inserted N/M chunks: <url>` line per URL, then a `done:` summary of success, failed and skipped counts. `N = 0` means the URL was skipped because it already exists in `documents`; use `--force` to re-embed. `failed` counts chunks whose embedding or DB write failed.

## Memory Diagnostics

The `/memory status` command is retired by ADR-008; the diagnostics owner is `/stats`, which prints the lines below when the memory layer is constructed and none when it is not. The values are read live from the memory facade (`MemoryServices.get_counters()`), so they are never a stale snapshot.

- **Memory mode** line: `hybrid` | `fts-only` | `degraded` | `disabled`, the labels `MemoryServices.get_activation_mode()` returns.
- **Memory embed** line: `CIRCUIT OPEN [DEGRADED]` while the embedding circuit is open, otherwise `fts_only x<n> [degraded]` when the FTS fallback count is above zero; absent when neither applies.
- **FTS fallback count**: Number of searches since process start that used FTS only; reset on restart
- **Embed skips** line: Number of entries saved without embedding (due to circuit open or embedding disabled)

## Graceful Shutdown

- `SIGTERM` → handled by the signal handler, which sets the shutdown flag and the shutdown event
- Shutdown flag set → REPL input competes between blocking stdin read calls and `_shutdown_event` (using `asyncio.wait(FIRST_COMPLETED)`). If the shutdown event completes first, stdin read returns `None` immediately without waiting for next keypress. The prompt read runs on a daemon reader thread that is not interrupted and is not joined at interpreter exit, so an abandoned read does not delay process exit (`TestAbandonedReadDoesNotDelayProcessExit`). Once the acceptance phase is draining, new commands and turns are refused with one warning line.
- `finally` block → one bounded shutdown sequence (`ResourceShutdownCoordinator.close_resources`): one deadline bounds every step and each step records one outcome in the shutdown report (full step list: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`).
  - Persistence step (`persist_snapshot`) → session diagnostics (`DiagnosticStore.save(kind="session_summary")` writes the runtime summary to the `session_diagnostics` table) and `memory.on_session_stop()` extraction and persistence, both from one session snapshot captured before the later steps run
  - Resource cleanup (`terminate_lifecycles`, `close_hooks`) → saving readline history, `lifecycle.shutdown_all()` with the time the deadline leaves, and closing HTTP clients; a server whose exit remains unconfirmed appears in the reported unconfirmed list
- During shutdown a second Ctrl-C requests an interrupt on the step in progress; nothing is absorbed. The process exits through the force-exit path only when `shutdown_force_exit_on_second_sigint` is true.

## Keywords

- agent
- operations
- rag-diagnostics
- memory-status
- graceful-shutdown
