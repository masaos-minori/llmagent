# feat(audit): implement the canonical audit event contract and audit.sqlite store

## Priority
High

## Summary
Define one typed audit event contract shared by the Agent, the MCP servers, and the Audit Writer, and implement the dedicated `audit.sqlite` store and Writer that persist it as the system of record: canonical DDL, store identity, a dedicated `synchronous=FULL` connection, append-only runtime interface, atomic stream sequencing, hash chain, and length-prefixed IPC with commit acknowledgment. Work package 2 of 6.

## Background
Evidence (Confirmed by repository reads, 2026-12-01):
- The Agent turn emitter stores the turn ID in `task_id` (`scripts/agent/audit_event_emitter.py` lines 77 and 88 set `"task_id"` from `ctx.turn.current_turn_id`), while workflow diagnostics use `task_id` for the workflow task.
- `scripts/mcp_servers/audit.py` defines a separate MCP `AuditRecord` (line 56) and `AuditEmission` (line 272).
- `scripts/db/helper.py` applies `PRAGMA synchronous=NORMAL` (lines 44-70, 335); no `scripts/audit_store/` package exists.
- `scripts/shared/write_outcome.py` already defines a three-value write-outcome vocabulary and `AUDIT_PHASES` (`intent`, `completion`), which the new `write_outcome` field must align with.

Evidence (Explicit in memo, not re-verified): Agent records use `event` and `ts`, MCP records use `mcp_tool_exec`, `error_type`, and an unstructured `detail`; there is no shared `operation_id`, schema version, service-instance identifier, or write-outcome contract.

## Problem
Event names, field names, identifier semantics, timestamps, error vocabulary, and persistence behavior differ between Agent and MCP events. Creating the SQLite schema before normalizing this would permanently encode the inconsistency. The existing database helper cannot provide the durability (`synchronous=FULL`), append-only behavior, identity, sequencing, and hash-chain support the audit store needs.

## Reason for Change
The typed event model must be authoritative before the DDL and Writer API derive from it, and the emission-migration and intent-before-dispatch issues both depend on this contract. Not otherwise time-sensitive; it follows the architecture decisions in issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md.

## Implementation Intent
- The typed event model is the single authority; derive the canonical DDL, the IPC messages, and the Writer API from it.
- Use a dedicated connection implementation for the audit store (not the shared helper), with explicit store identity.
- Runtime exposes append-only operations only: no arbitrary SQL, DDL, UPDATE, or DELETE. Retention, backup, restore, and integrity verification sit behind separate, explicitly authenticated maintenance operations.
- Preserve the field semantics listed under Required Changes; normalize existing field names rather than carrying both.

## Target Files or Areas
- New `scripts/audit_store/` package (DTOs, IPC server and client, canonical DDL, schema fingerprint and store identity, Writer lifecycle)
- Read-only evidence and alignment: `scripts/shared/runtime_tool.py`, `scripts/shared/runtime_tool_registry.py`, `scripts/shared/tool_metadata.py`, `scripts/shared/tool_constants.py`, `scripts/shared/write_outcome.py`, `scripts/agent/audit_event_emitter.py`, `scripts/mcp_servers/audit.py`, the service lifecycle and shutdown coordinator, the configuration ownership manifest (`registry/manifests/config_ownership.yaml`), existing Unix domain socket server and client implementations, and schema-fingerprint tests
- Tests under `tests/` mirroring the new package

