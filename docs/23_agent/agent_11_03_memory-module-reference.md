---
title: "Memory Layer — Module Reference"
area: agent
tags:
  - agent
  - memory
  - module-reference
  - types
  - store
  - retrieval-injection
  - extraction-facade
  - write-ops
  - scoring
  - rrf
related:
  - agent_00_document-guide.md
  - agent_11_01_memory-overview-and-modes.md
  - agent_11_02_memory-gate-data-model-search.md
  - agent_11_04_memory-module-reference-generated.md
  - agent_10_01_operations-and-observability-startup-and-health.md
  - agent_08_03_configuration-tools-memory.md
---

# Memory Layer — Module Reference

- Operations and Observability → [agent_10_01_operations-and-observability-startup-and-health.md](agent_10_01_operations-and-observability-startup-and-health.md)
- Configuration → [agent_08_03_configuration-tools-memory.md](agent_08_03_configuration-tools-memory.md)

## Purpose

Defines the responsibility boundaries of the Episodic Memory Layer's modules: core types and the SQLite store; search (FTS5 + KNN + hybrid) and lifecycle injection; rule-based extraction, the HTTP embedding client and the facade; scoring, RRF merging and the FTS5 query builder. The module and signature inventory is the generated reference [agent_11_04](agent_11_04_memory-module-reference-generated.md); this page states responsibilities and contracts only.

## Design Intent

Since the Episodic Memory Layer is optional, all public APIs are designed to be safely guarded when `ctx.services.memory is None`. Core types are defined as immutable DTOs stored in SQLite.

## Responsibility Boundary

- **Episodic Memory Layer owns:** Persistence, search, and injection of Episodic Memory entries.
- **Episodic Memory Layer does NOT own:** LLM context generation, tool execution, or RAG document search.

## Key Constraints

### Common

- Gate behavior (`use_memory_layer = false` bypass) and the cause-aware vector fallback contract (`HybridRetriever.search` degradation, `VectorRetriever.knn_search` propagation, missing `episodic_events_vec`) are defined in [agent_11_02](agent_11_02_memory-gate-data-model-search.md).

### Core and Store

- The `MemoryStore` read accessor `iter_events` in `scripts/agent/memory/store.py` walks every canonical event of the scope in ordered batches (`event_time` descending, then `event_id` descending) under exact `repository` and `branch` filters (a filter value that is not `None` must match the row exactly) and carries no cap. Ranking belongs to retrieval.
- `embed_dim` is owned by `MemoryStore`: a constructor argument exposed as a read-only accessor (`scripts/agent/memory/store.py`). The dimension is a fixed code-level constant from `scripts/shared/vector_validation.py::get_embedding_dims()`, not a config field; the caller supplies it at construction, and the write path falls back to the same constant when it is unset. `_build_memory_services` in `scripts/agent/factory.py` constructs `MemoryStore(embed_dim=get_embedding_dims(), ...)`, and ingestion passes the value to `save_event` as the expected embedding length.

### Retrieval and Injection

- `HybridRetriever.search()` runs the FTS-only path or the RRF merge per the cause-aware contract on [agent_11_02](agent_11_02_memory-gate-data-model-search.md); the mode used by a retrieval is observable on the retriever instance.
- Default `InjectionPolicy`: `max_episodic` (episodic memories per turn) and `max_snippet_length` (characters per snippet); configured values apply where `_build_memory_services` in `scripts/agent/factory.py` constructs the layer, and the defaults are defined once in `scripts/shared/memory_defaults.py`.

## Operational Notes

### Core and Store

- Retrieval for injection excludes memories whose provenance `session_id` equals the current session, because that session's restored history is already in context. Injection passes the session id to the retriever, which applies the exclusion in SQL before the result limit, so excluded rows never consume the cap.
- Chunk splitting occurs for content exceeding `memory_max_content_chars`. This is a limit per chunk, not on total content volume.

### Retrieval and Injection

- **Repository Scope:** Retrieval and duplicate detection during ingestion apply the filters defined in [agent_11_02](agent_11_02_memory-gate-data-model-search.md).
- If `get_repo_info()` fails or HEAD is detached, the branch defaults to `""`, which gives no row the branch ranking boost.
- Snippets are subject to PII filtering and length limits (integrated with `snippet_filter.py`). The injected text is the stored `content`, not the one-line `summary`, bounded by `max_snippet_length`.
- Retrieval returns at most one hit per content (compared with white space collapsed), keeping the highest ranked one, before the result limit is applied. The duplicate search of ingestion is not affected.
- Redaction covers the shared secret shapes of `agent/secrets_masker.py` (key assignments, bearer and JWT tokens, URL credentials, GitHub, Anthropic/OpenAI style, AWS access key id, Slack and Google API key prefixes, PEM private key blocks) and then e-mail addresses, phone, card and social security numbers, IP addresses and long opaque tokens. It applies to stored, embedded and injected memory text, and the retrieval query is masked before it is sent to the embedding endpoint. Hex hashes and file paths are preserved.
- Redaction also covers full-width `：` and `＝` separators, `_PASS` assignments, Japanese and English sentences that state a secret, and the credential arguments of `curl`, `wget`, `sshpass`, `mysql`, `mysqldump`, `mariadb`, and the `--password`, `--passwd`, `--token`, `--api-key`, `--secret` options.
- Redaction is partial: a secret in an unknown format, or a bare hex API key, passes. So do a value in a sentence that has no digit or symbol or is shorter than 4 characters, a sentence in a language other than Japanese or English, a full-width value in a sentence, a bare lower-case `pass=`, and an unknown command option. Rows stored earlier are not rewritten (they are filtered again when injected); rotate any credential that was stored, because the database, its backups and computed embeddings still hold it.

### Extraction and Facade

- `extract.py` turns messages into events; `statement_filter.py` decides whether a sentence states a keyword and removes fenced and quoted text first.
- The `/stats` memory lines are described in [agent_10_06](agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md); the embed-skip count is also logged in the `on_session_stop()` summary.

## Retired by ADR-008

The JSONL store, JSONL import, rebuild operations, and pin operations belong to the retired dual
memory model and the JSONL archive. They are historical record tracked under SHARED-003, are not
present in `scripts/agent/memory/`, and are not supported API. The manual-write operations
(`save_event` in `write_ops.py`) are not retired: they are the live write path, called by
session-end extraction from `scripts/agent/memory/ingestion.py`.

## Known Limitations

- If a single source message is split into multiple chunks, each appears as an independent hit during search (fragmentation).

## Keywords

- agent
- memory
- module-reference
- types
- store
- retrieval-injection
- extraction-facade
- write-ops
- scoring
- rrf
