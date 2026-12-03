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
---

# Reading Audit Logs

Audit events are JSON-lines records in files. The Agent writes its structured events (`tool_approval`, `tool_exec`, and the workflow events) to `<log_dir>/audit.log` (config key `audit_log_file`). Each MCP server writes its `mcp_tool_exec` record to its own application log `<log_dir>/<server>-mcp.log`, and four servers also keep a dedicated audit file. The record fields and the full list of writers are defined in [mcp_02_03](./mcp_02_03_audit-logging-and-errors.md#audit-log-format); this document only shows how to read them. The Agent audit writer is the only audit writer that exists; the SQLite audit store of ADR-018 is accepted but not implemented (SHARED-009 in `governance_03_issue-and-uncertainty-management.md`).

## MCP Server Audit Logs (Per Call)

Format: JSON-lines, one JSON object per line. Example:
```json
{"event":"mcp_tool_exec","source":"mcp_server","ts":1719500000.0,"session_id":"sess-abc","request_id":"req-uuid","tool":"read_text_file","target":"/tmp/f.txt","outcome":"ok","server_key":"file_read","error_type":""}
```

**Server `mcp_tool_exec` records** (`<log_dir>/<server>-mcp.log`; rag-pipeline-mcp writes `rag-mcp.log`): every server except file-read-mcp.

```bash
# View MCP server audit events of one server (JSON-lines format)
grep '"event":"mcp_tool_exec"' <log_dir>/<server>-mcp.log | jq .
# View agent-side audit events
tail -f <log_dir>/audit.log | jq .
```

**Server-specific Audit Logs:**

```bash
# GitHub operations (ISO8601 + op + repo + user)
grep "op=create_pull_request" <log_dir>/github_audit.log

# Shell executions (ISO8601 + cmd + uid + exit)
grep "exit=1" <log_dir>/shell_audit.log

# File deletions (ISO8601 + op + path + user)
grep "op=delete_directory" <log_dir>/delete_audit.log

# File writes (ISO8601 + op + before/after + user; no standalone path field —
# the path is inside the state values, e.g. before=path=<p>,absent after=path=<p>,exists,size=<n>)
grep "op=write_file" <log_dir>/write_audit.log
```

> **Note:** `cicd-mcp`, `git-mcp`, `mdq-mcp`, `web-search-mcp`, and `rag-pipeline-mcp` have no dedicated audit file; they record only the `mcp_tool_exec` record in their application log. Only git-mcp emits the optional `canonical_target`, `pre_condition`, and `post_condition` fields (see `mcp_02_03_audit-logging-and-errors.md`). Outcome values are `"ok"` (operation succeeded), `"error"` (operation failed with an exception), or `"rejected"` (operation rejected by a policy guard before execution).

## Server-specific Log Files and Audit Layers

Every server writes an application log `<log_dir>/<server>-mcp.log` (rag-pipeline-mcp writes `rag-mcp.log`). Audit layers:

- Layer 1 (agent-side `tool_exec`, in `<log_dir>/audit.log`): every server.
- Layer 2 (`mcp_tool_exec` in the server's own application log): all servers except file-read-mcp.
- Layer 3 (dedicated audit file): github-mcp (`github_audit.log`), shell-mcp (`shell_audit.log`), file-write-mcp (`write_audit.log`), and file-delete-mcp (`delete_audit.log`, `ISO8601 op= path= user=llm-agent`).
- Dedicated audit files carry no `X-Session-Id` / `X-Request-Id` (github-mcp records carry `session`, `request`, and `call`); correlate through the agent-side log.

`mdq-mcp` and `git-mcp` have no effective `audit_log_path` setting; they record only the Layer 2 record.

### MCP Servers without Audit Logging

file-read-mcp writes no audit logs.

### Agent-side Audit Logs (Structured Events)

Format: JSON-lines, Example:
```json
{"event":"tool_exec","task_id":"turn-123","tool":"shell_run","operation_type":"MCP","mcp_request_id":"abc-456","is_error":true,"error_type":"transport","ts":1719500000.0,"workflow_id":"","session_id":""}
```

```bash
# View raw agent-side audit events (JSON-lines format)
tail -f <log_dir>/audit.log | jq .

# Filter by event type
tail -f <log_dir>/audit.log | jq 'select(.event == "tool_exec")'

# Filter by error type (agent-side JSON-lines format)
grep '"error_type":"transport"' <log_dir>/audit.log

# Filter by tool name
grep '"tool":"shell_run"' <log_dir>/audit.log
```

---


## Keywords

- configuration
