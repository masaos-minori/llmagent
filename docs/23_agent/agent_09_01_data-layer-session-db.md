---
title: "Agent Data Layer - Session DB"
area: agent
tags:
  - agent
  - data-layer
  - session-sqlite
related:
  - agent_00_document-guide.md
  - agent_09_02_data-layer-access-patterns.md
  - agent_09_03_data-layer-indexing-boundaries.md
  - agent_04_01_state-and-persistence-state-model.md
---

# Agent Data Layer

- State and Persistence → [agent_04_01_state-and-persistence-state-model.md](agent_04_01_state-and-persistence-state-model.md)

## Purpose

Documents the responsibility scope of the Session DB, data ownership boundaries, and responsibility boundaries with the RAG layer.

## Design Intent

### Database Responsibility

The Agent layer owns two stores: `session.sqlite` (sessions, messages, conversation state, session diagnostics, Episodic Memory events and relations) and `workflow.sqlite`, which the workflow engine in the Agent layer owns (tasks, attempts, processed events, artifacts). Every other store belongs to another component; the store inventory and ownership are canonical in [db_08](../41_db/db_08_active_databases.md) and ADR-008.

**Design judgment:** `session_diagnostics` is separated from `messages` — since diagnostic events are not visible to the LLM, they are managed separately from conversation history.

Session lifecycle storage is owned by `SessionStoreRepository` in `agent.session_store_repo`: it holds the create, set-title, list, and delete statements for the `sessions` table, defines `SchemaMissingError` and the title storage cap, and selects the store name in one private helper. The `AgentSession` facade holds session-identity state only — `session_id`, generation, the degraded flag, the title-pending set, and the `is_current` injection — and delegates every `sessions`-table statement to that owner. Listed sessions cross the persistence boundary as `agent.services.models.SessionRow` values built where the rows are read, so command handlers only format them and never re-validate field types.

### Session Message Persistence

Session messages are persisted only through `SessionMessageRepository` over `SQLiteHelper`; it owns role validation, `strict_mode`, content normalization and `tool_calls` JSON encoding. Its write methods report the number of rows actually inserted, so a row skipped by a guard is visible to the caller and a zero-row write from a non-empty group is distinguishable from a committed write. `replace_messages()` rejects an invalid role in strict mode; the non-strict skip-and-warn contract stays for callers outside the turn path. Every entry point accounts for a skipped invalid-role row in `stat_skipped_invalid_role` and logs a warning, `save_phase_grouped()` included. The default-role rule is confined to the snapshot-replacement path: only `replace_messages()` defaults a missing role to `user`; the other entry points take `role` positionally and apply no default.

The message repository is (re)bound lazily to the `AgentSession` facade's current `session_id`. A `session_id` change — for example after `/session load` — invalidates the cached repository, so persistence never attributes writes to a superseded session. `session_persister.py` and `DiagnosticStore` read the session id on every call and need no rebind. Skipped-save counters always reflect the live repository instance.

`replace_messages()` writes the compressed snapshot and updates the `/undo` compression boundary (`sessions.undo_floor_message_id`) in the same transaction, so the boundary and the snapshot never diverge. The boundary is a `messages` row ID, which keeps it valid after `/session load`.

### Session Retention Policy

`db/maintenance.py`'s `purge_old_sessions()` deletes old sessions based on `RetentionConfig`, following an age-based then count-based order. Deleting a session propagates to `messages` via `ON DELETE CASCADE`, but never to Episodic Memory; Episodic Memory retention is independent and managed internally (configurable per event type and state-aware; the period per event type is approved configuration in `config/agent.toml`, SHARED-005; the recurrence step value and the execution cadence are undecided, `NC-013` and `NC-014`). The purge runs only on demand (`/session purge`); no scheduler invokes it automatically. (Explicit in code — `scripts/agent/commands/cmd_session.py`, `scripts/agent/services/db_maintenance_service.py`)

### Episodic Memory Ownership

Episodic Memory is the Agent's only persistent long-term memory (ADR-008 Decision Detail #24):

- Episodic Memory events and relations are authoritative data in `session.sqlite`; the Episodic FTS and Vector indexes are derived data.
- The approved model keeps no JSONL file for Agent memory; the JSONL store and the `/memory` command are historical record and are not implemented in current code, which is the retired surface SHARED-003 tracks. Repository Context is not stored in the Session DB.
- Episodic Memory is recovered only from a verified SQLite backup.

The canonical tables are `episodic_events` and `episodic_relations`; `episodic_events_fts` is a derived index present in both schema modes, and `episodic_events_vec` is a derived index present only in the vector-enabled mode (Explicit in code — `scripts/db/schema_sql.py`). The `memories`, `memories_fts`, `memories_vec`, and `memory_links` tables belong to the retired dual model: historical record tracked under SHARED-003, declared in no current schema template. Each event records its provenance session and turn without a foreign key to `sessions`.

