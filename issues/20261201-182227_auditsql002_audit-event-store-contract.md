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

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-182227
- **Related target files**: `scripts/audit_store/`, `scripts/agent/audit_event_emitter.py`, `scripts/mcp_servers/audit.py`, `scripts/shared/write_outcome.py`, `scripts/db/helper.py`
