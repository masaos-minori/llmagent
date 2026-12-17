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
- The canonical audit query interface is the bounded read path the Audit Writer serves on its maintenance socket, and the operator commands below are that interface. The whitelist, the closed statement templates, and the reply field contract are owned by [db_10](../41_db/db_10_audit_store.md); this document states the operator surface only.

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

## Operator commands

The operator surface is one command per process, run through the Audit Writer's operator command module. Every option is a typed named field, so no argument value can be read as statement text, and the argument rules are the same ones the Writer applies. The exit code is `0` for an ok reply, `1` for a refusal, and `2` when the maintenance socket cannot be reached; a caller outside that socket's own allow-list is refused before any argument is read. The command prints the reply fields as they are, and interprets no finding.

- `query` requires `--period-start` and `--period-end`. `--filter-column` names one column from the whitelist, `--filter-value` the value to bound, and `--limit` narrows the rows. The period bound (`query_max_period_days`) and the row cap (`query_row_cap`) are configuration, so an argument can only narrow them, never widen them.
- The query reply returns the identifying fields listed above except `idempotency_key_hash` and `record_hash`, so `details_json` is not in the reply; that is what keeps the largest bounded reply inside the configured maintenance frame limit. The reply also carries `outcome` and `write_outcome`, which is what lets an operator tell an intent record from a completion record without `details_json`. `idempotency_key_hash` is a filter column the operator can name, and it is not a returned field. A reply that filled the cap reports `truncated` rather than presenting itself as the whole period. The filter columns sit outside the reply projection, so a run can filter on a column the reply does not return.
- `export` takes the same period and filter arguments plus `--format` from the closed set `json`, `jsonl`, and `csv`, and writes one file inside the configured export root: `json` is one array, `jsonl` one object per line, `csv` one row per record. A cell that begins with a formula character is written with a leading escape marker, because quoting alone does not stop a spreadsheet from evaluating the cell. The root and the file are created with owner-only permissions set explicitly rather than through the process umask. The export projection is the query projection plus `details_json`, so the file carries what the reply cannot.
- `export` answers through its manifest rather than through rows: the manifest reports the run, the file as its hashed path, the rows the file carries, and whether the cap was reached, which are the same facts the audit record for the run carries.
- `backup` takes no argument: the generation identifier is the job id the Writer assigns. A copy enters the backup root only after its identity row, hash chain, and stream heads match the live store, and `backup_generations` bounds how many generations the root holds. A refused run writes nothing.
- `resolve` requires `--operation-id` and names no other argument. Its run appends one `maintenance_op` record for the run; that record keeps `operation_id` empty and carries the identifier it links to as the `resolved_operation` details key, so it is a link to the operation, not a completion for it. A request without the option is refused before connecting, and an operation the store does not have is refused with no record appended.
- Each completed read, copy, or resolution run appends one `maintenance_op` record through the normal append path, so a query, an export, a backup, and a resolution are auditable in the same stream as the writes. A refused request appends nothing, because the run never started.

## Application logs

A server's application log (`<log_dir>/<server>-mcp.log`) and the Agent's `agent.log` are operational logs: they carry the counted-failure warning line a consumer reports, not an audit record. An audit record is not written to any application log, so a log file is never the source for audit evidence. The rag pipeline server is the single naming exception: its log file is `<log_dir>/rag-mcp.log`, not `<log_dir>/rag-pipeline-mcp.log`.

---

## Keywords

- configuration