## Required Changes
- Canonical event contract with at least these fields: `event_id`, `schema_version`, `event_type`, `occurred_at`, `recorded_at`, `service`, `service_instance_id`, `stream_id`, `event_seq`, `source`, `actor_type`, `actor_id_hash`, `session_id`, `turn_id`, `workflow_id`, `task_id`, `operation_id`, `request_id`, `idempotency_key_hash`, `args_hash`, `tool_name`, `target_type`, `target_id`, `outcome`, `write_outcome`, `error_code`, `details_json`, `previous_hash`, `record_hash`.
- Normalize existing models: stop using `task_id` for a turn ID; `task_linkage` becomes `task_id`; `mcp_request_id` becomes `request_id`; `event` becomes `event_type`; `ts` becomes a UTC `occurred_at`; `error_type` becomes `error_code`; store a hash of the idempotency key, not the raw key; represent execution snapshots by version and hash; when previews are truncated keep original length, content hash, and a truncation flag.
- Canonical DDL: `audit_events`, `audit_stream_heads`, `audit_retention_state`, `audit_legal_holds`, `store_meta`; store identity from store UUID, generation, `PRAGMA user_version`, schema fingerprint, and primary-table or domain identity.
- Audit Writer: WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout`, `BEGIN IMMEDIATE` short write transactions, one in-process write queue, event-size limits, duplicate event-ID rejection, atomic stream-sequence allocation, event insertion and stream-head update in one transaction, length-prefixed typed IPC with caller identity validation and commit acknowledgment, typed errors for backpressure, queue-full, and timeout, and graceful shutdown (queue drain, checkpoint, close).
- Append-only constraints: INSERT-only runtime operations, no arbitrary SQL for callers, no UPDATE or DELETE outside approved retention maintenance, no runtime schema changes, authenticated and separated maintenance callers.
- Closed vocabularies for event type, outcome, and error code.

## Constraints
- Must follow the decisions approved in issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md (IPC mechanism, caller authentication, permissions); if any is unresolved there, stop and report.
- New modules must respect the import-layer contract (`skills/DESIGN.md` Shared Vocabulary) and `rules/coding.md` (English comments, `orjson` not stdlib `json`, no bare `except`, no `print`).
- Adding a package may affect `deploy/deploy.sh` (see `rules/env.md` Architecture) and `PYTHONPATH=scripts uv run lint-imports` contracts.
- Persisted schema work follows `rules/persisted-schema-change.md`.
- Do not store secrets, raw URLs, raw queries, or absolute paths in events.

## Acceptance Criteria
- The same field has the same meaning for Agent and MCP events; event type, outcome, and error code use closed vocabularies.
- A fresh database is created with the canonical schema; existing schema drift and store-identity mismatch are rejected before any modification.
- WAL and `synchronous=FULL` are enabled; duplicate event IDs and stream-sequence conflicts are rejected; event insertion and stream-head update are atomic.
- Agent and MCP callers cannot execute arbitrary SQL.
- Committed events remain visible after an immediate Writer crash.
- Concurrent IPC load tests pass.

## Testing Expectations
- Unit tests for DTO validation, closed vocabularies, DDL creation, store identity, schema-fingerprint mismatch, duplicate rejection, sequence conflict, and atomic insert plus stream-head update.
- Integration tests for IPC acknowledgment, queue-full and timeout errors, graceful shutdown, crash-then-reopen durability, and concurrent multi-client load.
- Full validation per `rules/toolchain.md` (ruff, mypy, import-linter, bandit, pytest, diff-cover) and the taxonomy gate.

## Documentation Impact
Document the event contract and field meanings, DDL and store identity, Writer API and IPC messages, append-only guarantees, and the failure behavior; update the canonical references generated from manifests where the repository requires it.

## Out of Scope
- Migrating Agent or MCP emission (the next issue), the intent-before-dispatch flow, retention, backup, query, and export implementation, and legacy removal.
- Changing `DbConfig` or `SQLiteHelper`.

## Dependencies
- Depends on issues/20261201-182226_auditsql001_audit-domain-writer-boundary.md.
- Depended on by issues/20261201-182228_auditsql003_audit-emission-migration.md, issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md, issues/20261201-182230_auditsql005_audit-ops-recovery-query.md, issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md.

## Unresolved Questions
- 不明: the exact closed vocabularies for `event_type`, `outcome`, and `error_code`; the memo lists fields but not the value sets (the outcome set is listed in the intent-before-dispatch issue).
- 不明: whether `write_outcome.py`'s `confirmed-not-applied` (hyphen) and the memo's `confirmed_not_applied` (underscore) are meant to be the same value; decide one spelling.
- Assumption: this issue is large; the plan stage may split it (contract and DDL, then Writer and IPC) without changing scope.

## AI Implementation Instruction
- Implement only the contract, store, and Writer; do not touch Agent or MCP emitters in this issue.
- Do not expose SQL, DDL, UPDATE, or DELETE through the runtime interface.
- Stop and report if an approved decision from the architecture issue is missing.

## Adversarial Verification (2026-12-02)
- Confirmed: `audit_event_emitter.py` lines 77 and 88 put `ctx.turn.current_turn_id` into `task_id`; `scripts/mcp_servers/audit.py` defines `AuditRecord` (line 56) and `AuditEmission` (line 272); `scripts/db/helper.py` uses `synchronous=NORMAL`.
- Confirmed and sharper: `ToolApprovalEvent` in `tool_audit.py` also sets `task_id` to the turn ID and carries both `task_linkage` (the workflow task) and `turn_id`, so the normalization "`task_linkage` becomes `task_id`" collides with the existing wrong `task_id`; the rename must be done as one atomic change in the DTO, not field by field.
- Defect: the issue says `write_outcome.py` "defines a three-value vocabulary" that the new `write_outcome` field aligns with, but the type is `Literal["outcome_unknown", "applied_audit_failed", "confirmed-not-applied"]` and its docstring defines `build_write_audit_fields(op, phase, session, request, call)` as a flat key-value record contract used by File and GitHub. That field set (`op`, `phase`, `session`, `request`, `call`) is a third, older audit-record shape; the contract must absorb it (`op` to `tool_name`, `phase` to event type, `call` to `operation_id`) or the three shapes persist.
- Defect: closed vocabularies cannot be taken from "the memo's outcome set" alone. Existing emitted values must be enumerated from code before the vocabulary is frozen: Agent event names (`tool_approval`, `tool_exec`, `workflow_start`, `turn_start`, `turn_end`, stage and round events in `audit_event_emitter.py` and `tool_audit.py`) and MCP `error_type` strings in `scripts/mcp_servers/audit.py` and each server. Freezing from the memo risks dropping a live value.
- Resolved (was 不明): the spelling decision belongs to issue 004 ("This issue owns that decision" there). This issue must carry the outcome as an opaque closed enum sourced from `shared/write_outcome.py` so the later rename changes one definition.
- Not confirmed: "existing Unix domain socket server and client implementations" listed under Target Files do not exist (see issue 001 verification); there is nothing to reuse, so the IPC server and client are new code.
- Reference confirmed usable: `scripts/shared/mcp_dedup_schema.py` and `mcp_dedup.py` already implement store identity (`store_meta` UUID plus generation, `user_version`, fingerprint, installation marker, refusal states). Reuse the pattern, but do not import MCP dedup modules into `audit_store` (layer contract); extract only if a shared neutral module is warranted, which is itself a scope decision to record.
- Layer risk: `audit_store` is imported by both `agent` and `mcp_servers`, which must not import each other. It must live in a layer both may import (same layer as `shared/`) and import nothing from `agent` or `mcp_servers`. `.importlinter` exists; add the package to it deliberately and run `PYTHONPATH=scripts uv run lint-imports`.
- Packaging risk: `deploy/deploy.sh` syncs `scripts/` wholesale (rsync to `/opt/llm/scripts/`), so a new package needs no copy list, but a new service needs an `init.d` unit and an `init_db.sh` step.

## Proposed Realization Approach
Split into two plan units without changing scope (the issue already permits this):
- Unit A, contract and store (no network): `scripts/audit_store/events.py` (frozen dataclass or Pydantic model per repository convention in `rules/coding.md`, closed vocabularies as `Literal`/`StrEnum`), `scripts/audit_store/ddl.py` (single canonical DDL string, `audit_events`, `audit_stream_heads`, `audit_retention_state`, `audit_legal_holds`, `store_meta`), `identity.py` (UUID, generation, `user_version`, fingerprint, marker; same refusal states as `mcp_dedup`), `store.py` (dedicated `sqlite3` connection: WAL, `synchronous=FULL`, `foreign_keys=ON`, bounded `busy_timeout`, `BEGIN IMMEDIATE`; `append(event)` only). Triggers in the DDL reject `UPDATE`/`DELETE` on `audit_events` except when a maintenance flag in a dedicated table or connection-level authorizer allows it (enforce with `sqlite3` `set_authorizer` on the runtime connection to deny `DELETE`/`UPDATE`/DDL, and open the maintenance connection separately in issue 005).
- Unit B, Writer and IPC: `protocol.py` (4-byte big-endian length prefix, `orjson`, maximum frame size, request types `append` and `ping`, response types `committed`, `rejected`, typed errors `queue_full`, `timeout`, `backpressure`, `duplicate_event`, `schema_mismatch`), `server.py` (`asyncio.start_unix_server`, one `asyncio.Queue` with bounded size, a single consumer coroutine that performs the write in a worker thread so the event loop is not blocked, acknowledgment sent only after `COMMIT`), `client.py` (`AuditClient` with connect, per-call timeout, one bounded retry only for connection errors before send, never after send), `lifecycle.py` (drain queue, `wal_checkpoint(TRUNCATE)`, close).
- Sequencing and hash chain: `event_seq` allocated inside the same `BEGIN IMMEDIATE` transaction as the insert by reading `audit_stream_heads` for `stream_id`, incrementing, and updating the head; `record_hash = SHA-256(canonical_json(event without record_hash) || previous_hash)` with canonical serialization fixed by `orjson` option set `OPT_SORT_KEYS`; one stream per `service_instance_id` unless the owner chooses a global stream (open: a global stream serializes all services on one head but gives total order; per-instance streams allow parallel verification). Record the choice in the contract doc.
- Normalization map (single table in the contract doc): `event`→`event_type`, `ts`→`occurred_at` (UTC ISO-8601), `task_id` (turn)→`turn_id`, `task_linkage`→`task_id`, `mcp_request_id`→`request_id`, `error_type`→`error_code`, `idempotency_key`→`idempotency_key_hash`, `build_write_audit_fields` keys per the defect above. Truncated previews carry `preview_length`, `preview_sha256`, `preview_truncated` inside `details_json`.
- Secret hygiene: the DTO validator rejects `details_json` keys outside an allow-list per `event_type` and any string value matching absolute-path or URL patterns (defense in depth with the existing `secrets_masker`).
- Tests: mirror `tests/audit_store/`; crash durability by killing a subprocess Writer after acknowledgment and reopening; concurrency by N client processes appending to one socket and checking contiguous `event_seq` and a valid chain; schema drift by editing a column in a copy and expecting refusal before any write.
- Stop condition retained: if issue 001 has not approved IPC, authentication, and permission choices, do not start Unit B.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182227
- **Related target files**: `scripts/audit_store/`, `scripts/agent/audit_event_emitter.py`, `scripts/mcp_servers/audit.py`, `scripts/shared/write_outcome.py`, `scripts/db/helper.py`
