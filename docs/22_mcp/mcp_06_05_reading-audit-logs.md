---
title: "Reading Audit Logs"
area: mcp
tags:
  - mcp
  - configuration
related:
  - mcp_00_document-guide.md
  - mcp_06_01_configuration-file-inventory.md
  - mcp_02_03_audit-logging-and-errors.md
  - db_10_audit_store.md
---

# Reading Audit Logs

Audit records are rows in the `audit.sqlite` store. Every consumer appends through the audit client and no consumer writes an audit file, so there is no audit log file to read. The record shape, the closed vocabularies, and the full list of writers are defined in [mcp_02_03](./mcp_02_03_audit-logging-and-errors.md); this document names the source and the fields a reader identifies a record by.

## Source

- `audit.sqlite`, whose write owner is the single Audit Writer process: Agent and MCP processes reach it as clients and have no SQL access ([ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md)).
- Store identity, the append-time stamped fields, and the operator resolution runbook are owned by [db_10](../41_db/db_10_audit_store.md); the per-store attributes are in [db_08](../41_db/db_08_active_databases.md).
- The canonical audit query interface is not defined. The Writer process is approved and not implemented (SHARED-009 in `governance_03_issue-and-uncertainty-management.md`), and the query interface itself is the open question of `NC-004`, owned by plan `auditsql005`, so this document states no command and no SQL for reading records: no query interface exists to document.

## Identifying a record

A record is identified by contract fields, and the fields that carry a stable identifier are:

| Field | What it identifies |
|---|---|
| `event_type` | the kind of record: `mcp_tool_exec` for a server call, `tool_exec` and `tool_approval` for Agent records |
| `session_id`, `turn_id`, `workflow_id`, `task_id` | the Agent context the record belongs to |
| `request_id` | the call identity, the same value in the Agent record and the server record for one call |
| `operation_id` | the operation a record belongs to, which groups the records of one operation |
| `idempotency_key_hash` | the logical call key, carried as sha256 hex |
| `stream_id` + `event_seq` | the position in a stream, allocated by the store during the append transaction |
| `record_hash` | the hash-chain value the store computed at append time |
| `service` | the process that appended the record, stamped by the client from the server key it built the client with |

Stored values stay hashed: `target_id` is a root-relative identifier inside an authorized root or the same 16 hex characters otherwise, `idempotency_key_hash` and `actor_id_hash` are hashes, and a path-shaped or URL-shaped value in `details_json` enters as sha256 hex. No record carries an absolute path or a URL, and `validate_event()` refuses one.

## Application logs

A server's application log (`<log_dir>/<server>-mcp.log`) and the Agent's `agent.log` are operational logs: they carry the counted-failure warning line a consumer reports, not an audit record. An audit record is not written to any application log, so a log file is never the source for audit evidence.

---

## Keywords

- configuration