**Vector schema mode.** `session_vector_enabled` in the `[db]` section of `config/agent.toml` (`DbConfig.session_vector_enabled`, `scripts/db/config.py`) selects the schema mode of `session.sqlite`, independently of `memory_embed_enabled`. With the mode on, the Episodic Vector table exists and `sqlite-vec` is loaded into the session DB. With the mode off — a supported configuration state, not a degraded one — the store opens `session.sqlite` without the extension, and every retrieval is FTS-only; the retrieval-side guarantee is stated on [agent_11_02](agent_11_02_memory-gate-data-model-search.md).

### Backup and Recovery Scope

Episodic Memory is part of the Session DB backup and of full Session DB recovery: `/session recover` restores the whole database, and Episodic Memory returns with it. Repository Context is not restored from a backup; it is reloaded from the configured repository files.

A `session.sqlite` file that does not match the current schema is archived and recreated (ADR-008 Decision Detail #22): export conversations with `/session export` first; session history and Episodic Memory are not carried over. This destructive recreation is the final policy for Episodic Memory. Changing `session_vector_enabled` is itself a schema change: an existing database built in the other mode is refused at startup by the schema fingerprint gate owned by `scripts/db/create_schema.py`, so a database is never silently used with a mismatched schema, and the operator resolves it with the same Archive/Recreate policy, exporting conversation history first.

`/clear`, `/undo`, session deletion, and session purge give no user-level Episodic deletion semantics.

### Role of `session_diagnostics`

- Stores diagnostic events (LLM transfer errors, guard hints, partial completions). It is separate from `messages` and is NOT referenced by `fetch_messages()`.
- `save()` consumes the injected, validated `DiagnosticsConfig` snapshot and performs no `agent.toml` read per operation. It unconditionally applies `_filter_sensitive_fields()` before insertion, independent of encryption: filtering stays active even when no encryption key is set.
- Encryption is by policy, not a caller flag: a record is Fernet-encrypted when a key is configured, otherwise the redacted content is stored as plaintext and secret-checked. A `_filter_sensitive_fields()` error fails the write closed with `RuntimeError`; the original content is never persisted. `fetch()` classifies each row by its stored `storage_format` and never returns ciphertext as ordinary `content`: an `encrypted` row is decrypted when the key still validates, and a row that cannot be decrypted (for example after key rotation) is marked `decrypt_failed` with `content=None` and a warning is logged.

**Design judgment:** Diagnostic rows are operator-facing auxiliary data, not conversation history. A failed decryption must not block reading the remaining rows, so `fetch()` reports the failure distinctly via `storage_format=decrypt_failed` with `content=None` rather than surfacing ciphertext. Rotating `encryption_key` makes older encrypted rows unreadable; keep the previous key until those rows pass `retention_days`.

**Storage posture:** `session_diagnostics` stores redacted plaintext by default. Fernet encryption is enabled only when `encryption_key` is supplied through deployed out-of-band configuration, and the shipped configuration leaves it empty. Each row records its `storage_format`: `encrypted` (key configured, content Fernet-encrypted), `plaintext` (no key; redacted by the fail-closed filter), or `decrypt_failed` (an `encrypted` row whose key no longer validates, surfaced with `content=None`). The active defense layers are:

- Unconditional `_filter_sensitive_fields()` redaction in `save()`, independent of encryption.
- Fail-closed redaction: a `_filter_sensitive_fields()` error raises `RuntimeError` and refuses the write; the original content is never persisted.
- Fail-closed secret detection: when no encryption key is set and redaction succeeded, the shared detector `detects_secrets()` from `agent/secrets_masker.py` (the same pattern set the masker applies, see `agent_10_01_operations-and-observability-startup-and-health.md`) matches the redacted content and raises `RuntimeError` and refuses the write.
- Lazy purge of rows older than `retention_days` on each `save()`; `retention_days` is validated at config load, and 0 or less disables the purge.

Residual risk: pattern detection is best-effort. The Fernet key is supplied only through deployed out-of-band configuration and is never committed to the repository.

A section named in a stored `session_summary` row's `partial_sections` is absent rather than zero, whether the read group was skipped by the deadline or its read failed.

## Responsibility Boundary

- **Implementation**: `agent/diagnostic_store.py`, `db/maintenance.py`
- **Schema**: `schema_sql.py` (authority for detailed schema definitions)

## Key Constraints

- Valid roles for the `messages` table: `user` / `assistant` / `tool` / `system`; `diagnostic` is **NOT** a valid role, so diagnostic events are persisted ONLY in `session_diagnostics`.

## Known Limitations

None currently known.

## Keywords

- session.sqlite
- session_diagnostics
- SessionMessageRepository
- session retention
