---
title: "Process Introspection and Adding a New MCP Server"
area: mcp
tags:
  - mcp
  - lifecycle
  - process-introspection
related:
  - mcp_00_document-guide.md
  - mcp_03_03_transport-and-health.md
  - mcp_06_11_new-tool-registration-procedure.md
  - adr_02_02_003_agent-runtime-tool-registry-routing-authority.md
---
# Process Introspection and Adding a New MCP Server

## Process Introspection

`HttpServerLifecycleManager` provides read-only snapshots of managed subprocesses for diagnostic purposes (e.g., via the `/mcp status` command or `mcp_status.py`).

- `get_process_info(server_key)` returns one typed per-server snapshot, `ProcessInfoSnapshot` (`server_key`, `managed`, `pid`, `pgid`, `running`, `last_exit_code`, `stderr_log`, `termination_outcome`), or `None` for an unknown key.
These methods only perform `proc.poll()` or read cached states; they do not terminate or restart processes. A snapshot exists only while the manager holds a process entry: nothing is removed before the termination attempt, and an entry is released only when its exit is confirmed, so a server whose exit stays unconfirmed keeps its entry and remains visible to the snapshot surfaces (`test_no_removal_before_termination`). The reported failure for that server (server key, outcome, and the pid and pgid in the agent log) records what was attempted while its entry was still held.

The `_ServerLifecycleRouter` facade (`agent/lifecycle_router.py`) delegates these methods, so callers such as `McpStatusService` use them without touching the manager internals.

---

## Adding a New MCP Server

### Adding a new tool

#### How to safely add a new tool

When adding a new tool, follow the standard procedure in [mcp_06_11_new-tool-registration-procedure.md](mcp_06_11_new-tool-registration-procedure.md).

Key points:
1. **Declare the tool in the owning server's `GET /v1/tools` response (its `TOOL_LIST` entry), satisfying the Tool Entry Contract of [mcp_07](mcp_07_tool_schema_export_policy.md) [REQUIRED]** — Live discovery of `/v1/tools` is the sole basis for routing and for the LLM-facing schema: `RuntimeToolRegistry` is built from it at startup. A tool that is missing from `/v1/tools`, or whose entry fails validation, is excluded from the registry and is not routable (see [ADR-003](../10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md)).
2. **Add the tool name to the frozenset in `shared/tool_constants.py` [REQUIRED for the static ownership seed — not a routing input]** — The static `ToolRegistry` built from these frozensets is used only as drift-detection input (compared against live `/v1/tools`) and for static classification; it never decides routing.

### Summary of Routing Precedence

See [ADR-003](../10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md) for rationale and invariants.

### New Server/Tool Registration Checklist

| Item | Required? | Notes |
|---|---|---|
| Owning server's `/v1/tools` (`TOOL_LIST`) — declare the tool per the Tool Entry Contract | **Required** | Sole routing basis and LLM-facing schema source; a missing or invalid entry leaves the tool unroutable |
| `shared/tool_constants.py` — Add tool to frozenset | **Required** (static seed) | Feeds drift detection and static classification only; not a routing input |
| `config/<key>_mcp_server.toml` — Server config file | **Required** (for new servers) | Server application settings (server-specific values only). The `[mcp_servers.<key>]` transport section belongs in `config/agent.toml`. |
| `deploy/deploy.sh` — Add installation/copy step | **Required** (for new servers) | The deployment must include the new server |
| Update `routing.md` (repository root) | **Required** | Documentation guide must reference the new server |

### Manual Procedure

Follow [mcp_06_12_new-mcp-server-addition-checklist.md](mcp_06_12_new-mcp-server-addition-checklist.md). The server subclasses `MCPServer` and serves `POST /v1/call_tool` through its own dispatch helper, and its `GET /v1/tools` returns entries that satisfy the Tool Entry Contract. With `startup_mode = "subprocess"` the agent starts the server, so `deploy/setup_services.sh` needs no per-server step.

## Keywords

- mcp
- lifecycle
- process introspection
- new mcp server
- tool_constants
- agent_safety_tier
- deploy
