---
title: "Process Architecture"
area: overview
tags:
  - process-architecture
  - system-overview
  - architecture
  - process-model
  - agent
  - mcp-server
  - llm-service
related:
  - overview_01_02-arch-pipelines.md
  - overview_01_03-arch-features.md
  - overview_02_files.md
  - deployment_01_deployment.md
  - db_08_active_databases.md
  - adr_02_01_002_platform-config-isolation.md
  - shared_03_01_runtime_and_execution-config-and-logging.md
  - eventbus_01_system-overview.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - db_10_audit_store.md
---

# Overview & Architecture

File Structure → [`overview_02_files.md`](overview_02_files.md)

## 1. Overview & Purpose

Building a multi-agent orchestration system with Agent + MCP servers
- LLM server group using llama.cpp
- Single-responsibility tool execution MCP server group
- LLM agents supporting both Japanese and English
- RAG environment with SQLite-based vector DB
- Target OS: Linux (the provisioning procedure is documented for Gentoo Linux; see [deployment_01_deployment.md](../90_deployment/deployment_01_deployment.md))
- Use case: Program development

## 2. Architecture

### 2.1 Process Topology

The system consists of the following categories of processes: the Agent CLI REPL, LLM services, MCP servers, and the Audit Writer. Each category runs as an independent process with its own lifecycle and configuration.

**Component responsibilities:**

- **Agent CLI REPL** (`scripts/agent/__main__.py`): Orchestrates the user interaction loop — receives prompts, invokes the LLM, executes the MCP tools the LLM calls (including the rag-pipeline server's `rag_run_pipeline` for retrieval), and returns responses. This is the single entry point for all agent operations.
- **LLM services**: Provide chat/completion and embedding capabilities. The Agent CLI connects to these via HTTP; they operate independently of the agent lifecycle.
- **MCP server group**: Each server implements a single-responsibility tool domain (file read/write/delete, shell execution, GitHub operations, RAG pipeline, CI/CD, MDQ compression, local git, web search). Servers communicate with the Agent CLI exclusively over HTTP POST `/v1/call_tool`.
- **Audit Writer** (`scripts/audit_store/writer_main.py`, started with `python -m audit_store.writer_main`): The single write owner of `audit.sqlite`. The Agent CLI and the MCP servers are its IPC clients and send audit events to it; no client has SQL access to the store. It reads only `config/audit_writer.toml`. Details: [ADR-018](../10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md), [ADR-008](../10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md), [db_10_audit_store.md](../41_db/db_10_audit_store.md).

**Owned state:**

- The Agent CLI owns the conversation context (turn history, prompt construction, response assembly).
- Each LLM service owns its model weights and inference state.
- Each MCP server owns its tool-specific runtime state (e.g., file handles, connection pools).
- The Audit Writer owns `audit.sqlite`; no other process opens it.
- Shared data (vector stores, SQLite databases) is accessed by multiple components but each database has a single owning component (see `db_08_active_databases.md` and ADR-008), not a shared owner.

**Allowed dependency direction:**

- The Agent CLI depends on LLM services and MCP servers (it initiates calls to them).
- LLM services depend on neither the Agent CLI nor MCP servers.
- MCP servers do not depend on the Agent CLI. The rag-pipeline MCP server is the only one that depends on the LLM services: its RAG pipeline calls them over HTTP for query expansion (MQE), re-ranking and embedding. Every other MCP server has no LLM-service dependency.
- Runtime call edge: the Agent CLI and every MCP server send audit events to the Audit Writer over IPC. The Audit Writer depends on none of them.
- Start/stop management edge (not a call edge): the Agent launcher (`deploy/start_agent.sh`) starts the Audit Writer before the Agent and stops it after the Agent and its MCP servers have exited; the Agent does not start without a ready Writer.
- No MCP server depends on another MCP server.
- Infrastructure (SQLite, vector DB) is depended upon by the Agent CLI, the MCP servers and the RAG layer but does not depend on any of them.

**Reason for process separation:**

Each MCP server runs as a separate process because:
- Failure isolation: a crash in one tool domain does not affect others.
- Security boundary: each server can enforce its own access controls and permissions.
- Independent scaling: write-heavy domains (file-write-mcp) may require different resource allocation than read-only domains (web-search-mcp).
- Deployment independence: individual servers can be updated or restarted without affecting the entire system.

#### Implementation Notes

- The entry point is `scripts/agent/__main__.py`, started with `python -m agent`. (Explicit in code — `__main__.py` docstring)
- MCP communication uses HTTP exclusively; `stdio` transport is not supported (ADR-007). `ToolExecutor` calls MCP servers via HTTP POST `/v1/call_tool`. (Explicit in code — `HttpTransport` in `shared/http_transport.py`)
- The startup sequence (MCP server startup, health checks, security audit, prompt setup) is separated into `StartupOrchestrator` in `agent/startup.py` and delegated from `AgentREPL.run()`. (Explicit in code — `agent/startup.py`)

#### Configuration File Isolation Policy

Each process (Agent, each MCP server, crawler, ingester, chunk_splitter, EventBus, Audit Writer) **only reads its own corresponding configuration file** and never the files of other processes (including `agent.toml`). Parameters needed by several processes (DB paths, external service URLs) are described individually in each process's file; no shared file is created.

| Process | Configuration File |
|---|---|
| agent | `config/agent.toml` |
| Each MCP server | `config/<key>_mcp_server.toml` |
| crawler | `config/crawler.toml` |
| ingester | `config/ingester.toml` |
| eventbus | `config/eventbus.toml` |
| chunk_splitter | `config/chunk_splitter.toml` |
| audit_writer | `config/audit_writer.toml` |

Details → [ADR-002](../10_adr/adr_02_01_002_platform-config-isolation.md) / [Process Separation Policy](../40_shared/shared_03_01_runtime_and_execution-config-and-logging.md#2a-process-separation-policy-config-isolation-policy)

The set of MCP servers and their ports is defined in `[mcp_servers.*]` of `config/agent.toml`; MCP domains are listed above. Other services:

| Service | Role |
|---|---|
| `agent-llm` | Chat/Code Generation LLM (Dual use: MQE & Re-ranking) |
| `embed-llm` | Text → Vector conversion (dimension: `scripts/shared/vector_validation.py::get_embedding_dims()`) |
| `eventbus` | Event Delivery Server (Separate process from MCP servers. Details: `eventbus_01_system-overview.md`) |

#### Implementation Notes (LLM Service URL/Port)

The actual connection destinations for `agent-llm`/`embed-llm` are set as individual hosts/ports via `llm.llm_url` / `rag.embed_url` in `config/agent.toml`; the values are representative. Depending on the runtime environment, they may point to different hosts/ports. The MCP server group matches the `[mcp_servers.*].url` in `agent.toml`.

### 2.2 Design Boundaries Requiring Joint Review

- Architecture decisions that affect multiple subsystems require joint review by all affected teams.
- Process documentation that impacts operational procedures requires review by operations stakeholders.
- Changes to ADRs that alter architectural rationale require review by the architecture committee.
- Configuration changes to one process's config file must be reviewed against its dependency boundaries (e.g., changing `agent.toml`'s `mcp_servers` section affects which MCP servers the Agent CLI can reach).
- Cross-component state transitions (Agent CLI ↔ LLM service ↔ MCP server) require coordinated testing when any component's contract changes.

## Keywords

- process-architecture
- system-overview
- agent
- mcp-server
- llm-service
- configuration-isolation
